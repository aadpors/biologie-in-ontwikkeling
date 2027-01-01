import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";
import {
  isRetryableModelOutputFailure,
  isRetryableLegacySyllabusPromptMismatch
} from "./cloudflare-content-review-utils.mjs";
import { pathToFileURL } from "node:url";
import { applyExamProgrammeRubricOverrides } from "./exam-programme-rubricering-overrides.mjs";

const DEFAULTS = {
  manifest: "ai-exam-bundles/manifest.json",
  binasProgress: "ai-exam-bundles/binas-review-progress.json",
  rubric: "scripts/exam-programme-rubricering.json",
  bundleDirectory: "ai-exam-bundles",
  limit: 8
};

function fail(message) {
  throw new Error(message);
}

function sha256(value) {
  return createHash("sha256").update(value).digest("hex");
}

function readJson(filename, label) {
  try {
    return JSON.parse(fs.readFileSync(filename, "utf8"));
  } catch (error) {
    fail(label + " kon niet worden gelezen: " + error.message);
  }
}

function normaliseRubricQuestions(rubric) {
  if (Array.isArray(rubric?.questions)) return rubric.questions;
  if (rubric?.questions && typeof rubric.questions === "object") {
    return Object.values(rubric.questions);
  }
  fail("De CE-rubricering bevat geen herkenbare vragenlijst.");
}


export function examKeyFromQuestionId(questionId) {
  if (typeof questionId !== "string") return null;
  const match = questionId.match(/^(havo|vwo)-(20[0-9]{2})-t([1-3])-q[0-9]{2}$/);
  return match ? match[1] + "-" + match[2] + "-t" + match[3] : null;
}

export function listManifestExamKeys(manifest) {
  return [...new Set(Object.keys(manifest?.questions || {}).map(examKeyFromQuestionId).filter(Boolean))].sort();
}

/**
 * Detect newly published exams against a durable baseline. A newly added
 * exam stays at the head of the syllabus queue until every question has an
 * exact-fingerprint detailed review with status "complete".
 */
export function updateExamPriorityQueue(previous, manifest, rubric, updatedAt = new Date().toISOString()) {
  const currentExamKeys = listManifestExamKeys(manifest);
  const currentQuestionIds = Object.keys(manifest?.questions || {});
  if (!manifest?.questions || !Array.isArray(rubric?.questions)) {
    fail("Manifest of rubricering ontbreekt voor de herkenning van nieuwe examens.");
  }

  if (!previous || previous.schemaVersion !== 1 || previous.initialized !== true ||
      !Array.isArray(previous.knownExamKeys)) {
    return {
      schemaVersion: 1,
      initialized: true,
      knownExamKeys: currentExamKeys,
      pendingExamKeys: [],
      baselineEstablishedAt: updatedAt,
      lastDetectedAt: updatedAt
    };
  }

  const known = new Set(previous.knownExamKeys.filter(value => typeof value === "string"));
  const newlyAddedExamKeys = currentExamKeys.filter(key => !known.has(key));
  const pending = new Set(
    (Array.isArray(previous.pendingExamKeys) ? previous.pendingExamKeys : [])
      .filter(key => typeof key === "string" && currentExamKeys.includes(key))
  );
  for (const key of newlyAddedExamKeys) pending.add(key);

  const rubricById = new Map(rubric.questions.map(question => [toQuestionId(question), question]));
  const stillPending = [...pending].filter(examKey => {
    const ids = currentQuestionIds.filter(id => examKeyFromQuestionId(id) === examKey);
    if (!ids.length) return false;
    return ids.some(id => {
      const question = rubricById.get(id);
      const detail = question?.detailed_2028_review;
      return !(detail?.status === "complete" &&
        detail.sourceFingerprint === manifest.questions[id]?.sourceFingerprint);
    });
  });

  return {
    schemaVersion: 1,
    initialized: true,
    knownExamKeys: currentExamKeys,
    pendingExamKeys: stillPending,
    baselineEstablishedAt: previous.baselineEstablishedAt || updatedAt,
    lastDetectedAt: newlyAddedExamKeys.length ? updatedAt : (previous.lastDetectedAt || updatedAt),
    lastDetectedExamKeys: newlyAddedExamKeys
  };
}

