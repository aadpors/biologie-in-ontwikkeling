#!/usr/bin/env node
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { execFileSync } from "node:child_process";
import {
  CLOUDFLARE_MODELS,
  sha256,
  validateBinasResult,
  validateSyllabusResult,
  validateReviewerAttestation,
  reviewerAssessmentMatchesPrimary,
  isRetryableModelOutputFailure
} from "./cloudflare-content-review-utils.mjs";

const ROOT = process.cwd();

function readJson(file, label) {
  try {
    return JSON.parse(fs.readFileSync(file, "utf8"));
  } catch (error) {
    throw new Error(label + " kon niet worden gelezen: " + error.message);
  }
}

function writeJson(file, value) {
  fs.writeFileSync(file, JSON.stringify(value, null, 2) + "\n");
}

function requireHash(value, label) {
  if (typeof value !== "string" || !/^[a-f0-9]{64}$/i.test(value)) throw new Error("Ongeldige " + label + ".");
}

export function validateReviewEnvelope(review, currentRepositoryCommit) {
  if (review?.schemaVersion !== 1 || !["syllabus", "binas"].includes(review?.lane) || !Array.isArray(review?.results)) return false;
  return review.purpose === "machine_review_candidate_not_approval" &&
    review.models?.primary === CLOUDFLARE_MODELS.primary &&
    review.models?.verifier === CLOUDFLARE_MODELS.verifier &&
    validateReviewRepositoryCommit(review.repositoryCommit, currentRepositoryCommit) &&
    Number.isFinite(Date.parse(review.createdAt));
}

export function validatePrimaryStatus(lane, itemStatus, primaryStatus) {
  if (lane === "syllabus") return itemStatus === "machine_verified" && primaryStatus === "ready";
  if (lane === "binas" && itemStatus === "machine_verified_no_binas_needed") return primaryStatus === "no_binas_needed";
  if (lane === "binas" && itemStatus === "machine_verified_binas_reference") return primaryStatus === "ready";
  return false;
}

export function validatePrivateBinasEvidence(evidence) {
  if (!evidence || evidence.region !== "EEUR" ||
      !/^[a-f0-9]{64}$/i.test(evidence.sourcePdfSha256 || "") ||
      !Array.isArray(evidence.pages) ||
      evidence.pages.length < 1 || evidence.pages.length > 4) return false;
  const pageNumbers = evidence.pages.map(page => page?.pageNumber);
  return new Set(pageNumbers).size === pageNumbers.length && evidence.pages.every(page =>
    Number.isInteger(page.pageNumber) &&
    page.pageNumber >= 1 && page.pageNumber <= 318 &&
    /^[a-f0-9]{64}$/i.test(page.sha256 || "") &&
    Number.isInteger(page.sizeBytes) &&
    page.sizeBytes > 0 && page.sizeBytes <= 1_000_000
  );
}

export function validateBundleBinding(item, manifestEntry) {
  if (!item || !manifestEntry || typeof item.bundlePath !== "string" ||
      !/^questions\/[a-z0-9][a-z0-9._-]*\.json$/i.test(item.bundlePath)) return false;
  return manifestEntry.sourceFingerprint === item.sourceFingerprint &&
    manifestEntry.bundlePath === item.bundlePath &&
    manifestEntry.bundleSha256 === item.bundleSha256 &&
    /^[a-f0-9]{64}$/i.test(item.sourceFingerprint || "") &&
    /^[a-f0-9]{64}$/i.test(item.bundleSha256 || "");
}

function choosePreparedHints(binasRecord, existingOverride, proposedHints) {
  const existingHints = Array.isArray(existingOverride?.preparedHints)
    ? existingOverride.preparedHints
    : [];
  const preserveValidatedHints = binasRecord?.hintsStatus === "validated" &&
    existingHints.length === 2 &&
    existingHints.every((hint, index) =>
      hint && Number(hint.stage) === index + 1 &&
      typeof hint.text === "string" && hint.text.trim().length >= 24
    );
  return {
    hints: preserveValidatedHints ? existingHints : proposedHints,
    status: preserveValidatedHints ? "validated" : "drafted",
    preserved: preserveValidatedHints
  };
}

