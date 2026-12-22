import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";
import { pathToFileURL } from "node:url";

const REPOSITORY = "aadpors/biologie-in-ontwikkeling";
const SOURCE_PREFIX = "/examenverwerker/0.19/synced-data/";
const LEVEL_PREFIX = { havo: "ha", vwo: "vw" };
const QUESTION_KIND = { open: "open", meerkeuze: "mcq", gesloten: "closed" };
const MAX_BUNDLE_IMAGE_BYTES = 1_000_000;
const MAX_BUNDLE_IMAGE_TOTAL_BYTES = 1_000_000;
const TEXT_NORMALIZATION_REVISION = "2026-12-22.pua-pdf-fonts-v1";

// Embedded PDF fonts can leak private-use glyphs into extracted text. Normalize
// only the AI bundle's text layer; original exam data and source PDFs stay intact.
const EXAM_TEXT_GLYPH_REPLACEMENTS = new Map([
  ["\uF02D", "•"],
  ["\uF020", " "],
  ["\uF0B4", "×"],
  ["\uF0E0", "→"],
  ["\uF044", "Δ"],
  ["\uF02B", "+"]
]);

// This one reviewed standalone item has its complete stem (including the local
// biological context) inside the selected question crop. It has no separate
// context fragment by design; every other standalone item still fails closed.
const REVIEWED_SELF_CONTAINED_QUESTION_EVIDENCE = {
  "havo-2022-t3-q08": "Broncontrole 22 december 2026: de definitieve vraaguitsnede bevat de volledige stemtekst over Brandon en zijn getrainde hart, gevolgd door alle drie de juist/onjuist-uitspraken. De officiële CV-afbeelding is als afzonderlijk bronbeeld aanwezig. Er is voor deze vraag geen afzonderlijk contextfragment geselecteerd."
};

export function normalizeExamText(value) {
  if (typeof value !== "string") return value;
  let normalized = value;
  for (const [source, replacement] of EXAM_TEXT_GLYPH_REPLACEMENTS) {
    normalized = normalized.split(source).join(replacement);
  }
  return normalized.replace(/(^|\n)([ \t]*)•[ \t]*/g, "$1$2• ");
}

function normalizeExamTextTree(value) {
  if (typeof value === "string") return normalizeExamText(value);
  if (Array.isArray(value)) return value.map(normalizeExamTextTree);
  if (value && typeof value === "object") {
    return Object.fromEntries(Object.entries(value).map(([key, child]) => [key, normalizeExamTextTree(child)]));
  }
  return value;
}

export function sha256(value) {
  return createHash("sha256").update(value).digest("hex");
}

export function answerSnippetFilename(question) {
  const level = LEVEL_PREFIX[question.level];
  const kind = QUESTION_KIND[question.interactionType];
  if (!level || !kind) return null;
  const year = String(question.year).slice(-2);
  return `cv-${level}${year}t${question.period}-${kind}-${Number(question.number)}.jpg`;
}

function sourcePathFromUrl(url, sourceRoot) {
  const parsed = new URL(url);
  if (parsed.protocol !== "https:" || parsed.hostname !== "raw.githubusercontent.com") {
    throw new Error("Bronafbeelding verwijst niet naar de vastgelegde GitHub-bron: " + url);
  }
  const index = parsed.pathname.indexOf(SOURCE_PREFIX);
  if (index < 0) throw new Error("Bronafbeelding verwijst niet naar de vastgelegde Examenverwerker-snapshot: " + url);
  const relative = decodeURIComponent(parsed.pathname.slice(index + SOURCE_PREFIX.length));
  const result = path.resolve(sourceRoot, relative);
  const root = path.resolve(sourceRoot) + path.sep;
  if (!result.startsWith(root)) throw new Error("Bronafbeelding valt buiten de synchronisatiesnapshot.");
  return result;
}

