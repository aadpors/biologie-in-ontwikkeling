#!/usr/bin/env node
import fs from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { pathToFileURL } from "node:url";
import { buildReviewBatch, chooseAutomaticReviewLane, updateExamPriorityQueue } from "./create-review-batch.mjs";
import {
  CLOUDFLARE_MODELS,
  CLOUDFLARE_QUOTA_RETRY_DELAY_MS,
  CLOUDFLARE_REVIEW_PROMPT_VERSION,
  CLOUDFLARE_MODEL_TIMEOUT_MS,
  cloudflareModelRequestOptions,
  CLOUDFLARE_NEURON_RATES,
  REVIEW_LIMITS,
  classifyCloudflareError,
  isDailyFreeNeuronAllocationExhausted,
  collectQuestionImages,
  buildVerifierImageBatches,
  scopeQuestionContext,
  estimateNeuronReserve,
  bindPrimarySyllabusSpecification,
  bindPrimaryReviewIdentity,
  CLOUDFLARE_SYLLABUS_RESPONSE_JSON_SCHEMA,
  CLOUDFLARE_SYLLABUS_REVIEW_TOOL_NAME,
  settleNeuronReservation,
  parseJsonResponse,
  parseClefSyllabusDecision,
  reviewPrompts,
  sha256,
  validateBinasResult,
  validateSyllabusResult,
  validateReviewerAttestation,
  reviewerAssessmentMatchesPrimary,
  verifyQuestionImages,
  verifiedImageDataUrl,
  validateCloudflareModelCatalog,
  validateCloudflareModelSchema
} from "./cloudflare-content-review-utils.mjs";
import { collectExamPdfSearchText, searchExamPdfPages } from "./exam-pdf-d1.mjs";
import { applyExamProgrammeRubricOverrides } from "./exam-programme-rubricering-overrides.mjs";

const ROOT = process.cwd();
const DEFAULTS = {
  lane: null,
  limit: 4,
  out: ".bioscope-review/cloudflare-review-result.json",
  usage: "ai-exam-bundles/cloudflare-ai-usage.json"
};

function readJson(filename, label) {
  try {
    return JSON.parse(fs.readFileSync(filename, "utf8"));
  } catch (error) {
    throw new Error(label + " kon niet worden gelezen: " + error.message);
  }
}

function parseArgs(argv) {
  const options = { ...DEFAULTS };
  for (let i = 2; i < argv.length; i += 1) {
    const key = argv[i];
    const value = argv[i + 1];
    if (!value) throw new Error("Ontbrekende waarde bij " + key);
    if (key === "--lane") options.lane = value;
    else if (key === "--limit") options.limit = Number(value);
    else if (key === "--out") options.out = value;
    else if (key === "--usage") options.usage = value;
    else throw new Error("Onbekende optie: " + key);
    i += 1;
  }
  if (!["auto", "syllabus", "binas"].includes(options.lane)) throw new Error("Gebruik --lane auto of syllabus.");
  if (options.lane === "binas") {
    throw new Error("De BiNaS-review is gepauzeerd totdat de private BiNaS-paginaopslag en inhoudszoekfunctie zijn aangesloten.");
  }
  if (!Number.isInteger(options.limit) || options.limit < 1 || options.limit > REVIEW_LIMITS.maxQuestionsPerRun) {
    throw new Error("Limit moet tussen 1 en " + REVIEW_LIMITS.maxQuestionsPerRun + " liggen.");
  }
  return options;
}

function utcDay() {
  return new Date().toISOString().slice(0, 10);
}

function persistUsage(filename, usage) {
  fs.mkdirSync(path.dirname(filename), { recursive: true });
  fs.writeFileSync(filename, JSON.stringify(usage, null, 2) + "\n");
}

function emptyMeasuredUsage() {
  const bucket = () => ({ calls: 0, inputTokens: 0, outputTokens: 0, estimatedNeurons: 0 });
  return { calls: 0, inputTokens: 0, outputTokens: 0, estimatedNeurons: 0,
    byModel: { primary: bucket(), verifier: bucket() } };
}

export function clearQuotaBlockAfterSuccessfulInference(usage) {
  if (!usage || !isDailyFreeNeuronAllocationExhausted(usage.modelAccessBlockReason)) return;
  usage.quotaBlockedUntil = null;
  usage.modelAccessBlocked = false;
  usage.modelAccessBlockReason = null;
}

export function recordMeasuredUsage(usage, role, measurement) {
  if (!usage || !["primary", "verifier", "binasVerifier"].includes(role) ||
      !measurement || !Number.isFinite(measurement.inputTokens) ||
      !Number.isFinite(measurement.outputTokens) ||
      !Number.isFinite(measurement.estimatedNeurons)) {
    throw new Error("Ongeldige gemeten Workers AI-usage; geen auditwaarde opgeslagen.");
  }
  usage.measuredUsage ||= emptyMeasuredUsage();
  const bucket = usage.measuredUsage.byModel[role] ||= {
    calls: 0, inputTokens: 0, outputTokens: 0, estimatedNeurons: 0
  };
  for (const key of ["calls", "inputTokens", "outputTokens", "estimatedNeurons"]) {
    if (!Number.isFinite(usage.measuredUsage[key])) usage.measuredUsage[key] = 0;
    if (!Number.isFinite(bucket[key])) bucket[key] = 0;
  }
  usage.measuredUsage.calls += 1;
  usage.measuredUsage.inputTokens += measurement.inputTokens;
  usage.measuredUsage.outputTokens += measurement.outputTokens;
  usage.measuredUsage.estimatedNeurons += measurement.estimatedNeurons;
  bucket.calls += 1;
  bucket.inputTokens += measurement.inputTokens;
  bucket.outputTokens += measurement.outputTokens;
  bucket.estimatedNeurons += measurement.estimatedNeurons;
}