export function isPriorReviewTerminal(prior) {
  if (!prior || typeof prior !== "object") return false;
  if (["machine_verified", "machine_verified_no_binas_needed", "machine_verified_binas_reference"].includes(prior.status)) {
    return true;
  }
  if (prior.status === "control_required") {
    return !isRetryableModelOutputFailure(prior.errors);
  }
  return false;
}

export function validateReviewRepositoryCommit(reviewCommit, currentRepositoryCommit) {
  return /^[a-f0-9]{40}$/i.test(reviewCommit || "") &&
    /^[a-f0-9]{40}$/i.test(currentRepositoryCommit || "") &&
    reviewCommit.toLowerCase() === currentRepositoryCommit.toLowerCase();
}

export function validateSyllabusForApply(primary, { question, questionId, sourceFingerprint, taxonomy }) {
  if (!question || !["havo", "vwo"].includes(question.level) || !taxonomy) {
    return { valid: false, errors: ["apply_time_syllabus_context_missing"] };
  }
  // The persisted rubric records do not carry the runtime identity fields used
  // by validateSyllabusResult. Bind those from the fingerprint-checked review item.
  const validationQuestion = { ...question, questionId, sourceFingerprint };
  const specificationText = taxonomy.rubriceringGuidance2028
    ?.specificationTextByLevel?.[question.level]?.content || "";
  return validateSyllabusResult(primary, {
    question: validationQuestion,
    taxonomy,
    specificationText,
    level: question.level
  });
}