function readSourceImage(url, sourceRoot, kind, alt) {
  const filename = sourcePathFromUrl(url, sourceRoot);
  if (!fs.existsSync(filename)) return null;
  const bytes = fs.readFileSync(filename);
  if (!bytes.length) return null;
  const extension = path.extname(filename).toLowerCase();
  const contentType = extension === ".png" ? "image/png" : extension === ".jpg" || extension === ".jpeg" ? "image/jpeg" : null;
  if (!contentType) throw new Error("Onbekend afbeeldingstype in AI-bron: " + filename);
  return { kind, url, sha256: sha256(bytes), contentType, sizeBytes: bytes.length, alt };
}

function readSnippetImage(filename, kind, alt, repositoryRoot) {
  const fullPath = path.resolve(repositoryRoot, filename);
  if (!fullPath.startsWith(path.resolve(repositoryRoot) + path.sep) || !fs.existsSync(fullPath)) return null;
  const bytes = fs.readFileSync(fullPath);
  if (!bytes.length) return null;
  const digest = sha256(bytes);
  const url = `https://raw.githubusercontent.com/${REPOSITORY}/main/${filename}?v=${digest}`;
  return { kind, url, sha256: digest, contentType: "image/jpeg", sizeBytes: bytes.length, alt };
}

function hasCorrectionSupplement(question, exam) {
  return String(question.answerText || "").toLowerCase().includes("aanvulling:") &&
    (exam.sourceDocuments || []).some(document => document.type === "aanvulling_correctievoorschrift");
}


function sourceDocumentDescriptor(document) {
  const chunks = Array.isArray(document.chunks) ? document.chunks.map(chunk => ({
    url: typeof chunk.url === "string" ? chunk.url : null,
    sha256: chunk.sha256 || null,
    sizeBytes: Number.isInteger(Number(chunk.sizeBytes)) ? Number(chunk.sizeBytes) : null
  })) : [];
  return {
    type: document.type || "overig",
    label: document.label || "Examenmateriaal (PDF)",
    filename: document.filename || null,
    url: typeof document.url === "string" ? document.url : null,
    external: document.external === true,
    publisher: document.publisher || null,
    reviewed: document.reviewed === true,
    sha256: document.sha256 || null,
    sizeBytes: Number.isInteger(Number(document.sizeBytes)) ? Number(document.sizeBytes) : null,
    chunks
  };
}

