#!/usr/bin/env node
/**
 * Build a privacy-safe BiNaS reference index and resumable review queue.
 * This script reads only the public exam bundle manifest and editorial overrides.
 * It never reads, copies, embeds, or uploads a BiNaS PDF or table content.
 */
import fs from "node:fs";
import path from "node:path";

const root = process.cwd();
const overridePath = path.join(root, "ai-exam-bundles", "editorial-overrides.json");
const manifestPath = path.join(root, "ai-exam-bundles", "manifest.json");
const indexPath = path.join(root, "ai-exam-bundles", "binas-reference-index.json");
const progressPath = path.join(root, "ai-exam-bundles", "binas-review-progress.json");

const overrides = JSON.parse(fs.readFileSync(overridePath, "utf8"));
const manifest = JSON.parse(fs.readFileSync(manifestPath, "utf8"));
const existingProgress = fs.existsSync(progressPath)
  ? JSON.parse(fs.readFileSync(progressPath, "utf8"))
  : { schemaVersion: 1, questions: {} };

const questions = manifest.questions || {};
const overrideQuestions = overrides.questions || {};
const tableMap = new Map();
const questionRecords = {};
const manuallyVerifiedQuestionIds = new Set(
  Object.values(existingProgress.questions || {})
    .filter(record => ["reference_verified", "validated"].includes(record.status) &&
      record.sourceFingerprint === manifest.questions?.[record.questionId]?.sourceFingerprint)
    .map(record => record.questionId)
    .filter(Boolean)
);

for (const [questionId, manifestRecord] of Object.entries(questions)) {
  const override = overrideQuestions[questionId] || {};
  const refs = (override.referenceResources || [])
    .filter(resource => resource && resource.title === "BiNaS")
    .map(resource => ({
      edition: resource.edition || "onbekend",
      table: String(resource.table || "").trim(),
      pageNumbers: Array.isArray(resource.pageNumbers)
        ? [...new Set(resource.pageNumbers.filter(page => Number.isInteger(page) && page >= 1 && page <= 318))].sort((a, b) => a - b)
        : [],
      components: Array.isArray(resource.components)
        ? [...new Set(resource.components.filter(value => typeof value === "string" && value.trim().length >= 3 && value.trim().length <= 120).map(value => value.trim()))]
        : [],
      availabilityPolicy: resource.availabilityPolicy || ""
    }));
  const uniqueRefs = refs.filter((ref, index) =>
    ref.table && refs.findIndex(other => other.edition === ref.edition && other.table === ref.table) === index
  );

  for (const ref of uniqueRefs) {
    const key = ref.edition + "|" + ref.table;
    if (!tableMap.has(key)) tableMap.set(key, { edition: ref.edition, table: ref.table, questionIds: [], policies: [], questionEvidence: [] });
    const entry = tableMap.get(key);
    entry.questionIds.push(questionId);
    if (ref.availabilityPolicy && !entry.policies.includes(ref.availabilityPolicy)) entry.policies.push(ref.availabilityPolicy);
    if (ref.pageNumbers.length || ref.components.length) {
      entry.questionEvidence.push({
        questionId,
        pageNumbers: ref.pageNumbers,
        components: ref.components
      });
    }
  }

  const old = existingProgress.questions?.[questionId] || {};
  const hasRefs = uniqueRefs.length > 0;
  const hasHints = Array.isArray(override.preparedHints) && override.preparedHints.length > 0;
  const sameSource = old.sourceFingerprint === manifestRecord.sourceFingerprint ||
    old.sourceFingerprint === manifestRecord.legacySourceFingerprint;
  questionRecords[questionId] = {
    questionId,
    bundleComplete: manifestRecord.complete === true,
    sourceFingerprint: manifestRecord.sourceFingerprint || null,
    status: sameSource && old.status ? old.status : (hasRefs ? "existing_reference_needs_verification" : "not_started"),
    referenceTables: uniqueRefs.map(ref => ({
      edition: ref.edition,
      table: ref.table,
      pageNumbers: ref.pageNumbers,
      components: ref.components
    })),
    privateSourceEvidence: sameSource ? (old.privateSourceEvidence || null) : null,
    hintsStatus: sameSource && old.hintsStatus ? old.hintsStatus : (hasHints ? "drafted" : "not_written"),
    lastReviewedAt: sameSource ? (old.lastReviewedAt || null) : null,
    reviewer: sameSource ? (old.reviewer || null) : null,
    notes: sameSource ? (old.notes || "") : "Bronfingerprint gewijzigd; eerdere BiNaS-reviewstatus vervallen."
  };
}