function main() {
  const resultPath = process.argv[2];
  if (!resultPath) throw new Error("Gebruik: node scripts/apply-cloudflare-content-review.mjs <review-result.json>");
  const review = readJson(path.resolve(ROOT, resultPath), "AI-reviewresultaat");
  const currentRepositoryCommit = execFileSync("git", ["rev-parse", "HEAD"], {
    cwd: ROOT,
    encoding: "utf8"
  }).trim();
  if (!validateReviewEnvelope(review, currentRepositoryCommit)) {
    throw new Error("Reviewherkomst, schema, modelidentiteit, repositorycommit of tijdstempel is ongeldig of wijkt af van de actuele checkout; niets toegepast.");
  }

  const manifest = readJson(path.join(ROOT, "ai-exam-bundles/manifest.json"), "AI-bronmanifest");
  const ledgerPath = path.join(ROOT, "ai-exam-bundles/cloudflare-ai-review-ledger.json");
  const ledger = fs.existsSync(ledgerPath)
    ? readJson(ledgerPath, "Cloudflare-reviewledger")
    : { schemaVersion: 1, purpose: "audit metadata only; not a learner approval register", questions: {} };

  const applied = [];
  const skipped = [];
  const rubricPath = path.join(ROOT, "scripts/exam-programme-rubricering.json");
  const overridesPath = path.join(ROOT, "ai-exam-bundles/editorial-overrides.json");
  const progressPath = path.join(ROOT, "ai-exam-bundles/binas-review-progress.json");
  const binasIndex = review.lane === "binas"
    ? readJson(path.join(ROOT, "ai-exam-bundles/binas-reference-index.json"), "BiNaS-index")
    : null;
  const rubric = review.lane === "syllabus" ? readJson(rubricPath, "CE-rubricering") : null;
  const taxonomy = review.lane === "syllabus"
    ? readJson(path.join(ROOT, "examenverwerker/0.19/rubricering-taxonomy.json"), "CvTE-taxonomie")
    : null;
  const overrides = review.lane === "binas" ? readJson(overridesPath, "AI-redactionele overrides") : null;
  const progress = review.lane === "binas" ? readJson(progressPath, "BiNaS-reviewstatus") : null;
  const questionById = new Map((rubric?.questions || []).map(question => {
    const id = question.level + "-" + question.year + "-t" + question.period + "-q" + String(question.question_number).padStart(2, "0");
    return [id, question];
  }));

  for (const item of review.results) {
    const questionId = item.questionId;
    const allowedStatuses = review.lane === "syllabus"
      ? new Set(["machine_verified", "control_required", "deferred"])
      : new Set(["machine_verified_no_binas_needed", "candidate_requires_private_binas_page", "control_required", "deferred"]);
    if (!allowedStatuses.has(item.status)) {
      skipped.push({ questionId, reason: "unsupported_review_status" });
      continue;
    }
    if (item.status === "deferred") {
      skipped.push({ questionId, reason: "temporary_cloudflare_or_network_failure" });
      continue;
    }
    if (!Number.isInteger(item.imageCount) || item.imageCount < 0 ||
        !["verified_sha256", "not_required", "not_verified"].includes(item.imageIntegrity) ||
        (item.status.startsWith("machine_verified") || item.status === "candidate_requires_private_binas_page") &&
          ((item.imageCount > 0 && item.imageIntegrity !== "verified_sha256") ||
           (item.imageCount === 0 && item.imageIntegrity !== "not_required"))) {
      skipped.push({ questionId, reason: "image_integrity_attestation_missing_or_invalid" });
      continue;
    }
    const manifestEntry = manifest.questions?.[questionId];
    if (!validateBundleBinding(item, manifestEntry)) {
      skipped.push({ questionId, reason: "manifest_or_source_fingerprint_changed_or_unsafe_bundle_path" });
      continue;
    }
    requireHash(item.sourceFingerprint, "sourceFingerprint");
    requireHash(item.bundleSha256, "bundleSha256");
    const bundleFile = path.resolve(ROOT, "ai-exam-bundles", item.bundlePath);
    if (!bundleFile.startsWith(path.resolve(ROOT, "ai-exam-bundles") + path.sep) ||
        !fs.existsSync(bundleFile) || sha256(fs.readFileSync(bundleFile)) !== item.bundleSha256) {
      skipped.push({ questionId, reason: "current_bundle_hash_mismatch" });
      continue;
    }

    const question = review.lane === "syllabus" ? questionById.get(questionId) : null;
    if (review.lane === "syllabus" && !question) {
      skipped.push({ questionId, reason: "rubric_record_missing" });
      continue;
    }
    const verifierPass = validateReviewerAttestation(item.reviewer, {
      questionId,
      sourceFingerprint: item.sourceFingerprint
    });
    if (item.status === "machine_verified" || item.status === "machine_verified_no_binas_needed" ||
        item.status === "machine_verified_binas_reference") {
      if (review.lane === "binas" && !validatePrivateBinasEvidence(item.privateBinasEvidence)) {
        skipped.push({ questionId, reason: "private_binas_page_evidence_missing_or_invalid" });
        continue;
      }
      if (!verifierPass || !item.primary ||
          item.primary.questionId !== questionId || item.primary.sourceFingerprint !== item.sourceFingerprint ||
          !reviewerAssessmentMatchesPrimary(review.lane, item.primary, item.reviewer)) {
        skipped.push({ questionId, reason: "primary_or_independent_reviewer_attestation_invalid" });
        continue;
      }
      const validation = review.lane === "syllabus"
        ? validateSyllabusForApply(item.primary, {
            question, questionId, sourceFingerprint: item.sourceFingerprint, taxonomy
          })
        : validateBinasResult(item.primary, {
            question: { questionId, sourceFingerprint: item.sourceFingerprint },
            binasIndex,
            binasPages: item.privateBinasEvidence?.pages || []
          });
      if (!validation.valid) {
        skipped.push({ questionId, reason: "apply_time_primary_revalidation_failed", errors: validation.errors });
        continue;
      }
      if (!validatePrimaryStatus(review.lane, item.status, item.primary.status)) {
        skipped.push({ questionId, reason: "primary_review_status_mismatch" });
        continue;
      }
    }

    const prior = ledger.questions?.[questionId]?.[review.lane];
    if (prior?.sourceFingerprint === item.sourceFingerprint && isPriorReviewTerminal(prior)) {
      skipped.push({ questionId, reason: "same_fingerprint_already_recorded" });
      continue;
    }

    const record = {
      lane: review.lane,
      sourceFingerprint: item.sourceFingerprint,
      bundlePath: item.bundlePath,
      bundleSha256: item.bundleSha256,
      status: item.status || "control_required",
      models: review.models,
      reviewedRepositoryCommit: review.repositoryCommit,
      imageIntegrity: item.imageIntegrity,
      reviewedAt: review.createdAt,
      reservedNeurons: item.reservedNeurons || 0,
      imageCount: item.imageCount || 0,
      errors: Array.isArray(item.errors) ? item.errors : [],
      primaryUsage: item.primaryUsage || null,
      reviewerUsage: item.reviewerUsage || null,
      searchUsage: item.searchUsage || null,
      privateBinasEvidence: review.lane === "binas" && validatePrivateBinasEvidence(item.privateBinasEvidence)
        ? item.privateBinasEvidence
        : null
    };

    if (review.lane === "syllabus") {
      const question = questionById.get(questionId);
      if (!question) {
        skipped.push({ questionId, reason: "rubric_record_missing" });
        continue;
      }
      const detail = {
        status: item.status === "machine_verified" ? "complete" : "control_required",
        method: "two_model_cloudflare_review",
        sourceFingerprint: item.sourceFingerprint,
        bundleSha256: item.bundleSha256,
        models: review.models,
        reviewedAt: review.createdAt,
        verifierVerdict: item.reviewer?.verdict || null,
        reviewerRationale: item.reviewer?.rationale || "",
        issues: record.errors
      };
      if (item.status === "machine_verified" && item.primary?.current) {
        const previousFrameworkId = question.current?.previous_framework_id || question.current?.framework_id || null;
        question.current = {
          ...(question.current || {}),
          ...item.primary.current,
          framework_id: question.level + "-current-ce-2028",
          framework_label: taxonomy.programmeFrameworks[question.level].current.label,
          status: "mapped",
          previous_framework_id: previousFrameworkId,
          revalidation_status: "reviewed_against_ce_2028_specifications",
          source: taxonomy.programmeFrameworks[question.level].current.source,
          official_codes: taxonomy.levels[question.level]["2028"].endterms
            .find(term => term.code === item.primary.current.endterm_code)?.official_codes || [],
          additional_matches: (item.primary.current.additional_matches || []).map(match => ({
            ...match,
            official_codes: taxonomy.levels[question.level]["2028"].endterms
              .find(term => term.code === match.endterm_code)?.official_codes || [],
            role: match.role || "aanvullende rechtstreeks getoetste eindterm"
          }))
        };
        detail.status = "complete";
        // Keep the repository's existing review-status vocabulary; the independent machine method is explicit in detailed_2028_review.
        question.review_status = "ai_reviewed";
      }
      question.detailed_2028_review = detail;
      if (item.status !== "machine_verified") {
        question.current = {
          ...(question.current || {}),
          revalidation_status: "detail_review_pending_control_required"
        };
      }
      applied.push({ questionId, lane: review.lane, status: detail.status });
    } else {
      const binasRecord = progress.questions?.[questionId];
      if (!binasRecord) {
        skipped.push({ questionId, reason: "binas_record_missing" });
        continue;
      }
      const existingRefs = Array.isArray(binasRecord.referenceTables) ? binasRecord.referenceTables : [];
      const proposedRefs = Array.isArray(item.primary?.referenceTables) ? item.primary.referenceTables : [];
      const proposedIds = proposedRefs.map(ref => ref.table).sort();
      const existingIds = existingRefs.map(ref => ref.table).sort();
      const sameExistingReference = JSON.stringify(proposedIds) === JSON.stringify(existingIds);
      const previouslyVerified = ["reference_verified", "validated"].includes(binasRecord.status);

      if (item.status === "machine_verified_no_binas_needed" &&
          existingRefs.length === 0 && item.privateBinasEvidence.pages.length > 0) {
        binasRecord.status = "no_binas_needed";
        binasRecord.referenceTables = [];
        binasRecord.privateSourceEvidence = {
          region: item.privateBinasEvidence.region,
          sourcePdfSha256: item.privateBinasEvidence.sourcePdfSha256,
          pages: item.privateBinasEvidence.pages
        };
        binasRecord.notes = "Twee onafhankelijke modellen hebben de meegeleverde, hash-gecontroleerde privé-BiNaS-pagina's visueel beoordeeld en vastgesteld dat geen tabel rechtstreeks nodig is. Er is geen BiNaS-inhoud opgeslagen.";
        binasRecord.reviewer = review.models.primary + " + " + review.models.verifier;
        binasRecord.lastReviewedAt = review.createdAt.slice(0, 10);
        record.status = "machine_verified_no_binas_needed";
      } else if (item.status === "machine_verified_binas_reference" && proposedRefs.length > 0) {
        if (previouslyVerified && !sameExistingReference) {
          record.status = "control_required";
          record.errors.push("verified_reference_would_change");
          binasRecord.status = "control_required";
          binasRecord.notes = "De nieuwe modellen wijken af van eerder geverifieerde BiNaS-tabel-ID's; automatische wijziging geblokkeerd.";
        } else {
          const verifiedRefs = proposedRefs.map(ref => ({
            edition: "7e editie",
            table: ref.table,
            pageNumbers: ref.pageNumbers,
            components: ref.components
          }));
          binasRecord.status = "reference_verified";
          binasRecord.referenceTables = verifiedRefs;
          binasRecord.privateSourceEvidence = {
            region: item.privateBinasEvidence.region,
            sourcePdfSha256: item.privateBinasEvidence.sourcePdfSha256,
            pages: item.privateBinasEvidence.pages
          };
          binasRecord.notes = "Tabel-ID's en relevante onderdelen zijn door twee onafhankelijke modellen visueel gecontroleerd op de privé-BiNaS-pagina's en gekoppeld aan de officiële examenvraag en beoordeling. Alleen verwijzingsmetadata en hashes zijn bewaard; geen tabelinhoud of afbeelding.";
          binasRecord.reviewer = review.models.primary + " + " + review.models.verifier;
          binasRecord.lastReviewedAt = review.createdAt.slice(0, 10);
          const existingOverride = overrides.questions[questionId] || {};
          overrides.questions[questionId] = {
            ...existingOverride,
            referenceResources: [
              ...(existingOverride.referenceResources || []).filter(resource => resource?.title !== "BiNaS"),
              ...proposedRefs.map(ref => ({
                type: "licensed_reference",
                title: "BiNaS",
                edition: "7e editie",
                table: ref.table,
                pageNumbers: ref.pageNumbers,
                components: ref.components,
                availabilityPolicy: "Niet opgenomen in BioScope. Raadpleeg uitsluitend tabel " + ref.table + " in een eigen exemplaar van BiNaS 7; geen tabeltekst of afbeelding wordt gereproduceerd."
              }))
            ]
          };
          record.status = "machine_verified_binas_reference";
        }
      } else {
        record.status = "control_required";
        binasRecord.status = "control_required";
        binasRecord.notes = "De automatische beoordeling leverde geen voldoende zekere BiNaS-koppeling op; er is geen tabelinhoud opgeslagen.";
        binasRecord.reviewer = review.models.primary + " + " + review.models.verifier;
        binasRecord.lastReviewedAt = review.createdAt.slice(0, 10);
      }
      applied.push({ questionId, lane: review.lane, status: record.status });
    }

    ledger.questions[questionId] = ledger.questions[questionId] || {};
    ledger.questions[questionId][review.lane] = record;
  }

  ledger.generatedAt = new Date().toISOString();
  ledger.models = review.models;
  ledger.lastSourceSnapshot = review.sourceSnapshot;
  ledger.lastRun = {
    lane: review.lane,
    createdAt: review.createdAt,
    selectedQuestionCount: review.selectedQuestionCount,
    processedCount: review.results.length,
    appliedCount: applied.length,
    skippedCount: skipped.length,
    stoppedReason: review.stoppedReason || null
  };

  if (applied.length > 0) {
    if (review.lane === "syllabus") writeJson(rubricPath, rubric);
    else {
      progress.generatedAt = new Date().toISOString();
      writeJson(progressPath, progress);
      writeJson(overridesPath, overrides);
      execFileSync(process.execPath, ["scripts/build-binas-reference-index.mjs"], {
        cwd: ROOT,
        encoding: "utf8"
      });
    }
  }
  // Persist the selected lane even when every processed result was deferred.
  // This changes audit scheduling metadata only; no review status is applied.
  const onlyDeferredResults = review.results.length > 0 &&
    review.results.every(item => item.status === "deferred");
  if (applied.length > 0 || onlyDeferredResults) {
    writeJson(ledgerPath, ledger);
  }

  const summary = { lane: review.lane, applied, skipped, stoppedReason: review.stoppedReason || null };
  if (process.env.GITHUB_OUTPUT) {
    fs.appendFileSync(process.env.GITHUB_OUTPUT, "applied_count=" + applied.length + "\n");
    fs.appendFileSync(process.env.GITHUB_OUTPUT, "lane=" + review.lane + "\n");
  }
  console.log(JSON.stringify(summary, null, 2));
}

const invoked = process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href;
if (invoked) {
  try {
    main();
  } catch (error) {
    console.error(error.message || error);
    process.exitCode = 1;
  }
}