export function createQuestionBundle(dataset, question, context, exam, sourceRoot, repositoryRoot, reviewRecord = null) {
  if (!question || !context || !exam) throw new Error("Een AI-bronbundel mist een vraag, contextgroep of examen.");
  const normalizedAnswerText = normalizeExamText(question.answerText);
  const normalizedClassification = normalizeExamTextTree(question.classification || null);
  const relevantFragments = (context.fragments || [])
    .filter(fragment => (fragment.questionNumbers || []).map(Number).includes(Number(question.number)))
    .sort((a, b) => Number(a.order || 0) - Number(b.order || 0));

  const images = [];
  for (const fragment of relevantFragments) {
    const image = readSourceImage(
      fragment.imageUrl,
      sourceRoot,
      "context",
      "Contextfragment " + (fragment.order || "") + " bij " + context.title
    );
    if (image) images.push(image);
  }

  for (const questionImage of question.questionImages || []) {
    const image = readSourceImage(
      questionImage.url,
      sourceRoot,
      "question",
      "Examenopgave " + question.number
    );
    if (image) images.push(image);
  }

  const snippetFilename = answerSnippetFilename(question);
  const answerModel = snippetFilename
    ? readSnippetImage("exam-snippets/" + snippetFilename, "official_answer_model", "Officieel correctievoorschrift bij vraag " + question.number, repositoryRoot)
    : null;
  if (answerModel) images.push(answerModel);

  const supplementFilename = snippetFilename ? snippetFilename.slice(0, -4) + "-amendment.jpg" : null;
  const supplementImage = supplementFilename && hasCorrectionSupplement(question, exam)
    ? readSnippetImage("exam-snippets/" + supplementFilename, "official_correction_supplement", "Officiële aanvulling op het correctievoorschrift bij vraag " + question.number, repositoryRoot)
    : null;
  if (supplementImage) images.push(supplementImage);

  // A complete bundle must contain every relevant source fragment, not merely
  // one successful image from each category. Missing images must fail closed.
  const contextImageCount = images.filter(image => image.kind === "context").length;
  const questionImageCount = images.filter(image => image.kind === "question").length;
  const expectedContextImageCount = relevantFragments.length;
  const expectedQuestionImageCount = (question.questionImages || []).length;
  const standaloneContextEvidence = context.standalone === true &&
    expectedContextImageCount === 0 &&
    expectedQuestionImageCount === 1 &&
    question.answerText?.trim()
      ? REVIEWED_SELF_CONTAINED_QUESTION_EVIDENCE[question.id] || null
      : null;
  const questionHasQuestionImage = expectedQuestionImageCount > 0 &&
    questionImageCount === expectedQuestionImageCount;
  const questionHasContext = expectedContextImageCount > 0
    ? contextImageCount === expectedContextImageCount
    : Boolean(standaloneContextEvidence && questionHasQuestionImage);
  const questionHasAnswerModel = Boolean(answerModel);
  const imageTypesComplete = images.every(image => ["image/png", "image/jpeg"].includes(image.contentType));
  const imageSizesComplete = images.every(image =>
    Number.isInteger(image.sizeBytes) && image.sizeBytes > 0 && image.sizeBytes <= MAX_BUNDLE_IMAGE_BYTES
  ) && images.reduce((total, image) => total + image.sizeBytes, 0) <= MAX_BUNDLE_IMAGE_TOTAL_BYTES;
  const maxPoints = Number(question.maxPoints);
  const multipleChoiceKeyComplete = question.interactionType !== "meerkeuze" || (
    Array.isArray(question.correctAnswerLetters) && question.correctAnswerLetters.length > 0
  ) || Boolean(question.correctAnswerLetter);
  const closedAnswerKeyComplete = question.interactionType !== "gesloten" || (
    Array.isArray(question.closedAnswerCorrectOptions) &&
    question.closedAnswerCorrectOptions.length > 0 &&
    Array.isArray(question.closedAnswerScoreMap) &&
    question.closedAnswerScoreMap.length === question.closedAnswerCorrectOptions.length + 1 &&
    question.closedAnswerScoreMap.every(value => Number.isInteger(Number(value)) && Number(value) >= 0)
  );
  const answerSourceComplete = question.interactionType === "open" ? questionHasAnswerModel : true;
  const correctionSupplementRequired = hasCorrectionSupplement(question, exam);
  const correctionSupplementComplete = !correctionSupplementRequired || Boolean(supplementImage);
  const complete = Boolean(
    question.answerText?.trim() &&
    Number.isInteger(maxPoints) && maxPoints > 0 &&
    questionHasContext &&
    questionHasQuestionImage &&
    answerSourceComplete &&
    correctionSupplementComplete &&
    multipleChoiceKeyComplete &&
    closedAnswerKeyComplete &&
    ["open", "meerkeuze", "gesloten"].includes(question.interactionType) &&
    imageTypesComplete &&
    imageSizesComplete &&
    images.length <= 8
  );

  const sourceFingerprintPayload = {
    schemaVersion: 1,
    examDataVersion: dataset.dataVersion,
    sourceCommit: dataset.source?.commit || "",
    question: {
      id: question.id,
      examId: question.examId,
      number: question.number,
      interactionType: question.interactionType,
      maxPoints: question.maxPoints,
      options: question.options || [],
      classification: normalizedClassification,
      answerText: normalizedAnswerText,
      studyReferences: question.studyReferences || [],
      textNormalizationRevision: TEXT_NORMALIZATION_REVISION,
      correctAnswerLetters: question.correctAnswerLetters || (question.correctAnswerLetter ? [question.correctAnswerLetter] : []),
      closedAnswerForm: question.closedAnswerForm || null,
      closedAnswerItemCount: Number.isInteger(question.closedAnswerItemCount)
        ? question.closedAnswerItemCount
        : Array.isArray(question.closedAnswerCorrectOptions) ? question.closedAnswerCorrectOptions.length : null,
      closedAnswerCorrectOptions: question.closedAnswerCorrectOptions || null,
      closedAnswerScoreMap: question.closedAnswerScoreMap || null,
      scoreOverride: question.scoreOverride || null
    },
    context: {
      id: context.id,
      title: context.title,
      description: context.description || "",
      standalone: context.standalone === true,
      standaloneEvidence: standaloneContextEvidence,
      questionNumbers: context.questionNumbers || [],
      fragments: relevantFragments.map(fragment => ({ id: fragment.id, order: fragment.order, imageUrl: fragment.imageUrl }))
    },
    sourceDocuments: (exam.sourceDocuments || []).map(document => sourceDocumentDescriptor(document)),
    images: images.map(({ kind, url, sha256: digest, contentType }) => ({ kind, url, sha256: digest, contentType }))
  };
  const sourceFingerprint = sha256(JSON.stringify(sourceFingerprintPayload));
  const approved = Boolean(
    complete &&
    reviewRecord &&
    reviewRecord.sourceFingerprint === sourceFingerprint &&
    reviewRecord.reviewedBy &&
    reviewRecord.reviewedAt
  );

  const bundle = {
    schemaVersion: 1,
    bundleVersion: dataset.dataVersion,
    questionId: question.id,
    complete,
    review: {
      status: approved ? "approved" : "pending",
      reviewedBy: approved ? reviewRecord.reviewedBy : null,
      reviewedAt: approved ? reviewRecord.reviewedAt : null,
      reviewNotes: approved ? (reviewRecord.reviewNotes || "") : "Wacht op inhoudelijke controle door BioScope."
    },
    sourceFingerprint,
    exam: {
      id: exam.id,
      level: exam.level,
      year: exam.year,
      period: exam.period
    },
    context: {
      id: context.id,
      title: context.title,
      description: context.description || "",
      standalone: context.standalone === true,
      standaloneEvidence: standaloneContextEvidence,
      questionNumbers: context.questionNumbers || [],
      fragments: relevantFragments.map(fragment => ({
        id: fragment.id,
        title: fragment.title || "",
        order: fragment.order,
        pageNumber: fragment.pageNumber ?? null
      }))
    },
    question: {
      id: question.id,
      number: question.number,
      interactionType: question.interactionType,
      answerKind: question.answerKind,
      maxPoints: question.maxPoints,
      options: question.options || [],
      classification: normalizedClassification,
      studyReferences: question.studyReferences || []
    },
    officialAssessment: {
      answerText: normalizedAnswerText,
      maxPoints: question.maxPoints,
      cvMaxPoints: question.cvMaxPoints ?? null,
      correctAnswerLetters: question.correctAnswerLetters || (question.correctAnswerLetter ? [question.correctAnswerLetter] : []),
      closedAnswerForm: question.closedAnswerForm || null,
      closedAnswerItemCount: Number.isInteger(question.closedAnswerItemCount)
        ? question.closedAnswerItemCount
        : Array.isArray(question.closedAnswerCorrectOptions) ? question.closedAnswerCorrectOptions.length : null,
      closedAnswerCorrectOptions: question.closedAnswerCorrectOptions || null,
      closedAnswerScoreMap: question.closedAnswerScoreMap || null,
      scoreOverride: question.scoreOverride || null
    },
    images,
    sources: (exam.sourceDocuments || []).map(document => sourceDocumentDescriptor(document)),
    provenance: {
      repository: REPOSITORY,
      datasetVersion: dataset.dataVersion,
      sourceCommit: dataset.source?.commit || "",
      sourceBranch: dataset.source?.branch || "",
      questionId: question.id,
      contextGroupId: context.id
    }
  };

  return { bundle, sourceFingerprint, complete, approved };
}