export function readUsage(filename) {
  if (!fs.existsSync(filename)) {
    return { schemaVersion: 1, dayUtc: utcDay(), estimatedNeuronsReserved: 0, calls: 0, requestAttempts: 0, lastUpdatedAt: null, modelAccessBlocked: false, measuredUsage: emptyMeasuredUsage() };
  }
  const value = readJson(filename, "Cloudflare-verbruiksregister");
  if (value.schemaVersion !== 1) throw new Error("Onbekende versie van het Cloudflare-verbruiksregister.");
  const dailyQuotaExhaustion = /used up your daily free allocation of [\d,]+ neurons|daily free allocation exhausted/i
    .test(String(value.modelAccessBlockReason || ""));
  if (value.dayUtc !== utcDay()) {
    return {
      schemaVersion: 1,
      dayUtc: utcDay(),
      estimatedNeuronsReserved: 0,
      calls: 0,
      requestAttempts: 0,
      lastUpdatedAt: null,
      quotaBlockedUntil: null,
      modelAccessBlocked: dailyQuotaExhaustion ? false : value.modelAccessBlocked === true,
      modelAccessBlockReason: dailyQuotaExhaustion ? null : value.modelAccessBlockReason || null,
      measuredUsage: emptyMeasuredUsage()
    };
  }
  value.measuredUsage ||= emptyMeasuredUsage();
  // Recover persisted quota blocks without assuming the dashboard's UTC-day
  // counter is the same window used by inference enforcement. A single failed
  // attempt is followed by a quiet period; the existing two-hour schedule then
  // checks again without repeatedly probing the provider.
  if (dailyQuotaExhaustion) {
    const lastAttempt = Date.parse(value.lastUpdatedAt || "");
    const retryAt = Number.isFinite(lastAttempt)
      ? lastAttempt + CLOUDFLARE_QUOTA_RETRY_DELAY_MS
      : Date.now() + CLOUDFLARE_QUOTA_RETRY_DELAY_MS;
    value.modelAccessBlocked = false;
    value.quotaBlockedUntil = new Date(retryAt).toISOString();
    value.modelAccessBlockReason =
      "Cloudflare Workers AI daily free allocation exhausted; retry after a 90-minute quiet period.";
  }
  return value;
}

export function responseNeurons(model, payload) {
  const usage = payload?.result?.usage || payload?.usage;
  const inputRaw = usage?.prompt_tokens ?? usage?.input_tokens;
  const outputRaw = usage?.completion_tokens ?? usage?.output_tokens;
  const input = Number(inputRaw);
  const output = Number(outputRaw);
  if (inputRaw === undefined || outputRaw === undefined ||
      !Number.isFinite(input) || !Number.isFinite(output) ||
      input < 0 || output < 0 || input + output === 0) {
    const error = new Error("Cloudflare usage-metadata ontbreekt of is ongeldig; neurons kunnen niet veilig worden begrensd.");
    error.transient = true;
    throw error;
  }
  const rates = model === CLOUDFLARE_MODELS.primary
    ? CLOUDFLARE_NEURON_RATES.primary
    : model === CLOUDFLARE_MODELS.verifier
      ? CLOUDFLARE_NEURON_RATES.verifier
      : model === CLOUDFLARE_MODELS.binasVerifier
        ? CLOUDFLARE_NEURON_RATES.binasVerifier
        : null;
  if (!rates) throw new Error("Onbekend Cloudflare-model voor usage-berekening: " + model);
  const inputRate = rates.input;
  const outputRate = rates.output;
  const calculated = Math.ceil(input * inputRate / 1_000_000 + output * outputRate / 1_000_000);
  return { inputTokens: input, outputTokens: output, estimatedNeurons: calculated };
}

async function callModel(model, system, prompt, images, token, accountId) {
  const validatedImages = [];
  for (const image of images) {
    if (typeof image.dataUrl !== "string" || !image.dataUrl.startsWith("data:image/")) {
      throw new Error("Modelafbeelding is niet als gecontroleerde inline data-URL voorbereid.");
    }
    validatedImages.push(image.dataUrl);
  }

  let requestBody;
  if (model === CLOUDFLARE_MODELS.verifier) {
    if (validatedImages.length > REVIEW_LIMITS.maxVerifierImages) {
      throw new Error("Clef 2-verifier ondersteunt volgens de actuele API-schemaresponse maximaal vier bronafbeeldingen; bronselectie vereist controle.");
    }
    requestBody = {
      model: "clef-2",
      state: prompt.state,
      questions: prompt.questions,
      images: validatedImages
    };
  } else {
    const content = images.map(image => ({
      type: "image_url",
      image_url: { url: image.dataUrl }
    }));
    content.push({ type: "text", text: JSON.stringify(prompt) });
    requestBody = {
      messages: [
        { role: "system", content: system },
        { role: "user", content }
      ],
      max_completion_tokens: model === CLOUDFLARE_MODELS.primary
        ? REVIEW_LIMITS.maxOutputTokens
        : REVIEW_LIMITS.maxBinasVerifierOutputTokens,
      temperature: 0.1,
      ...cloudflareModelRequestOptions(model),
      ...(model === CLOUDFLARE_MODELS.primary &&
          Array.isArray(prompt?.validSpecificationChoices)
        ? {
            tools: [{
              type: "function",
              function: {
                name: CLOUDFLARE_SYLLABUS_REVIEW_TOOL_NAME,
                description: "Lever de volledige, onderbouwde CE-2028-syllabusbeoordeling aan volgens het BioScope-schema.",
                parameters: CLOUDFLARE_SYLLABUS_RESPONSE_JSON_SCHEMA,
                strict: true
              }
            }],
            tool_choice: {
              type: "function",
              function: { name: CLOUDFLARE_SYLLABUS_REVIEW_TOOL_NAME }
            }
          }
        : { response_format: { type: "json_object" } })
    };
  }

  const url = "https://api.cloudflare.com/client/v4/accounts/" + accountId + "/ai/run/" + model;
  let response;
  try {
    response = await fetch(url, {
      method: "POST",
      signal: AbortSignal.timeout(
        model === CLOUDFLARE_MODELS.primary
          ? CLOUDFLARE_MODEL_TIMEOUT_MS.primary
          : model === CLOUDFLARE_MODELS.verifier
            ? CLOUDFLARE_MODEL_TIMEOUT_MS.verifier
            : CLOUDFLARE_MODEL_TIMEOUT_MS.binasVerifier
      ),
      headers: {
        "Authorization": "Bearer " + token,
        "Content-Type": "application/json"
      },
      body: JSON.stringify(requestBody)
    });
  } catch (error) {
    error.transient = true;
    throw error;
  }
  let payload;
  try {
    payload = await response.json();
  } catch {
    throw new Error("Cloudflare gaf geen JSON-response terug (HTTP " + response.status + ").");
  }
  if (!response.ok || payload?.success === false) {
    const codes = (payload?.errors || []).map(item => item.code).filter(Number.isFinite);
    const messages = (payload?.errors || []).map(item => item.message).filter(Boolean);
    const classification = classifyCloudflareError({ status: response.status, codes, messages });
    const error = new Error(
      (classification.quota ? "CLOUDFLARE_QUOTA_OR_CAPACITY: " :
        classification.paidOnly ? "CLOUDFLARE_PAID_MODEL_BLOCKED: " :
        classification.unauthorized ? "CLOUDFLARE_AUTH_INVALID: " :
        classification.permissionDenied ? "CLOUDFLARE_TOKEN_PERMISSION_DENIED: " :
        "CLOUDFLARE_API_ERROR: ") +
      (messages.join("; ") || ("HTTP " + response.status))
    );
    Object.assign(error, classification, { status: response.status });
    throw error;
  }
  if (response.status >= 500) {
    const error = new Error("Cloudflare tijdelijke serverfout (HTTP " + response.status + ").");
    error.status = response.status;
    error.transient = true;
    throw error;
  }
  return { payload, usage: responseNeurons(model, payload) };
}