const tables = [...tableMap.values()]
  .map(entry => {
    const questionIds = [...new Set(entry.questionIds)].sort();
    const verifiedQuestionIds = questionIds.filter(questionId => manuallyVerifiedQuestionIds.has(questionId));
    const verificationStatus = verifiedQuestionIds.length === 0
      ? "reference_only_not_content_verified"
      : verifiedQuestionIds.length === questionIds.length
        ? "all_question_references_verified"
        : "partially_question_references_verified";
    return {
      ...entry,
      questionIds,
      verifiedQuestionIds,
      title: null,
      titleStatus: "not_checked_against_private_binas_7",
      questionEvidence: entry.questionEvidence.sort((a, b) => a.questionId.localeCompare(b.questionId)),
      verificationStatus
    };
  })
  .sort((a, b) => a.edition.localeCompare(b.edition, "nl") || a.table.localeCompare(b.table, "nl"));

const index = {
  schemaVersion: 1,
  generatedAt: new Date().toISOString(),
  source: {
    manifest: "ai-exam-bundles/manifest.json",
    editorialOverrides: "ai-exam-bundles/editorial-overrides.json",
    questionCount: Object.keys(questions).length
  },
  rightsAndPrivacy: "BiNaS is a privately held reference only. This file contains table identifiers and BioScope question IDs; no BiNaS text, images, scans, or extracted table contents.",
  totals: { uniqueTableReferences: tables.length, questionsWithBiNaSReference: Object.values(questionRecords).filter(q => q.referenceTables.length).length },
  tables
};

const progress = {
  schemaVersion: 1,
  generatedAt: new Date().toISOString(),
  purpose: "Resumable editorial workflow status; not a content approval or public deployment signal.",
  statuses: {
    not_started: "Vraag nog niet inhoudelijk op BiNaS gecontroleerd.",
    existing_reference_needs_verification: "Er staat al een tabelverwijzing; tabel en relevantie nog controleren in eigen BiNaS 7.",
    reference_verified: "Tabelidentiteit en relevantie bij deze vraag handmatig gecontroleerd.",
    no_binas_needed: "Vraag beoordeeld; geen BiNaS-koppeling nodig.",
    hints_drafted: "Vraaggerichte hints opgesteld; inhoudelijke controle nog nodig.",
    machine_hints_drafted: "Twee modellen hebben een hintkandidaat opgesteld; originele BiNaS-pagina ontbreekt, dus niet inhoudelijk gevalideerd.",
    control_required: "Automatische verwerking is gestopt wegens een inhoudelijke onzekerheid of bronprobleem.",
    validated: "Verwijzing, hints en aansluiting op correctievoorschrift gecontroleerd."
  },
  totals: {
    questionCount: Object.keys(questionRecords).length,
    existingReferences: Object.values(questionRecords).filter(q => q.status === "existing_reference_needs_verification").length,
    notStarted: Object.values(questionRecords).filter(q => q.status === "not_started").length,
    referenceVerified: Object.values(questionRecords).filter(q => q.status === "reference_verified").length,
    noBinasNeeded: Object.values(questionRecords).filter(q => q.status === "no_binas_needed").length,
    hintsDrafted: Object.values(questionRecords).filter(q => q.status === "hints_drafted").length,
    machineHintsDrafted: Object.values(questionRecords).filter(q => q.status === "machine_hints_drafted").length,
    controlRequired: Object.values(questionRecords).filter(q => q.status === "control_required").length,
    validated: Object.values(questionRecords).filter(q => q.status === "validated").length
  },
  questions: questionRecords
};

fs.writeFileSync(indexPath, JSON.stringify(index, null, 2) + "\n");
fs.writeFileSync(progressPath, JSON.stringify(progress, null, 2) + "\n");
console.log(JSON.stringify({ indexPath, progressPath, ...index.totals, progressTotals: progress.totals }, null, 2));