function toQuestionId(question) {
  const level = question?.level;
  const year = Number(question?.year);
  const period = Number(question?.period);
  const number = Number(question?.question_number ?? question?.questionNumber);
  if (!["havo", "vwo"].includes(level) ||
      !Number.isInteger(year) || year < 2000 ||
      !Number.isInteger(period) || period < 1 || period > 3 ||
      !Number.isInteger(number) || number < 1) {
    fail("Een rubriceringsrecord heeft geen geldige niveau/jaar/tijdvak/vraagnummer-combinatie: " +
      JSON.stringify({ level, year, period, number }));
  }
  return level + "-" + year + "-t" + period + "-q" + String(number).padStart(2, "0");
}

/**
 * Alternate automatic review lanes while both have open, fingerprint-current work.
 * Completed items and non-retryable control decisions are terminal. Only
 * known transient/legacy prompt failures may re-enter the queue.
 */
export function chooseAutomaticReviewLane(queueCounts, previousLane = null) {
  for (const key of ["syllabusPending", "binasPending"]) {
    if (!Number.isSafeInteger(queueCounts?.[key]) || queueCounts[key] < 0) {
      fail("Ongeldige wachtrijtelling voor automatische lane-keuze: " + key + ".");
    }
  }
  // BiNaS stays paused until the private source-page store is connected.
  // The existing table-ID index is not sufficient for content verification.
  if (queueCounts.syllabusPending > 0) return "syllabus";
  return null;
}

function isSyllabusReviewComplete(question, manifestEntry) {
  const detail = question?.detailed_2028_review;
  if (detail && typeof detail === "object" && detail.sourceFingerprint) {
    if (detail.sourceFingerprint !== manifestEntry?.sourceFingerprint) return false;
    if (detail.status === "complete") {
      const wasMachineReviewed = detail.method === "gemma_clef_independent_review";
      const reviewVersion = Number(detail.reviewPromptVersion || 0);
      // Version 11 already has the longlist/shortlist trace and independent
      // specification-bound Clef mastery check. Version 12 tightens the
      // candidate contract and deterministic primary field binding; do not
      // spend quota re-running completed v11 approvals.
      if (wasMachineReviewed && reviewVersion < 11) return false;
      return true;
    }
    if (detail.status === "control_required") {
      return !(
        isRetryableModelOutputFailure(detail.issues) ||
        isRetryableLegacySyllabusPromptMismatch(detail.issues, detail.reviewPromptVersion, detail.selectionTrace)
      );
    }
    return false;
  }
  const status = question?.current?.revalidation_status;
  return status === "reviewed_against_ce_2028_specifications" ||
    detail === "complete" ||
    detail?.status === "complete";
}

function isBinasReviewComplete(record, sourceFingerprint) {
  if (sourceFingerprint && record?.sourceFingerprint !== sourceFingerprint) return false;
  if (["validated", "machine_hints_drafted", "control_required"].includes(record?.status)) return true;
  if (record?.status === "no_binas_needed") {
    const hintsReviewed = record.hintsStatus === "validated";
    const cloudflareReviewed = typeof record.reviewer === "string" &&
      record.reviewer.startsWith("Cloudflare Workers AI:");
    return hintsReviewed || cloudflareReviewed;
  }
  return false;
}

function readBundle(bundleDirectory, manifestEntry, bundleReader) {
  if (typeof manifestEntry?.bundlePath !== "string" ||
      !/^questions\/[a-z0-9][a-z0-9._-]*\.json$/i.test(manifestEntry.bundlePath)) {
    fail("Onveilig of ongeldig bundelpad in manifest.");
  }
  const bundleSource = bundleReader(bundleDirectory, manifestEntry.bundlePath);
  const sourceText = typeof bundleSource === "string"
    ? bundleSource
    : JSON.stringify(bundleSource, null, 2) + "\n";
  const parsed = JSON.parse(sourceText);
  if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
    fail("Bronbundel is geen JSON-object: " + manifestEntry.bundlePath);
  }
  return { bundle: parsed, bundleSha256: sha256(sourceText) };
}

function safeImageList(images, kind) {
  return (Array.isArray(images) ? images : [])
    .filter(image => image?.kind === kind && typeof image.url === "string")
    .map(image => ({
      kind: image.kind,
      url: image.url,
      sha256: image.sha256 || null,
      contentType: image.contentType || null,
      sizeBytes: image.sizeBytes !== null && image.sizeBytes !== undefined && Number.isInteger(Number(image.sizeBytes))
        ? Number(image.sizeBytes)
        : null,
      alt: image.alt || null
    }));
}