async function callModelWithStage(model, stage, system, prompt, images, token, accountId) {
  try {
    return await callModel(model, system, prompt, images, token, accountId);
  } catch (error) {
    error.modelName ||= model;
    error.modelStage ||= stage;
    throw error;
  }
}

async function verifyCloudflareModelCatalog(accountId, apiToken) {
  const models = [];
  const maximumPages = 5;

  for (let page = 1; page <= maximumPages; page += 1) {
    const url = new URL(
      "https://api.cloudflare.com/client/v4/accounts/" + accountId + "/ai/models/search"
    );
    url.searchParams.set("per_page", "100");
    url.searchParams.set("page", String(page));
    url.searchParams.set("hide_experimental", "true");

    let response;
    try {
      response = await fetch(url, {
        method: "GET",
        signal: AbortSignal.timeout(20_000),
        headers: { "Authorization": "Bearer " + apiToken }
      });
    } catch (error) {
      error.transient = true;
      throw error;
    }

    let payload;
    try {
      payload = await response.json();
    } catch {
      throw new Error("Cloudflare modelcatalogus gaf geen JSON-response terug (HTTP " + response.status + ").");
    }

    if (!response.ok || payload?.success !== true || !Array.isArray(payload.result)) {
      const codes = (payload?.errors || []).map(item => item.code).filter(Number.isFinite);
      const messages = (payload?.errors || []).map(item => item.message).filter(Boolean);
      const classification = classifyCloudflareError({ status: response.status, codes, messages });
      const error = new Error(
        "Cloudflare modelcatalogus kon niet veilig worden gecontroleerd: " +
        (messages.join("; ") || ("HTTP " + response.status))
      );
      Object.assign(error, classification, { status: response.status });
      throw error;
    }

    models.push(...payload.result);
    const totalPages = Math.max(1, Number(payload.result_info?.total_pages || 1));
    if (page >= totalPages) break;
    if (page === maximumPages) {
      throw new Error("Cloudflare modelcatalogus heeft meer pagina's dan de veilige preflight-limiet.");
    }
  }

  return validateCloudflareModelCatalog(models);
}

async function verifyCloudflareModelSchemas(accountId, apiToken, checkedModels) {
  const checkedSchemas = [];

  for (const model of checkedModels) {
    const url = new URL(
      "https://api.cloudflare.com/client/v4/accounts/" + accountId + "/ai/models/schema"
    );
    url.searchParams.set("model", model.name);

    let response;
    try {
      response = await fetch(url, {
        method: "GET",
        signal: AbortSignal.timeout(20_000),
        headers: { "Authorization": "Bearer " + apiToken }
      });
    } catch (error) {
      error.transient = true;
      throw error;
    }

    let payload;
    try {
      payload = await response.json();
    } catch {
      throw new Error("Cloudflare-modelschema gaf geen JSON-response terug voor " + model.name +
        " (HTTP " + response.status + ").");
    }

    if (!response.ok || payload?.success !== true || !payload.result) {
      const codes = (payload?.errors || []).map(item => item.code).filter(Number.isFinite);
      const messages = (payload?.errors || []).map(item => item.message).filter(Boolean);
      const classification = classifyCloudflareError({ status: response.status, codes, messages });
      const error = new Error(
        "Cloudflare-modelschema kon niet veilig worden gecontroleerd voor " + model.name + ": " +
        (messages.join("; ") || ("HTTP " + response.status))
      );
      Object.assign(error, classification, { status: response.status });
      throw error;
    }

    checkedSchemas.push(validateCloudflareModelSchema(model.name, payload));
  }

  return checkedSchemas;
}

function getTaxonomyCodes(taxonomy, level) {
  return taxonomy?.levels?.[level]?.["2028"]?.endterms || [];
}

function reviewerResultMatches(verifier, question, lane, primary) {
  return validateReviewerAttestation(verifier, question) &&
    reviewerAssessmentMatchesPrimary(lane, primary, verifier);
}

