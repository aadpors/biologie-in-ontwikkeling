import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";
import { pathToFileURL } from "node:url";

const REQUIRED_CHECKS = [
  "questionMatchesOriginal",
  "contextCompleteAndOrdered",
  "answerModelMatchesOfficialCv",
  "supplementChecked",
  "curriculumMappingChecked"
];

const EXPORT_PURPOSE = "human_source_review_export_not_a_deployment";
const SHA256_PATTERN = /^[a-f0-9]{64}$/i;
const REVIEW_DATE_PATTERN = /^\d{4}-\d{2}-\d{2}$/;

function fail(message) {
  throw new Error(message);
}

function sha256(bytes) {
  return createHash("sha256").update(bytes).digest("hex");
}

function isPlainObject(value) {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

function validateReviewDate(value, questionId) {
  if (typeof value !== "string" || !REVIEW_DATE_PATTERN.test(value)) {
    fail(questionId + ": reviewdatum moet het formaat JJJJ-MM-DD hebben.");
  }
  const parsed = new Date(value + "T00:00:00.000Z");
  if (Number.isNaN(parsed.getTime()) || parsed.toISOString().slice(0, 10) !== value) {
    fail(questionId + ": reviewdatum is geen geldige kalenderdatum.");
  }
}

function validateDecision(decision, questionId, expectedFingerprint) {
  if (!isPlainObject(decision)) fail(questionId + ": reviewbeslissing ontbreekt.");
  if (decision.questionId !== questionId) fail(questionId + ": vraag-ID van de reviewbeslissing wijkt af.");
  if (!["approved", "control_required", "changes_required"].includes(decision.decision)) {
    fail(questionId + ": onbekende reviewbeslissing.");
  }
  if (decision.sourceFingerprint !== expectedFingerprint || !SHA256_PATTERN.test(decision.sourceFingerprint || "")) {
    fail(questionId + ": de reviewbeslissing hoort niet bij de huidige bronfingerprint.");
  }
  if (typeof decision.reviewer !== "string" || !decision.reviewer.trim() || decision.reviewer.trim().length > 100) {
    fail(questionId + ": naam of initialen van de reviewer ontbreken of zijn te lang.");
  }
  validateReviewDate(decision.reviewedAt, questionId);
  if (typeof decision.notes !== "string" || !decision.notes.trim() || decision.notes.trim().length > 3000) {
    fail(questionId + ": een concrete reviewnotitie ontbreekt of is te lang.");
  }
  if (!isPlainObject(decision.checks) ||
      Object.keys(decision.checks).length !== REQUIRED_CHECKS.length ||
      REQUIRED_CHECKS.some(key => typeof decision.checks[key] !== "boolean")) {
    fail(questionId + ": de vijf inhoudelijke reviewchecks ontbreken of hebben een ongeldige waarde.");
  }
  if (decision.decision === "approved" &&
      REQUIRED_CHECKS.some(key => decision.checks[key] !== true)) {
    fail(questionId + ": een goedkeuring vereist alle vijf inhoudelijke reviewchecks.");
  }
}

function expectedApprovalRecord(decision) {
  return {
    sourceFingerprint: decision.sourceFingerprint,
    reviewedBy: decision.reviewer.trim(),
    reviewedAt: decision.reviewedAt,
    reviewNotes: decision.notes.trim()
  };
}

/**
 * Apply a human-reviewed export to a copy of the pending review register.
 * bundleReader receives a checked relative bundle path and returns its exact
 * bytes (Buffer or Uint8Array). This function performs no filesystem writes.
 */
export function applyApprovalExport({
  exportPayload,
  manifest,
  reviewRegister,
  bundleReader
}) {
  if (!isPlainObject(exportPayload) || exportPayload.schemaVersion !== 1 ||
      exportPayload.purpose !== EXPORT_PURPOSE) {
    fail("Dit is geen ondersteund BioScope AI-bronreviewbestand.");
  }
  if (!isPlainObject(manifest) || manifest.schemaVersion !== 1 ||
      !isPlainObject(manifest.questions) || !isPlainObject(manifest.generatedFrom)) {
    fail("Het actuele AI-bronmanifest heeft een onbekende structuur.");
  }
  if (!isPlainObject(reviewRegister) || reviewRegister.schemaVersion !== 1 ||
      !isPlainObject(reviewRegister.questions)) {
    fail("Het actuele reviewregister heeft een onbekende structuur.");
  }
  if (exportPayload.bundleVersion !== manifest.bundleVersion ||
      exportPayload.sourceCommit !== manifest.generatedFrom.sourceCommit) {
    fail("De reviewexport hoort bij een andere datasetversie of broncommit. Maak een nieuwe export vanuit de actuele reviewpagina.");
  }
  if (!Array.isArray(exportPayload.decisions) || !isPlainObject(exportPayload.approvalPatch) ||
      exportPayload.approvalPatch.schemaVersion !== 1 ||
      !isPlainObject(exportPayload.approvalPatch.questions)) {
    fail("De reviewexport mist de beslissingen of approval-patch.");
  }
  if (typeof bundleReader !== "function") fail("Er is geen bundellezer opgegeven.");

  const decisionIds = new Set();
  const approvedIds = [];
  const decisionsById = new Map();

  for (const decision of exportPayload.decisions) {
    const id = decision && decision.questionId;
    if (typeof id !== "string" || !id) fail("Reviewexport bevat een beslissing zonder vraag-ID.");
    if (decisionIds.has(id)) fail(id + ": dubbele reviewbeslissing in de export.");
    decisionIds.add(id);

    const entry = manifest.questions[id];
    const currentRecord = reviewRegister.questions[id];
    if (!entry || !currentRecord) fail(id + ": vraag ontbreekt in het actuele manifest of reviewregister.");
    if (entry.complete !== true || entry.approved !== false || entry.available !== false ||
        entry.reviewStatus !== "pending") {
      fail(id + ": bronbundel is niet volledig of staat niet meer op pending.");
    }
    if (!SHA256_PATTERN.test(entry.bundleSha256 || "") ||
        !SHA256_PATTERN.test(entry.sourceFingerprint || "") ||
        currentRecord.sourceFingerprint !== entry.sourceFingerprint) {
      fail(id + ": het huidige manifest en reviewregister hebben geen overeenkomende SHA-256-fingerprint.");
    }
    if (currentRecord.reviewedBy || currentRecord.reviewedAt) {
      fail(id + ": het reviewregister bevat al een reviewer of reviewdatum; een bestaande goedkeuring wordt niet overschreven.");
    }

    validateDecision(decision, id, entry.sourceFingerprint);
    decisionsById.set(id, decision);

    if (decision.decision === "approved") {
      const expectedPath = /^questions\/[a-z0-9][a-z0-9._-]*\.json$/i;
      if (typeof entry.bundlePath !== "string" || !expectedPath.test(entry.bundlePath)) {
        fail(id + ": onveilig of ongeldig bundelpad in het actuele manifest.");
      }
      const bytes = bundleReader(entry.bundlePath);
      if (!(Buffer.isBuffer(bytes) || bytes instanceof Uint8Array) || bytes.byteLength === 0) {
        fail(id + ": de actuele JSON-bronbundel kon niet worden gelezen.");
      }
      if (sha256(bytes).toLowerCase() !== entry.bundleSha256.toLowerCase()) {
        fail(id + ": de actuele JSON-bronbundel wijkt af van de in het manifest vastgelegde bundelhash.");
      }

      let bundle;
      try {
        bundle = JSON.parse(Buffer.from(bytes).toString("utf8"));
      } catch {
        fail(id + ": de actuele JSON-bronbundel is ongeldig.");
      }
      if (bundle.questionId !== id ||
          bundle.bundleVersion !== manifest.bundleVersion ||
          bundle.complete !== true ||
          bundle.review?.status !== "pending" ||
          bundle.sourceFingerprint !== entry.sourceFingerprint) {
        fail(id + ": de bundelinhoud, status of fingerprint komt niet overeen met het actuele manifest.");
      }
      approvedIds.push(id);
    }
  }

  if (approvedIds.length === 0) fail("De export bevat geen expliciete menselijke brongoedkeuringen; het reviewregister is niet gewijzigd.");

  const patchIds = Object.keys(exportPayload.approvalPatch.questions);
  if (patchIds.length !== approvedIds.length ||
      patchIds.some(id => !approvedIds.includes(id))) {
    fail("De approval-patch bevat vraag-ID's die niet expliciet als goedgekeurd in de beslissingen staan.");
  }

  for (const id of approvedIds) {
    const decision = decisionsById.get(id);
    const patchRecord = exportPayload.approvalPatch.questions[id];
    const expected = expectedApprovalRecord(decision);
    if (!isPlainObject(patchRecord) ||
        patchRecord.sourceFingerprint !== expected.sourceFingerprint ||
        patchRecord.reviewedBy !== expected.reviewedBy ||
        patchRecord.reviewedAt !== expected.reviewedAt ||
        patchRecord.reviewNotes !== expected.reviewNotes) {
      fail(id + ": de approval-patch wijkt af van de bijbehorende menselijke reviewbeslissing.");
    }
  }

  const updatedRegister = JSON.parse(JSON.stringify(reviewRegister));
  for (const id of approvedIds) {
    const record = expectedApprovalRecord(decisionsById.get(id));
    updatedRegister.questions[id] = Object.assign({}, updatedRegister.questions[id], record);
  }
  return {
    reviewRegister: updatedRegister,
    approvedQuestionIds: approvedIds
  };
}

function readJson(filename, label) {
  try {
    return JSON.parse(fs.readFileSync(filename, "utf8"));
  } catch (error) {
    throw new Error(label + " kon niet worden gelezen: " + error.message);
  }
}

function main() {
  const exportPathArg = process.argv[2];
  if (!exportPathArg) {
    console.error("Gebruik: node scripts/apply-ai-source-review.mjs <review-export.json>");
    process.exitCode = 2;
    return;
  }

  const root = process.cwd();
  const outputDirectory = path.resolve(root, "ai-exam-bundles");
  const manifestPath = path.join(outputDirectory, "manifest.json");
  const reviewRegisterPath = path.join(outputDirectory, "reviewed-question-ids.json");
  const exportPath = path.resolve(exportPathArg);

  const exportPayload = readJson(exportPath, "Reviewexport");
  const manifest = readJson(manifestPath, "AI-bronmanifest");
  const reviewRegister = readJson(reviewRegisterPath, "AI-reviewregister");

  const result = applyApprovalExport({
    exportPayload,
    manifest,
    reviewRegister,
    bundleReader(relativePath) {
      const fullPath = path.resolve(outputDirectory, relativePath);
      if (!fullPath.startsWith(outputDirectory + path.sep)) {
        fail("Bundelpad valt buiten ai-exam-bundles.");
      }
      return fs.readFileSync(fullPath);
    }
  });

  // One validated, atomic local file replacement. No git, network, model or
  // deployment action is performed by this command.
  const temporaryPath = reviewRegisterPath + "." + process.pid + ".tmp";
  try {
    fs.writeFileSync(temporaryPath, JSON.stringify(result.reviewRegister, null, 2) + "\n", {
      encoding: "utf8",
      flag: "wx",
      mode: 0o600
    });
    fs.renameSync(temporaryPath, reviewRegisterPath);
  } catch (error) {
    try { fs.unlinkSync(temporaryPath); } catch { /* no temporary file to clean up */ }
    throw error;
  }

  console.log("Reviewregister lokaal bijgewerkt voor " + result.approvedQuestionIds.length + " expliciet goedgekeurde bronbundel(s): " +
    result.approvedQuestionIds.join(", "));
  console.log("Geen commit, push, modelaanroep, Worker-deployment of Supabase-wijziging uitgevoerd.");
}

if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) {
  try {
    main();
  } catch (error) {
    console.error("AI-bronreview import geweigerd:", error.message);
    process.exitCode = 1;
  }
}