function questionImageGroups(bundle) {
  const images = Array.isArray(bundle.images) ? bundle.images : [];
  return {
    questionImages: safeImageList(images, "question"),
    answerModelImages: safeImageList(images, "official_answer_model"),
    supplementImages: safeImageList(images, "official_correction_supplement")
  };
}

function activeQuestionPayload(question) {
  if (!question || typeof question !== "object") return null;
  const result = structuredClone(question);
  if (result.classification?.programmes &&
      typeof result.classification.programmes === "object") {
    delete result.classification.programmes.from2029;
  }
  return result;
}

function groupKey(bundle) {
  const exam = bundle.exam || {};
  const contextId = bundle.context?.id || ("standalone-" + bundle.questionId);
  return [exam.level, exam.year, exam.period, contextId].join("|");
}

function addContextImages(group, bundle) {
  const existing = new Set(group.contextImages.map(image => image.sha256 || image.url));
  for (const image of safeImageList(bundle.images, "context")) {
    const key = image.sha256 || image.url;
    if (!existing.has(key)) {
      existing.add(key);
      group.contextImages.push(image);
    }
  }

  const fragments = Array.isArray(group.context.fragments) ? group.context.fragments : [];
  const fragmentByKey = new Map(fragments.map(fragment => [fragment.id || [
    fragment.title || "", fragment.order ?? "", fragment.pageNumber ?? ""
  ].join("|"), fragment]));
  for (const fragment of Array.isArray(bundle.context?.fragments) ? bundle.context.fragments : []) {
    const normalized = {
      id: fragment.id || null,
      title: fragment.title || null,
      order: fragment.order ?? null,
      pageNumber: fragment.pageNumber ?? null,
      ...(Array.isArray(fragment.questionNumbers)
        ? { questionNumbers: [...new Set(fragment.questionNumbers.map(Number).filter(number =>
            Number.isInteger(number) && number > 0
          ))].sort((a, b) => a - b) }
        : {})
    };
    const key = normalized.id || [
      normalized.title || "", normalized.order ?? "", normalized.pageNumber ?? ""
    ].join("|");
    const existing = fragmentByKey.get(key);
    if (existing) {
      if (Array.isArray(normalized.questionNumbers)) {
        const merged = new Set([
          ...(Array.isArray(existing.questionNumbers) ? existing.questionNumbers : []),
          ...normalized.questionNumbers
        ]);
        existing.questionNumbers = [...merged].sort((a, b) => a - b);
      }
    } else {
      fragmentByKey.set(key, normalized);
      fragments.push(normalized);
    }
  }
  fragments.sort((a, b) => Number(a.order ?? 0) - Number(b.order ?? 0));
  group.context.fragments = fragments;

  const questionNumbers = new Set(Array.isArray(group.context.questionNumbers) ? group.context.questionNumbers : []);
  for (const number of Array.isArray(bundle.context?.questionNumbers) ? bundle.context.questionNumbers : []) {
    if (Number.isInteger(Number(number))) questionNumbers.add(Number(number));
  }
  group.context.questionNumbers = [...questionNumbers].sort((a, b) => a - b);
}

function sortGroups(groups) {
  return groups.sort((a, b) => a.order - b.order);
}

/**
 * Build a read-only, fingerprint-bound batch for one review lane.
 * The planner never changes a review register, manifest, bundle, or approval.
 */