function parseModelOutput(payload, model, stage) {
  try {
    return parseJsonResponse(payload);
  } catch (error) {
    error.modelName = model;
    error.modelStage = stage;
    throw error;
  }
}
async function main() {
  const options = parseArgs(process.argv);
  const apiToken = process.env.CLOUDFLARE_API_TOKEN;
  const accountId = process.env.CLOUDFLARE_ACCOUNT_ID;
  if (!apiToken || !accountId) throw new Error("CLOUDFLARE_API_TOKEN en CLOUDFLARE_ACCOUNT_ID zijn verplicht.");
  const examD1ReadToken = process.env.CLOUDFLARE_D1_EXAM_READ_TOKEN || "";
  const examD1Required = process.env.BIOSCOPE_EXAM_D1_REQUIRED === "true";
  if (examD1Required && !examD1ReadToken) {
    throw new Error("D1-leestoegang voor de gepubliceerde examen-PDF's ontbreekt; modelaanroep geblokkeerd.");
  }
  if (process.env.BIOSCOPE_CLOUDFLARE_AI_ENABLED !== "true") {
    throw new Error("Modelaanroep geblokkeerd: AI-verwerking staat niet expliciet aan.");
  }
  if (process.env.BIOSCOPE_CLOUDFLARE_FREE_PLAN_CONFIRMED !== "true") {
    throw new Error("Modelaanroep geblokkeerd: bevestig eerst dat Workers Free actief is.");
  }
  const repositoryCommit = execFileSync("git", ["rev-parse", "HEAD"], {
    cwd: ROOT,
    encoding: "utf8"
  }).trim();
  if (!/^[a-f0-9]{40}$/i.test(repositoryCommit)) {
    throw new Error("De exacte BioScope-publicatiecommit kan niet worden vastgesteld; geen afbeeldings- of modelaanroepen uitgevoerd.");
  }

  const checkedModels = await verifyCloudflareModelCatalog(accountId, apiToken);
  const checkedSchemas = await verifyCloudflareModelSchemas(accountId, apiToken, checkedModels);
  console.log("Cloudflare Workers AI-model- en schema-preflight geslaagd (alleen metadata-GET, geen modelinferentie): " +
    checkedSchemas.map(model => model.name).join(", "));

  const manifest = readJson(path.join(ROOT, "ai-exam-bundles/manifest.json"), "AI-bronmanifest");
  const binasProgress = readJson(path.join(ROOT, "ai-exam-bundles/binas-review-progress.json"), "BiNaS-voortgang");
  const rubric = applyExamProgrammeRubricOverrides(
    readJson(path.join(ROOT, "scripts/exam-programme-rubricering.json"), "CE-rubricering"),
    readJson(path.join(ROOT, "scripts/exam-programme-rubricering-overrides.json"), "CE-rubriceringscorrecties")
  );
  const taxonomy = readJson(path.join(ROOT, "examenverwerker/0.19/rubricering-taxonomy.json"), "CvTE-taxonomie");
  const binasIndex = readJson(path.join(ROOT, "ai-exam-bundles/binas-reference-index.json"), "BiNaS-index");
  const reviewLedgerPath = path.join(ROOT, "ai-exam-bundles/cloudflare-ai-review-ledger.json");
  const reviewLedger = fs.existsSync(reviewLedgerPath)
    ? readJson(reviewLedgerPath, "Cloudflare-reviewledger")
    : null;
  const examPriority = updateExamPriorityQueue(reviewLedger?.examPriority, manifest, rubric);

  const buildBatch = (lane, priorityExamKeys = []) => buildReviewBatch({
    lane,
    limit: options.limit,
    manifest,
    binasProgress,
    rubric,
    priorityExamKeys,
    bundleDirectory: path.join(ROOT, "ai-exam-bundles"),
    bundleReader(directory, relativePath) {
      const file = path.resolve(directory, relativePath);
      if (!file.startsWith(path.resolve(directory) + path.sep)) throw new Error("Ongeldig bundelpad.");
      return fs.readFileSync(file, "utf8");
    }
  });

  let selectedLane = options.lane;
  let batch;
  let preflightStopReason = null;
  if (selectedLane === "auto") {
    const syllabusQueue = buildBatch("syllabus", examPriority.pendingExamKeys);
    if (examPriority.pendingExamKeys.length > 0) {
      selectedLane = "syllabus";
      batch = syllabusQueue;
      if (batch.selectedQuestionCount === 0) {
        preflightStopReason = "priority_exam_waiting_for_control_required";
      }
    } else {
      selectedLane = chooseAutomaticReviewLane(
        syllabusQueue.queueCounts,
        reviewLedger?.lastRun?.lane
      );
      if (!selectedLane) {
        // Persist the initial/updated exam baseline and scheduling state even
        // when there is currently no syllabus work. The BiNaS lane stays paused.
        selectedLane = "syllabus";
        batch = syllabusQueue;
        preflightStopReason = "no_syllabus_questions_pending";
      } else {
        batch = syllabusQueue;
      }
    }
  } else {
    batch = buildBatch(selectedLane, selectedLane === "syllabus" ? examPriority.pendingExamKeys : []);
    if (selectedLane === "syllabus" && examPriority.pendingExamKeys.length > 0 &&
        batch.selectedQuestionCount === 0) {
      preflightStopReason = "priority_exam_waiting_for_control_required";
    }
  }

  const usagePath = path.join(ROOT, options.usage);
  const usage = readUsage(usagePath);
  const output = {
    schemaVersion: 1,
    purpose: "machine_review_candidate_not_approval",
    reviewPromptVersion: CLOUDFLARE_REVIEW_PROMPT_VERSION,
    lane: selectedLane,
    createdAt: new Date().toISOString(),
    models: {
      primary: CLOUDFLARE_MODELS.primary,
      verifier: selectedLane === "syllabus" ? CLOUDFLARE_MODELS.verifier : CLOUDFLARE_MODELS.binasVerifier,
      binasVerifier: CLOUDFLARE_MODELS.binasVerifier
    },
    repositoryCommit,
    sourceSnapshot: batch.sourceSnapshot,
    examPriority,
    priorityExamKeys: batch.sourceSnapshot.priorityExamKeys || [],
    selectedQuestionCount: batch.selectedQuestionCount,
    remainingCandidateCount: batch.remainingCandidateCount,
    estimatedNeuronsReservedAtStart: usage.estimatedNeuronsReserved,
    results: [],
    stoppedReason: null
  };

  if (preflightStopReason) {
    output.stoppedReason = preflightStopReason;
  } else if (usage.modelAccessBlocked) {
    output.stoppedReason = "cloudflare_model_access_requires_manual_reset";
  } else if (usage.quotaBlockedUntil && Date.now() < Date.parse(usage.quotaBlockedUntil)) {
    output.stoppedReason = "cloudflare_quota_cooldown";
  }

  const verifiedImageCache = new Map();
  for (const group of output.stoppedReason ? [] : batch.groups) {
    for (const question of group.questions) {
      const scopedContext = scopeQuestionContext(group, question);
      if (!scopedContext.valid) {
        output.results.push({
          questionId: question.questionId,
          sourceFingerprint: question.sourceFingerprint,
          bundlePath: question.bundlePath,
          bundleSha256: question.bundleSha256,
          status: "control_required",
          imageCount: 0,
          imageIntegrity: "not_verified",
          errors: [scopedContext.reason],
          reviewer: null
        });
        continue;
      }
      const questionGroup = scopedContext.group;
      const images = collectQuestionImages(group, question, REVIEW_LIMITS.maxImagesPerQuestion, { sourceCommit: repositoryCommit });
      if (!images.valid) {
        output.results.push({
          questionId: question.questionId,
          sourceFingerprint: question.sourceFingerprint,
          bundlePath: question.bundlePath,
          bundleSha256: question.bundleSha256,
          status: "control_required",
          imageCount: images.declaredImageCount ?? 0,
          imageIntegrity: "not_verified",
          errors: [images.reason],
          reviewer: null
        });
        continue;
      }

      const imageIntegrity = await verifyQuestionImages(images.images, globalThis.fetch, verifiedImageCache);
      if (!imageIntegrity.valid) {
        output.results.push({
          questionId: question.questionId,
          sourceFingerprint: question.sourceFingerprint,
          bundlePath: question.bundlePath,
          bundleSha256: question.bundleSha256,
          status: imageIntegrity.retryable ? "deferred" : "control_required",
          imageCount: images.images.length,
          imageIntegrity: "not_verified",
          errors: [imageIntegrity.reason, ...(imageIntegrity.details ? [imageIntegrity.details] : [])],
          reviewer: null
        });
        if (imageIntegrity.retryable) {
          output.stoppedReason = "source_image_integrity_check_temporary_failure";
          break;
        }
        continue;
      }

      let modelImages;
      try {
        modelImages = images.images.map(image => ({
          ...image,
          // Workers AI REST accepts image data URLs, not a remote GitHub URL.
          // Bytes come only from the SHA-256-verified cache and stay in memory.
          dataUrl: verifiedImageDataUrl(image, verifiedImageCache)
        }));
      } catch (error) {
        output.results.push({
          questionId: question.questionId,
          sourceFingerprint: question.sourceFingerprint,
          bundlePath: question.bundlePath,
          bundleSha256: question.bundleSha256,
          status: "control_required",
          imageCount: images.images.length,
          imageIntegrity: "not_verified",
          errors: [String(error.message || error)],
          reviewer: null
        });
        continue;
      }

      const verifierImageBatchPlan = selectedLane === "syllabus"
        ? buildVerifierImageBatches(modelImages, REVIEW_LIMITS.maxVerifierImages)
        : {
            valid: true,
            batches: [{ images: modelImages, imageIndexes: modelImages.map((_, index) => index + 1) }]
          };
      if (!verifierImageBatchPlan.valid) {
        output.results.push({
          questionId: question.questionId,
          sourceFingerprint: question.sourceFingerprint,
          bundlePath: question.bundlePath,
          bundleSha256: question.bundleSha256,
          status: "control_required",
          imageCount: modelImages.length,
          imageIntegrity: "verified_sha256",
          errors: [verifierImageBatchPlan.reason || "verifier_image_batch_invalid"],
          reviewer: null
        });
        continue;
      }

      let examPdfPages = [];
      if (examD1ReadToken) {
        try {
          const searchText = collectExamPdfSearchText({
            prompt: question.question?.prompt || question.question?.text || question.question?.stem || "",
            options: question.question?.options || [],
            classification: question.question?.classification || null,
            editorialNotes: question.editorialNotes || [],
            preparedHints: selectedLane === "binas" ? question.preparedHints || [] : []
          }, {
            title: questionGroup.context.title,
            description: questionGroup.context.description,
            fragments: (questionGroup.context.fragments || []).map(fragment => ({ title: fragment.title }))
          });
          examPdfPages = await searchExamPdfPages({
            token: examD1ReadToken,
            accountId,
            level: group.exam.level,
            year: group.exam.year,
            period: group.exam.period,
            sourceCommit: batch.sourceSnapshot.sourceCommit,
            queries: [searchText],
            contextPageNumbers: (questionGroup.context.fragments || [])
              .map(fragment => Number(fragment.pageNumber))
              .filter(pageNumber => Number.isInteger(pageNumber) && pageNumber > 0)
          });
        } catch (error) {
          output.results.push({
            questionId: question.questionId,
            sourceFingerprint: question.sourceFingerprint,
            bundlePath: question.bundlePath,
            bundleSha256: question.bundleSha256,
            status: "deferred",
            imageCount: images.images.length,
            imageIntegrity: images.images.length ? "verified_sha256" : "not_required",
            errors: ["exam_pdf_d1_read_failure", String(error.message || error)],
            reviewer: null
          });
          output.stoppedReason = "exam_pdf_d1_read_failure";
          console.error("D1-lezen examen-PDF gestopt voor " + question.questionId + ": " + String(error.message || error));
          break;
        }
      }
      if (examD1Required && examPdfPages.length === 0) {
        output.results.push({
          questionId: question.questionId,
          sourceFingerprint: question.sourceFingerprint,
          bundlePath: question.bundlePath,
          bundleSha256: question.bundleSha256,
          status: "control_required",
          imageCount: images.images.length,
          imageIntegrity: images.images.length ? "verified_sha256" : "not_required",
          errors: ["exam_pdf_page_evidence_missing"],
          reviewer: null
        });
        output.stoppedReason = "exam_pdf_page_evidence_missing";
        break;
      }
      const prompts = reviewPrompts({
        lane: selectedLane, question, group: questionGroup, taxonomy, binasIndex,
        examPdfPages, images: images.images
      });
      const promptText = JSON.stringify(prompts.primary) + JSON.stringify(prompts.system);
      // Local Neuron estimates are audit metadata only. Cloudflare enforces
      // the actual Workers AI Free allocation and is the only quota authority.
      const reserve = estimateNeuronReserve({ text: promptText, imageCount: images.images.length });
      usage.estimatedNeuronsReserved += reserve;
      usage.lastUpdatedAt = new Date().toISOString();
      persistUsage(usagePath, usage);

      const resultRecord = {
        questionId: question.questionId,
        sourceFingerprint: question.sourceFingerprint,
        bundlePath: question.bundlePath,
        bundleSha256: question.bundleSha256,
        reservedNeurons: reserve,
        imageCount: images.images.length,
        imageIntegrity: images.images.length ? "verified_sha256" : "not_required",
        primary: null,
        reviewer: null,
        selectionTrace: selectedLane === "syllabus" ? {
          longlist: prompts.candidateLonglist,
          primaryShortlist: [],
          primaryFinal: null,
          independentShortlist: [],
          independentFinal: null,
          comparison: null
        } : null,
        status: "control_required",
        errors: [],
        warnings: []
      };
      let primaryMeasuredUsage = null;
      const reviewerMeasuredUsages = [];
      const reviewerImageBatchAudit = [];
      let reservationSettled = false;
      const aggregateReviewerUsage = () => reviewerMeasuredUsages.reduce((total, item) => ({
        inputTokens: total.inputTokens + item.inputTokens,
        outputTokens: total.outputTokens + item.outputTokens,
        estimatedNeurons: total.estimatedNeurons + item.estimatedNeurons
      }), { inputTokens: 0, outputTokens: 0, estimatedNeurons: 0 });
      const settleMeasuredReservation = () => {
        if (!primaryMeasuredUsage || reservationSettled) return;
        const measuredPair = primaryMeasuredUsage.estimatedNeurons +
          aggregateReviewerUsage().estimatedNeurons;
        const settlement = settleNeuronReservation(usage, reserve, measuredPair);
        resultRecord.reservedNeurons = measuredPair;
        resultRecord.unusedReservationReleasedNeurons = settlement.releasedNeurons;
        reservationSettled = true;
        usage.lastUpdatedAt = new Date().toISOString();
        persistUsage(usagePath, usage);
      };

      try {
        usage.requestAttempts = (usage.requestAttempts || 0) + 1;
        usage.lastUpdatedAt = new Date().toISOString();
        persistUsage(usagePath, usage);
        const first = await callModelWithStage(
          CLOUDFLARE_MODELS.primary, "primary",
          prompts.system, prompts.primary, modelImages, apiToken, accountId
        );
        clearQuotaBlockAfterSuccessfulInference(usage);
        usage.calls += 1;
        recordMeasuredUsage(usage, "primary", first.usage);
        primaryMeasuredUsage = first.usage;
        usage.lastUpdatedAt = new Date().toISOString();
        if (first.usage.estimatedNeurons > reserve) {
          // A conservative estimate is not a provider quota. Record the variance
          // and continue to independent verification; Cloudflare rejects requests
          // itself when the account allocation or model capacity is exhausted.
          resultRecord.warnings.push("primary_usage_exceeded_estimated_reservation");
        }
        persistUsage(usagePath, usage);
        resultRecord.primaryUsage = first.usage;
        resultRecord.primary = parseModelOutput(first.payload, CLOUDFLARE_MODELS.primary, "primary");
        if (selectedLane === "syllabus") {
          // Question identity is operational metadata from the verified bundle,
          // not a model judgement. Preserve any echoed values for audit, then
          // bind the trusted identity before validation and independent review.
          const identityBinding = bindPrimaryReviewIdentity(resultRecord.primary, question);
          const claims = resultRecord.primary?.current || {};
          resultRecord.primaryModelClaims = {
            questionId_echo: identityBinding.modelEcho.questionId,
            sourceFingerprint_echo: identityBinding.modelEcho.sourceFingerprint,
            endterm_code: claims.endterm_code ?? null,
            endterm_label: claims.endterm_label ?? null,
            concept_code: claims.concept_code ?? null,
            mastery_level: claims.mastery_level ?? null,
            mastery_verb: claims.mastery_verb ?? null
          };
          if (!identityBinding.matched) {
            resultRecord.warnings.push("primary_identity_fields_bound_from_verified_source");
          }
          resultRecord.primary = identityBinding.result;
          const binding = bindPrimarySyllabusSpecification(
            resultRecord.primary,
            prompts.primary.validSpecificationChoices
          );
          resultRecord.primarySpecificationBinding = {
            source: "official_ce_2028_specification_choice",
            specification_ref: claims.specification_ref || null,
            matched: binding.matched,
            correctedFields: binding.correctedFields
          };
          resultRecord.primary = binding.result;
          if (binding.correctedFields.length) {
            resultRecord.warnings.push("primary_official_fields_bound_from_selected_specification");
          }
        }

        const validation = selectedLane === "syllabus"
          ? validateSyllabusResult(resultRecord.primary, {
              question,
              taxonomy,
              specificationText: taxonomy.rubriceringGuidance2028.specificationTextByLevel[group.exam.level].content,
              level: group.exam.level,
              allowMissingUncertainties: true,
              candidateLonglist: prompts.candidateLonglist,
              requireSelectionTrace: true
            })
          : validateBinasResult(resultRecord.primary, { question, binasIndex });
        if (selectedLane === "syllabus") {
          resultRecord.selectionTrace.primaryShortlist =
            Array.isArray(resultRecord.primary.selection_trace?.shortlist)
              ? resultRecord.primary.selection_trace.shortlist
              : [];
          resultRecord.selectionTrace.primaryFinal = resultRecord.primary.current ? {
            endterm_code: resultRecord.primary.current.endterm_code || null,
            endterm_label: resultRecord.primary.current.endterm_label || null,
            concept_code: resultRecord.primary.current.concept_code || null,
            specification_ref: resultRecord.primary.current.specification_ref || null,
            mastery_level: resultRecord.primary.current.mastery_level || null,
            mastery_verb: resultRecord.primary.current.mastery_verb || null
          } : null;
        }
        if (validation.warnings?.length) resultRecord.warnings.push(...validation.warnings);
        if (!validation.valid) {
          resultRecord.errors.push(...validation.errors);
          settleMeasuredReservation();
          output.results.push(resultRecord);
          continue;
        }
        if (resultRecord.primary.status === "control_required") {
          resultRecord.errors.push("primary_model_requested_control");
          settleMeasuredReservation();
          output.results.push(resultRecord);
          continue;
        }

        const verifierModel = selectedLane === "syllabus"
          ? CLOUDFLARE_MODELS.verifier
          : CLOUDFLARE_MODELS.binasVerifier;
        resultRecord.reviewerModel = verifierModel;

        if (selectedLane === "syllabus") {
          const verifierEvaluations = [];
          for (let batchIndex = 0; batchIndex < verifierImageBatchPlan.batches.length; batchIndex += 1) {
            const imageBatch = verifierImageBatchPlan.batches[batchIndex];
            const batchPrompts = verifierImageBatchPlan.batches.length === 1
              ? prompts
              : reviewPrompts({
                  lane: selectedLane,
                  question,
                  group: questionGroup,
                  taxonomy,
                  binasIndex,
                  examPdfPages,
                  images: imageBatch.images
                });
            usage.requestAttempts = (usage.requestAttempts || 0) + 1;
            usage.lastUpdatedAt = new Date().toISOString();
            persistUsage(usagePath, usage);
            const second = await callModelWithStage(
              verifierModel,
              "independent_verifier",
              prompts.system,
              batchPrompts.reviewer,
              imageBatch.images,
              apiToken,
              accountId
            );
            usage.calls += 1;
            recordMeasuredUsage(usage, "verifier", second.usage);
            reviewerMeasuredUsages.push(second.usage);
            const batchAudit = {
              batch: batchIndex + 1,
              imageIndexes: imageBatch.imageIndexes,
              usage: second.usage
            };
            reviewerImageBatchAudit.push(batchAudit);
            usage.lastUpdatedAt = new Date().toISOString();
            persistUsage(usagePath, usage);

            const independent = parseClefSyllabusDecision(second.payload, {
              questionId: question.questionId,
              sourceFingerprint: question.sourceFingerprint,
              primary: resultRecord.primary,
              specificationChoices: batchPrompts.reviewer.specificationChoices
            });
            batchAudit.valid = independent.valid;
            batchAudit.errors = independent.errors;
            batchAudit.reviewer = independent.reviewer;
            verifierEvaluations.push({
              imageIndexes: imageBatch.imageIndexes,
              independent,
              usage: second.usage
            });
          }

          resultRecord.reviewerUsage = aggregateReviewerUsage();
          resultRecord.reviewerImageBatches = verifierEvaluations.map((item, index) => ({
            batch: index + 1,
            imageIndexes: item.imageIndexes,
            valid: item.independent.valid,
            errors: item.independent.errors,
            usage: item.usage,
            reviewer: item.independent.reviewer
          }));
          settleMeasuredReservation();

          const independent = verifierEvaluations[0]?.independent;
          resultRecord.reviewer = independent?.reviewer || null;
          resultRecord.selectionTrace.independentShortlist =
            independent?.reviewer?.selectionTrace?.shortlist || [];
          const independentCurrent = independent?.reviewer?.assessment?.current || {};
          resultRecord.selectionTrace.independentFinal =
            independent?.reviewer?.selectionTrace?.final_specification_ref ? {
              endterm_code: independentCurrent.endterm_code || null,
              endterm_label: independentCurrent.endterm_label || null,
              concept_code: independentCurrent.concept_code || null,
              specification_ref: independentCurrent.specification_ref || null,
              mastery_level: independentCurrent.mastery_level || null,
              mastery_verb: independentCurrent.mastery_verb || null
            } : null;
          const primaryFinal = resultRecord.selectionTrace.primaryFinal?.specification_ref || null;
          const independentFinal = resultRecord.selectionTrace.independentFinal?.specification_ref || null;
          const primaryShortlistRefs = resultRecord.selectionTrace.primaryShortlist
            .map(candidate => candidate?.specification_ref).filter(Boolean);
          const independentShortlistRefs = resultRecord.selectionTrace.independentShortlist
            .map(candidate => candidate?.specification_ref).filter(Boolean);
          const primaryLonglistEntry = resultRecord.selectionTrace.longlist
            .find(candidate => candidate.specification_ref === primaryFinal);
          const independentLonglistEntry = resultRecord.selectionTrace.longlist
            .find(candidate => candidate.specification_ref === independentFinal);
          resultRecord.selectionTrace.comparison = {
            finalAgreement: Boolean(primaryFinal && independentFinal &&
              ["endterm_code", "endterm_label", "concept_code", "specification_ref", "mastery_level", "mastery_verb"]
                .every(field => resultRecord.selectionTrace.primaryFinal[field] === resultRecord.selectionTrace.independentFinal[field])),
            primaryFinalInLonglist: Boolean(primaryLonglistEntry),
            primaryFinalLonglistRank: primaryLonglistEntry?.rank || null,
            primaryFinalLonglistScore: primaryLonglistEntry?.retrieval_score ?? null,
            independentFinalInLonglist: Boolean(independentLonglistEntry),
            independentFinalLonglistRank: independentLonglistEntry?.rank || null,
            primaryFinalInIndependentShortlist: independentShortlistRefs.includes(primaryFinal),
            independentFinalInPrimaryShortlist: primaryShortlistRefs.includes(independentFinal),
            shortlistOverlap: primaryShortlistRefs.filter(ref => independentShortlistRefs.includes(ref))
          };
          resultRecord.reviewerDiagnostics = {
            primaryCandidate: resultRecord.primary || null,
            confidence: independent?.reviewer?.confidence || null,
            decisionEvidence: independent?.reviewer?.decisionEvidence || null,
            selectionTrace: independent?.reviewer?.selectionTrace || null,
            issues: verifierEvaluations.flatMap(item => item.independent.errors),
            imageBatchCount: verifierEvaluations.length,
            allImageBatchesValid: verifierEvaluations.every(item => item.independent.valid)
          };

          const allImageBatchesValid = verifierEvaluations.length > 0 &&
            verifierEvaluations.every(item => item.independent.valid);
          if (!allImageBatchesValid) {
            resultRecord.errors.push(
              "independent_model_review_failed_or_disagreed",
              ...verifierEvaluations.flatMap(item => item.independent.errors)
            );
            resultRecord.status = "control_required";
          } else {
            // Each independent decision must match the exact same primary
            // mapping. This makes the complete set of image batches agree on
            // the specification and mastery pair without weakening thresholds.
            if (!Array.isArray(resultRecord.primary.uncertainties)) {
              resultRecord.primary.uncertainties = [];
              resultRecord.primaryUncertaintiesConfirmedByIndependentReviewer = true;
            }
            resultRecord.status = "machine_verified";
          }
        } else {
          const secondPrompt = prompts.reviewer();
          usage.requestAttempts = (usage.requestAttempts || 0) + 1;
          usage.lastUpdatedAt = new Date().toISOString();
          persistUsage(usagePath, usage);
          const second = await callModelWithStage(
            verifierModel,
            "binas_verifier",
            prompts.system,
            secondPrompt,
            modelImages,
            apiToken,
            accountId
          );
          usage.calls += 1;
          recordMeasuredUsage(usage, "binasVerifier", second.usage);
          reviewerMeasuredUsages.push(second.usage);
          resultRecord.reviewerUsage = aggregateReviewerUsage();
          resultRecord.reviewer = parseModelOutput(second.payload, verifierModel, "verifier");
          settleMeasuredReservation();
          if (!reviewerResultMatches(resultRecord.reviewer, question, selectedLane, resultRecord.primary)) {
            resultRecord.errors.push("independent_model_review_failed_or_disagreed");
            resultRecord.status = "control_required";
          } else if (resultRecord.primary.status === "no_binas_needed") {
            resultRecord.status = "machine_verified_no_binas_needed";
          } else {
            // No exact BiNaS page was supplied to this worker; never call this fully validated.
            resultRecord.status = "candidate_requires_private_binas_page";
          }
        }
      } catch (error) {
        settleMeasuredReservation();
        if (reviewerMeasuredUsages.length) {
          resultRecord.reviewerUsage = aggregateReviewerUsage();
          resultRecord.reviewerImageBatches = reviewerImageBatchAudit;
        }
        if (error.modelName || error.modelStage) {
          resultRecord.modelFailure = {
            model: error.modelName || null,
            stage: error.modelStage || null
          };
        }
        resultRecord.errors.push(
          (error.modelStage ? "[" + error.modelStage + "] " : "") +
          String(error.message || error)
        );
        if (error.modelOutputDiagnostics) {
          resultRecord.modelOutputDiagnostics = {
            ...error.modelOutputDiagnostics,
            model: error.modelName || null,
            stage: error.modelStage || null
          };
        }
        resultRecord.status = (error.quota || error.paidOnly || error.unauthorized || error.permissionDenied || error.status >= 500 || error.transient)
          ? "deferred"
          : "control_required";
        output.stoppedReason = error.quota
          ? "cloudflare_free_quota_or_capacity"
          : error.paidOnly || error.unauthorized
            ? "cloudflare_model_access_requires_manual_reset"
            : error.permissionDenied
              ? "cloudflare_token_permission_denied"
              : error.code === "MODEL_OUTPUT_INVALID_JSON"
                ? "cloudflare_model_output_invalid_deferred"
                : error.status >= 500 || error.transient
                  ? "cloudflare_temporary_failure"
                : "cloudflare_unclassified_api_error_stop";
        const errorMessage = String(error.message || "");
        const dailyFreeAllocationExhausted =
          /used up your daily free allocation of [\d,]+ neurons/i.test(errorMessage);
        if (error.quota || dailyFreeAllocationExhausted) {
          usage.quotaBlockedUntil = new Date(Date.now() + CLOUDFLARE_QUOTA_RETRY_DELAY_MS).toISOString();
          // This is a temporary provider-enforced account allocation block, not
          // a model-access restriction. Pause this batch and retry only after a
          // quiet period; the next scheduled run checks whether capacity returned.
          usage.modelAccessBlocked = false;
          usage.modelAccessBlockReason =
            "Cloudflare Workers AI daily free allocation exhausted; retry after a 90-minute quiet period.";
        } else if (error.paidOnly || error.status === 401) {
          usage.modelAccessBlocked = true;
          usage.modelAccessBlockReason = errorMessage || "Cloudflare model access denied";
        }
        persistUsage(usagePath, usage);
        // Keep the failed question in the persisted result. Previously this catch
        // broke before pushing resultRecord, hiding the actual Cloudflare error.
        output.results.push(resultRecord);
        console.error("Cloudflare-review stopped for " + question.questionId + ": " +
          resultRecord.errors.join(" | "));
        // Any thrown error in this block is an API, transport, or response-integrity
        // failure. Do not spend more quota by trying the next question.
        break;
      }

      output.results.push(resultRecord);
      if (output.stoppedReason) break;
    }
    if (output.stoppedReason) break;
  }

  output.estimatedNeuronsReservedAtEnd = usage.estimatedNeuronsReserved;
  fs.mkdirSync(path.dirname(usagePath), { recursive: true });
  fs.writeFileSync(usagePath, JSON.stringify(usage, null, 2) + "\n");
  const outPath = path.join(ROOT, options.out);
  fs.mkdirSync(path.dirname(outPath), { recursive: true });
  fs.writeFileSync(outPath, JSON.stringify(output, null, 2) + "\n");
  console.log(JSON.stringify({
    lane: output.lane,
    selected: output.selectedQuestionCount,
    results: output.results.length,
    machineVerified: output.results.filter(item => item.status === "machine_verified").length,
    noBinasNeeded: output.results.filter(item => item.status === "machine_verified_no_binas_needed").length,
    needsPrivateBinasPage: output.results.filter(item => item.status === "candidate_requires_private_binas_page").length,
    controlRequired: output.results.filter(item => item.status === "control_required").length,
    errors: output.results.flatMap(item => (item.errors || []).map(error => ({
      questionId: item.questionId,
      error,
      ...(item.modelOutputDiagnostics ? { modelOutputDiagnostics: item.modelOutputDiagnostics } : {})
    }))),
    stoppedReason: output.stoppedReason,
    estimatedNeuronsReserved: usage.estimatedNeuronsReserved,
    measuredUsage: usage.measuredUsage
  }, null, 2));
}

const invoked = process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href;
if (invoked) {
  main().catch(error => {
    console.error(error.message || error);
    process.exitCode = 1;
  });
}
