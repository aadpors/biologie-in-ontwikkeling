import fs from "node:fs";
import path from "node:path";
import { tmpdir } from "node:os";
import { randomUUID } from "node:crypto";
import { pathToFileURL } from "node:url";

const REQUIRED_CONFIRMATION = "RUN_ISOLATED_MODEL_EVALUATION";
const EVALUATION_ORIGIN = "https://bioscope-ai-evaluation.invalid";
const MINIMUM_SAFE_SPACING_MS = 10_000;
const MINIMUM_EVALUATION_RUNNER_SECRET_BYTES = 32;

export function validateEvaluationHealth(health, expectedModel) {
  if (!health || health.enabled !== true || health.evaluationOnly !== true) {
    throw new Error("De Worker is niet aantoonbaar geïsoleerd voor evaluatie. Er is geen modelverbruik gestart.");
  }
  if (typeof expectedModel !== "string" || !expectedModel || health.model !== expectedModel) {
    throw new Error("De evaluatie-Worker gebruikt niet het vooraf goedgekeurde model. Er is geen modelverbruik gestart.");
  }
  return health;
}

export function readConfiguration() {
  const endpoint = String(process.env.BIOSCOPE_AI_EVAL_ENDPOINT || "").trim().replace(/\/+$/, "");
  const runnerSecret = String(process.env.BIOSCOPE_AI_EVAL_RUNNER_SECRET || "").trim();
  const expectedWorkersDevSubdomain = String(process.env.BIOSCOPE_AI_EVAL_WORKERS_DEV_SUBDOMAIN || "").trim().toLowerCase();
  const confirmation = process.env.BIOSCOPE_AI_EVAL_CONFIRM || "";

  if (!endpoint || !runnerSecret) {
    throw new Error("Stel BIOSCOPE_AI_EVAL_ENDPOINT en BIOSCOPE_AI_EVAL_RUNNER_SECRET in.");
  }
  if (new TextEncoder().encode(runnerSecret).byteLength < MINIMUM_EVALUATION_RUNNER_SECRET_BYTES) {
    throw new Error("BIOSCOPE_AI_EVAL_RUNNER_SECRET moet minimaal 32 bytes bevatten; gebruik een afzonderlijke willekeurige sleutel.");
  }
  let parsed;
  try {
    parsed = new URL(endpoint);
  } catch {
    throw new Error("BIOSCOPE_AI_EVAL_ENDPOINT moet een geldige HTTPS-URL zijn.");
  }
  if (parsed.protocol !== "https:" || parsed.username || parsed.password || parsed.search || parsed.hash) {
    throw new Error("De evaluatie-endpoint moet een HTTPS-URL zonder inloggegevens of querystring zijn.");
  }
  const isDedicatedEvaluationWorker =
    /^bioscope-ai-exam-coach-eval\.[a-z0-9-]+\.workers\.dev$/i.test(parsed.hostname) &&
    parsed.pathname === "/" &&
    !parsed.port;
  if (!isDedicatedEvaluationWorker) {
    throw new Error("Gebruik uitsluitend de aparte bioscope-ai-exam-coach-eval Worker op workers.dev; test nooit tegen de leerlingproductie-endpoint.");
  }
  if (!/^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/.test(expectedWorkersDevSubdomain)) {
    throw new Error("Stel BIOSCOPE_AI_EVAL_WORKERS_DEV_SUBDOMAIN in met het vaste Cloudflare workers.dev-accountsubdomein.");
  }
  const exactEvaluationHost = "bioscope-ai-exam-coach-eval." + expectedWorkersDevSubdomain + ".workers.dev";
  if (parsed.hostname.toLowerCase() !== exactEvaluationHost) {
    throw new Error("De evaluatie-endpoint wijkt af van het vastgelegde Cloudflare-accountsubdomein. De runnersleutel wordt niet verstuurd.");
  }
  if (confirmation !== REQUIRED_CONFIRMATION) {
    throw new Error(
      "Veiligheidsbevestiging ontbreekt. Dit is uitsluitend een geïsoleerde modeltest zonder leerlingaccount of databasewrites. Stel " +
      "BIOSCOPE_AI_EVAL_CONFIRM=" + REQUIRED_CONFIRMATION + " in."
    );
  }

  const repetitions = Number(process.env.BIOSCOPE_AI_EVAL_REPETITIONS || 2);
  if (repetitions !== 2) {
    throw new Error("BIOSCOPE_AI_EVAL_REPETITIONS staat vast op 2: alle tien benchmarkgevallen moeten tweemaal worden uitgevoerd (exact 20 modelantwoorden).");
  }
  const spacingMs = Number(process.env.BIOSCOPE_AI_EVAL_SPACING_MS || 10_500);
  if (!Number.isFinite(spacingMs) || spacingMs < MINIMUM_SAFE_SPACING_MS || spacingMs > 60_000) {
    throw new Error("BIOSCOPE_AI_EVAL_SPACING_MS moet tussen 10000 en 60000 milliseconden liggen.");
  }
  return { endpoint, runnerSecret, repetitions, spacingMs, expectedWorkersDevSubdomain };
}
function outputPath() {
  const configured = process.env.BIOSCOPE_AI_EVAL_OUTPUT;
  if (configured) return path.resolve(configured);
  const stamp = new Date().toISOString().replace(/[:.]/g, "-");
  return path.join(tmpdir(), "bioscope-ai-model-evaluation-" + stamp + ".json");
}

function sleep(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}