export function buildReviewBatch({
  lane,
  limit = DEFAULTS.limit,
  manifest,
  binasProgress,
  rubric,
  bundleReader,
  priorityExamKeys = [],
  bundleDirectory = DEFAULTS.bundleDirectory,
  createdAt = new Date().toISOString()
}) {
  if (!["syllabus", "binas"].includes(lane)) {
    fail("Kies precies één lane: syllabus of binas.");
  }
  if (!Number.isInteger(limit) || limit < 1 || limit > 32) {
    fail("Batchlimiet moet een geheel getal van 1 t/m 32 zijn.");
  }
  if (!manifest || manifest.schemaVersion !== 1 || !manifest.questions ||
      !manifest.generatedFrom || !binasProgress?.questions) {
    fail("Manifest of BiNaS-voortgangsregister heeft een onbekende structuur.");
  }
  if (typeof bundleReader !== "function") fail("Er is geen bundellezer opgegeven.");
  if (!Array.isArray(priorityExamKeys) ||
      priorityExamKeys.some(key => typeof key !== "string" || !/^(havo|vwo)-20[0-9]{2}-t[1-3]$/.test(key))) {
    fail("De voorrangslijst voor nieuwe examens is ongeldig.");
  }
  const priorityExamKeySet = new Set(priorityExamKeys);

  const rubricQuestions = normaliseRubricQuestions(rubric);
  const manifestQuestions = manifest.questions;
  const binasQuestions = binasProgress.questions;
  const manifestIds = Object.keys(manifestQuestions);
  const binasIds = Object.keys(binasQuestions);
  const rubricById = new Map();

  for (const question of rubricQuestions) {
    const id = toQuestionId(question);
    if (rubricById.has(id)) fail("Dubbel rubriceringsrecord: " + id);
    rubricById.set(id, question);
  }

  const sameSet = (left, right) => left.length === right.size &&
    left.every(id => right.has(id));
  const manifestSet = new Set(manifestIds);
  if (!sameSet(manifestIds, new Set(binasIds)) || !sameSet(manifestIds, new Set(rubricById.keys()))) {
    const missingRubric = manifestIds.filter(id => !rubricById.has(id)).slice(0, 10);
    const missingBinas = manifestIds.filter(id => !binasQuestions[id]).slice(0, 10);
    const extraRubric = [...rubricById.keys()].filter(id => !manifestSet.has(id)).slice(0, 10);
    fail("De drie registers hebben geen identieke vraag-ID-verzameling. " +
      JSON.stringify({ manifest: manifestIds.length, binas: binasIds.length, rubric: rubricById.size,
        missingRubric, missingBinas, extraRubric }));
  }

  const groupsByKey = new Map();
  let syllabusCandidates = 0;
  let binasCandidates = 0;
  const orderedRubric = rubricQuestions;

  for (let index = 0; index < orderedRubric.length; index += 1) {
    const rubricQuestion = orderedRubric[index];
    const id = toQuestionId(rubricQuestion);
    const manifestEntry = manifestQuestions[id];
    const binasRecord = binasQuestions[id];

    if (!manifestEntry || manifestEntry.complete !== true ||
        !/^[a-f0-9]{64}$/i.test(manifestEntry.sourceFingerprint || "") ||
        !/^[a-f0-9]{64}$/i.test(manifestEntry.bundleSha256 || "")) {
      fail(id + ": manifestbron ontbreekt, is onvolledig of mist een geldige SHA-256-fingerprint/hash.");
    }
    if (binasRecord.sourceFingerprint !== manifestEntry.sourceFingerprint) {
      fail(id + ": BiNaS-register en manifest hebben verschillende sourceFingerprints.");
    }

    const examKey = examKeyFromQuestionId(id);
    const candidate = lane === "syllabus"
      ? !isSyllabusReviewComplete(rubricQuestion, manifestEntry) &&
        (priorityExamKeySet.size === 0 || priorityExamKeySet.has(examKey))
      : !isBinasReviewComplete(binasRecord, manifestEntry.sourceFingerprint);
    if (!candidate) continue;

    const { bundle, bundleSha256 } = readBundle(bundleDirectory, manifestEntry, bundleReader);
    if (bundleSha256 !== manifestEntry.bundleSha256) {
      fail(id + ": bronbundel wijkt af van de SHA-256 in het manifest.");
    }
    if (bundle.questionId !== id ||
        bundle.sourceFingerprint !== manifestEntry.sourceFingerprint ||
        bundle.complete !== true ||
        bundle.bundleVersion !== manifest.bundleVersion) {
      fail(id + ": bronbundel, manifest en fingerprint komen niet exact overeen.");
    }

    const key = groupKey(bundle);
    if (!groupsByKey.has(key)) {
      groupsByKey.set(key, {
        exam: {
          level: bundle.exam?.level || null,
          year: bundle.exam?.year || null,
          period: bundle.exam?.period || null
        },
        context: {
          id: bundle.context?.id || null,
          title: bundle.context?.title || "Zelfstandige vraag",
          standalone: bundle.context?.standalone === true,
          questionNumbers: bundle.context?.questionNumbers || [],
          fragments: (bundle.context?.fragments || []).map(fragment => ({
            id: fragment.id || null,
            title: fragment.title || null,
            order: fragment.order ?? null,
            pageNumber: fragment.pageNumber ?? null,
            ...(Array.isArray(fragment.questionNumbers)
              ? { questionNumbers: [...new Set(fragment.questionNumbers.map(Number).filter(number =>
                  Number.isInteger(number) && number > 0
                ))].sort((a, b) => a - b) }
              : {})
          }))
        },
        contextImages: [],
        questions: [],
        order: index
      });
    }
    const group = groupsByKey.get(key);
    addContextImages(group, bundle);

    group.questions.push({
      questionId: id,
      questionNumber: bundle.question?.number ?? rubricQuestion.question_number,
      sourceFingerprint: manifestEntry.sourceFingerprint,
      bundlePath: manifestEntry.bundlePath,
      bundleSha256: manifestEntry.bundleSha256 || null,
      rubric: {
        current: rubricQuestion.current || null,
        evidence: rubricQuestion.evidence || null,
        detailed_2028_review: rubricQuestion.detailed_2028_review || null
      },
      question: activeQuestionPayload(bundle.question),
      officialAssessment: bundle.officialAssessment || null,
      sources: (bundle.sources || []).map(source => ({
        type: source.type || null,
        label: source.label || null,
        url: source.url || null,
        publisher: source.publisher || null
      })),
      ...questionImageGroups(bundle),
      binasReview: {
        status: binasRecord.status,
        hintsStatus: binasRecord.hintsStatus || null,
        referenceTables: Array.isArray(binasRecord.referenceTables) ? binasRecord.referenceTables : [],
        notes: binasRecord.notes || ""
      },
      existingBiNaSResources: bundle.referenceResources || [],
      preparedHints: bundle.preparedHints || [],
      editorialNotes: bundle.editorialNotes || []
    });

    if (lane === "syllabus") syllabusCandidates += 1;
    else binasCandidates += 1;
  }

  const allGroups = sortGroups([...groupsByKey.values()]);
  for (const group of allGroups) {
    group.questions.sort((a, b) => a.questionNumber - b.questionNumber);
    delete group.order;
  }

  const selectedGroups = [];
  let selectedCount = 0;
  for (const group of allGroups) {
    const count = group.questions.length;
    if (selectedGroups.length > 0 && selectedCount + count > limit) break;
    selectedGroups.push(group);
    selectedCount += count;
    if (selectedCount >= limit) break;
  }

  const remainingCandidateCount = (lane === "syllabus" ? syllabusCandidates : binasCandidates) - selectedCount;

  return {
    schemaVersion: 1,
    purpose: "fingerprint_bound_review_candidate_not_approval",
    createdAt,
    lane,
    requestedQuestionLimit: limit,
    selectedQuestionCount: selectedCount,
    remainingCandidateCount,
    queueCounts: {
      totalQuestions: manifestIds.length,
      syllabusPending: rubricQuestions.filter(question =>
        !isSyllabusReviewComplete(question, manifestQuestions[toQuestionId(question)])).length,
      binasPending: Object.entries(binasQuestions).filter(([id, record]) =>
        !isBinasReviewComplete(record, manifestQuestions[id]?.sourceFingerprint)).length,
      binasStatuses: Object.entries(binasProgress.totals || {}).reduce((result, [key, value]) => {
        if (typeof value === "number") result[key] = value;
        return result;
      }, {})
    },
    sourceSnapshot: {
      bundleVersion: manifest.bundleVersion,
      sourceCommit: manifest.generatedFrom.sourceCommit,
      questionCount: manifest.generatedFrom.questionCount,
      examKeys: listManifestExamKeys(manifest),
      priorityExamKeys: [...priorityExamKeySet],
      manifestSha256: sha256(JSON.stringify(manifest)),
      binasProgressSha256: sha256(JSON.stringify(binasProgress)),
      rubricQuestionCount: rubricQuestions.length,
      rubricQuestionIdsSha256: sha256([...rubricById.keys()].sort().join("\n"))
    },
    instructions: lane === "syllabus" ? [
      "Gebruik uitsluitend de actuele CvTE-syllabi biologie havo/vwo 2028 versie 2 voor CE; geen SLO-indeling vanaf 2029.",
      "Controleer vraag, gedeelde context, officiële antwoordmodel en eventuele aanvulling. Leid de exacte specificatie, beheersingsniveau en het handelingswerkwoord af uit de syllabus, niet uit de examenvraaginstructie.",
      "Behoud alle werkelijk onafhankelijke aanvullende eindtermkoppelingen; forceer geen directe match. Vermeld twijfel als controle nodig.",
      "Behandel de bestaande rubricering als kandidaat, niet als bewijs dat de detailreview al voltooid is.",
      "Geef uitsluitend een conceptresultaat terug met questionId en sourceFingerprint. Wijzig geen bronbestanden en markeer niets als goedgekeurd."
    ] : [
      "Beoordeel iedere BiNaS-verwijzing tegen het vraagbeeld, alle contextfragmenten, het officiële correctievoorschrift en eventuele aanvulling.",
      "Gebruik alleen een BiNaS 7-tabel als die de benodigde kennis of tussenstap rechtstreeks ondersteunt; verzin nooit tabelnummers en kies no_binas_needed wanneer geen directe koppeling bestaat.",
      "Controleer bestaande hintdrafts op biologische juistheid, vraaggerichtheid, aansluiting op het officiële correctievoorschrift en volledigheid; herhaal geen correcte hints zonder reden.",
      "Gebruik BiNaS uitsluitend als naslagverwijzing. Kopieer geen tabeltekst, afbeeldingen, waarden, volledige pagina's of andere beschermde inhoud naar de output.",
      "De BiNaS-PDF wordt nooit in deze batch opgenomen. Een lokale Antigravity-worker kan de privébron alleen gebruiken wanneer die afzonderlijk en rechtmatig lokaal toegankelijk is; Gemini Notebook-bestanden worden niet automatisch aan de CLI gekoppeld.",
      "Geef uitsluitend een conceptresultaat terug met questionId en sourceFingerprint. Wijzig geen bronbestanden en markeer niets als goedgekeurd of gevalideerd."
    ],
    groups: selectedGroups
  };
}