export async function buildAiBundles({ datasetPath, sourceRoot, outputDir, repositoryRoot, reviewPath }) {
  const dataset = JSON.parse(fs.readFileSync(datasetPath, "utf8"));
  const review = JSON.parse(fs.readFileSync(reviewPath, "utf8"));
  if (review.schemaVersion !== 1 || !review.questions || typeof review.questions !== "object") {
    throw new Error("AI-bundelreview heeft een onbekende schema-indeling.");
  }
  const contexts = new Map((dataset.contextGroups || []).map(group => [group.id, group]));
  const exams = new Map((dataset.exams || []).map(exam => [exam.examId || exam.id, exam]));
  fs.mkdirSync(path.join(outputDir, "questions"), { recursive: true });

  const manifest = {
    schemaVersion: 1,
    bundleVersion: dataset.dataVersion,
    repository: REPOSITORY,
    generatedFrom: {
      sourceCommit: dataset.source?.commit || "",
      dataVersion: dataset.dataVersion,
      questionCount: (dataset.questions || []).length
    },
    totals: { questionCount: (dataset.questions || []).length, complete: 0, approved: 0, pending: 0, incomplete: 0 },
    questions: {}
  };

  for (const question of dataset.questions || []) {
    const context = contexts.get(question.contextGroupId);
    const exam = exams.get(question.examId);
    if (!context || !exam) {
      manifest.questions[question.id] = { available: false, reason: "missing_context_or_exam" };
      manifest.totals.incomplete++;
      continue;
    }

    const reviewRecord = review.questions[question.id] || null;
    const built = createQuestionBundle(dataset, question, context, exam, sourceRoot, repositoryRoot, reviewRecord);
    const bundleText = JSON.stringify(built.bundle, null, 2) + "\n";
    const bundleSha256 = sha256(bundleText);
    const bundleFilename = question.id + "-" + bundleSha256.slice(0, 16) + ".json";
    const relativeBundlePath = "questions/" + bundleFilename;
    fs.writeFileSync(path.join(outputDir, relativeBundlePath), bundleText);

    if (built.complete) manifest.totals.complete++;
    if (built.approved) manifest.totals.approved++;
    else if (built.complete) manifest.totals.pending++;
    else manifest.totals.incomplete++;

    manifest.questions[question.id] = {
      complete: built.complete,
      approved: built.approved,
      available: built.approved,
      reason: built.approved ? null : built.complete ? "awaiting_content_review" : "incomplete_source_bundle",
      reviewStatus: built.bundle.review.status,
      sourceFingerprint: built.sourceFingerprint,
      bundlePath: relativeBundlePath,
      bundleSha256
    };
  }

  fs.mkdirSync(outputDir, { recursive: true });
  fs.writeFileSync(path.join(outputDir, "manifest.json"), JSON.stringify(manifest, null, 2) + "\n");
  return manifest;
}

if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) {
  const [datasetPath, sourceRoot, outputDir = "ai-exam-bundles", reviewPath = "ai-exam-bundles/reviewed-question-ids.json"] = process.argv.slice(2);
  if (!datasetPath || !sourceRoot) {
    console.error("Gebruik: node scripts/build-ai-exam-bundles.mjs <dataset.json> <synced-data-root> [output-dir] [review-file]");
    process.exit(2);
  }
  try {
    const manifest = await buildAiBundles({
      datasetPath,
      sourceRoot,
      outputDir,
      repositoryRoot: process.cwd(),
      reviewPath
    });
    console.log("AI-bronbundels gebouwd:", JSON.stringify(manifest.totals));
  } catch (error) {
    console.error("AI-bronbundels bouwen mislukt:", error.message);
    process.exit(1);
  }
}