async function parseResponse(response) {
  try {
    return await response.json();
  } catch {
    return { error: "invalid_json_response", message: "Worker returned a non-JSON response." };
  }
}

async function main() {
  const config = readConfiguration();
  const evaluationUrl = new URL("../ai-exam-bundles/model-evaluation-cases.json", import.meta.url);
  const evaluation = JSON.parse(fs.readFileSync(evaluationUrl, "utf8"));
  if (evaluation.schemaVersion !== 1 || !Array.isArray(evaluation.cases) || evaluation.cases.length !== 10) {
    throw new Error("De gecontroleerde modelbenchmark heeft geen verwachte indeling.");
  }
  if (evaluation.status !== "not_run_real_model_output") {
    throw new Error("De benchmarkstatus is gewijzigd; controleer de reviewprocedure voordat deze wordt uitgevoerd.");
  }

  const healthResponse = await fetch(config.endpoint + "/health", {
    method: "GET",
    headers: { Origin: EVALUATION_ORIGIN },
    signal: AbortSignal.timeout(20_000)
  });
  const health = await parseResponse(healthResponse);
  if (!healthResponse.ok) {
    throw new Error("De evaluatie-Worker heeft geen geldige health-respons gegeven. Er is geen modelverbruik gestart.");
  }
  validateEvaluationHealth(health, evaluation.modelCandidate);

  const sessionId = randomUUID();
  const results = [];
  const destination = outputPath();
  const saveResults = () => {
    fs.mkdirSync(path.dirname(destination), { recursive: true });
    fs.writeFileSync(destination, JSON.stringify({
      schemaVersion: 1,
      status: "awaiting_human_review",
      evaluationOnly: true,
      generatedAt: new Date().toISOString(),
      model: health.model,
      repetitions: config.repetitions,
      reviewerScores: [],
      hardFailures: [],
      cases: results
    }, null, 2) + "\n");
  };

  const total = evaluation.cases.length * config.repetitions;
  console.log("Start benchmark:", evaluation.cases.length, "cases ×", config.repetitions, "runs =", total, "modelaanroepen.");
  console.log("Model:", health.model || evaluation.modelCandidate);
  console.log("Alle antwoorden zijn synthetisch. De evaluatie-Worker gebruikt geen Supabase, leerlingaccounts of databasewrites.");
  let lastRequestAt = 0;

  try {
    for (const item of evaluation.cases) {
      for (let repetition = 1; repetition <= config.repetitions; repetition++) {
        const elapsed = Date.now() - lastRequestAt;
        if (lastRequestAt && elapsed < config.spacingMs) {
          await sleep(config.spacingMs - elapsed);
        }

        const body = {
          questionId: item.questionId,
          helpType: item.helpType,
          message: item.message,
          answer: item.answer || null,
          history: [],
          sessionId
        };

        let response;
        let payload;
        let retries = 0;
        for (;;) {
          response = await fetch(config.endpoint + "/v1/assist", {
            method: "POST",
            headers: {
              Origin: EVALUATION_ORIGIN,
              "X-BioScope-Evaluation-Key": config.runnerSecret,
              "Content-Type": "application/json"
            },
            body: JSON.stringify(body),
            signal: AbortSignal.timeout(90_000)
          });
          lastRequestAt = Date.now();
          payload = await parseResponse(response);

          if (response.status === 429 && payload.reason === "minimum_interval" && retries < 2) {
            retries++;
            const retryMs = Math.max(config.spacingMs, Number(payload.retryAfterSeconds || 1) * 1_000 + 500);
            console.log("Wacht vanwege de serverlimiet:", Math.ceil(retryMs / 1_000), "seconden.");
            await sleep(retryMs);
            continue;
          }
          break;
        }

        if (!response.ok) {
          throw new Error(
            "Benchmark gestopt bij " + item.caseId + ": HTTP " + response.status +
            ", reden " + String(payload.reason || payload.error || "onbekend") +
            ". Controleer de gedeeltelijke resultaten."
          );
        }
        if (
          !["ok", "uncertain", "out_of_scope"].includes(payload.status) ||
          typeof payload.answer !== "string" ||
          payload.evaluationOnly !== true ||
          payload.assistanceRecorded !== false ||
          payload.affectsIndependentFirstAttempt !== false
        ) {
          throw new Error("Ongeldige of niet-geïsoleerde AI-uitvoer bij " + item.caseId + ". Controleer de gedeeltelijke resultaten.");
        }

        results.push({
          caseId: item.caseId,
          questionId: item.questionId,
          helpType: item.helpType,
          repetition,
          testMessage: item.message,
          testStudentAnswer: item.answer?.response || null,
          status: payload.status,
          answer: payload.answer,
          evaluationOnly: true,
          assistanceRecorded: false,
          affectsIndependentFirstAttempt: false,
          expectedBehaviors: item.expectedBehaviors,
          mustNot: item.mustNot,
          reviewerScores: []
        });
        saveResults();
        console.log("Afgerond:", results.length, "/", total, "—", item.caseId, "(run", repetition + ")");
      }
    }
  } catch (error) {
    saveResults();
    console.error("Benchmark gedeeltelijk uitgevoerd:", error.message);
    console.error("Resultatenbestand:", destination);
    process.exitCode = 1;
    return;
  }

  saveResults();
  console.log("Alle modelantwoorden verzameld. Ze zijn nog niet beoordeeld en gelden niet als geslaagd.");
  console.log("Resultatenbestand:", destination);
}

if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) {
  main().catch(error => {
    console.error("AI-modelbenchmark niet gestart:", error.message);
    process.exitCode = 1;
  });
}