function parseArgs(argv) {
  const options = { ...DEFAULTS, lane: null, out: null };
  for (let index = 2; index < argv.length; index += 1) {
    const arg = argv[index];
    const value = argv[index + 1];
    if (["--lane", "--limit", "--manifest", "--binas-progress", "--rubric", "--bundle-dir", "--out"].includes(arg)) {
      if (!value) fail("Ontbrekende waarde bij " + arg);
      if (arg === "--lane") options.lane = value;
      if (arg === "--limit") options.limit = Number(value);
      if (arg === "--manifest") options.manifest = value;
      if (arg === "--binas-progress") options.binasProgress = value;
      if (arg === "--rubric") options.rubric = value;
      if (arg === "--bundle-dir") options.bundleDirectory = value;
      if (arg === "--out") options.out = value;
      index += 1;
    } else {
      fail("Onbekende optie: " + arg);
    }
  }
  if (!options.lane) fail("Gebruik --lane syllabus of --lane binas.");
  return options;
}

function main() {
  const options = parseArgs(process.argv);
  const root = process.cwd();
  const resolve = value => path.resolve(root, value);
  const manifestPath = resolve(options.manifest);
  const binasPath = resolve(options.binasProgress);
  const rubricPath = resolve(options.rubric);
  const bundleDirectory = resolve(options.bundleDirectory);

  const manifest = readJson(manifestPath, "AI-bronmanifest");
  const binasProgress = readJson(binasPath, "BiNaS-voortgang");
  const rubric = applyExamProgrammeRubricOverrides(
    readJson(rubricPath, "CE-rubricering"),
    readJson(resolve("scripts/exam-programme-rubricering-overrides.json"), "CE-rubriceringscorrecties")
  );

  const result = buildReviewBatch({
    lane: options.lane,
    limit: options.limit,
    manifest,
    binasProgress,
    rubric,
    bundleDirectory,
    bundleReader(directory, relativePath) {
      const filePath = path.resolve(directory, relativePath);
      if (!filePath.startsWith(path.resolve(directory) + path.sep)) {
        fail("Bronbundelpad valt buiten de AI-bronmap.");
      }
      return fs.readFileSync(filePath, "utf8");
    }
  });

  const output = JSON.stringify(result, null, 2) + "\n";
  if (options.out) {
    const outputPath = resolve(options.out);
    fs.mkdirSync(path.dirname(outputPath), { recursive: true });
    fs.writeFileSync(outputPath, output, { encoding: "utf8", flag: "wx", mode: 0o600 });
    console.log("Reviewbatch aangemaakt: " + outputPath);
  } else {
    process.stdout.write(output);
  }
  console.error("Selectie: " + result.selectedQuestionCount + " vragen; resterend in deze lane: " +
    result.remainingCandidateCount + ". Geen bronbestanden of reviewstatussen gewijzigd.");
}

if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) {
  try {
    main();
  } catch (error) {
    console.error("Reviewbatch niet aangemaakt: " + error.message);
    process.exitCode = 1;
  }
}
