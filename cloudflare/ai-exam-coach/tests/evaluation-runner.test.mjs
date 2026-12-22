import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import { createHash } from "node:crypto";
import { readConfiguration, validateEvaluationHealth, validatePublishedSourceBundles, validatePublishedSourceBundleBytes } from "../../../scripts/run-ai-model-evaluation.mjs";
import { DEFAULT_LIMITS } from "../src/limits.mjs";

const names = [
  "BIOSCOPE_AI_EVAL_ENDPOINT",
  "BIOSCOPE_AI_EVAL_RUNNER_SECRET",
  "BIOSCOPE_AI_EVAL_WORKERS_DEV_SUBDOMAIN",
  "BIOSCOPE_AI_EVAL_CONFIRM",
  "BIOSCOPE_AI_EVAL_REPETITIONS",
  "BIOSCOPE_AI_EVAL_SPACING_MS"
];

function withEnvironment(values, callback) {
  const previous = new Map(names.map(name => [name, process.env[name]]));
  for (const name of names) delete process.env[name];
  Object.assign(process.env, values);
  try {
    callback();
  } finally {
    for (const [name, value] of previous) {
      if (value === undefined) delete process.env[name];
      else process.env[name] = value;
    }
  }
}


const evaluationCases = JSON.parse(fs.readFileSync(
  new URL("../../../ai-exam-bundles/model-evaluation-cases.json", import.meta.url),
  "utf8"
));

function approvedSourceManifest(evaluation = evaluationCases) {
  const questionIds = [...new Set(evaluation.cases.map(item => item.questionId))];
  return {
    schemaVersion: 1,
    bundleVersion: "fixture-reviewed-v1",
    questions: Object.fromEntries(questionIds.map(questionId => [questionId, {
      available: true,
      approved: true,
      complete: true,
      reviewStatus: "approved",
      sourceFingerprint: "a".repeat(64),
      bundlePath: "questions/" + questionId + "-0123456789abcdef.json",
      bundleSha256: "b".repeat(64)
    }]))
  };
}

test("the model benchmark validates all eight unique source bundles before contacting the evaluation Worker", () => {
  const result = validatePublishedSourceBundles(approvedSourceManifest(), evaluationCases);
  assert.equal(result.bundleVersion, "fixture-reviewed-v1");
  assert.equal(result.questionIds.length, 8);
});

test("the model benchmark blocks pending or incomplete source bundles before any model calls", () => {
  const manifest = approvedSourceManifest();
  manifest.questions["havo-2021-t1-q01"].available = false;
  manifest.questions["havo-2021-t1-q01"].approved = false;
  manifest.questions["havo-2021-t1-q01"].reviewStatus = "pending";
  assert.throws(
    () => validatePublishedSourceBundles(manifest, evaluationCases),
    /1 van de 8 unieke bronbundels.*havo-2021-t1-q01.*geen modelaanroepen/i
  );
});

test("the model benchmark rejects missing and unsafe bundle metadata", () => {
  const missing = approvedSourceManifest();
  delete missing.questions["vwo-2021-t1-q03"];
  assert.throws(() => validatePublishedSourceBundles(missing, evaluationCases), /vwo-2021-t1-q03/);

  const unsafePath = approvedSourceManifest();
  unsafePath.questions["havo-2021-t1-q01"].bundlePath = "questions/../private.json";
  assert.throws(() => validatePublishedSourceBundles(unsafePath, evaluationCases), /havo-2021-t1-q01/);

  const badHash = approvedSourceManifest();
  badHash.questions["havo-2021-t1-q01"].bundleSha256 = "not-a-sha";
  assert.throws(() => validatePublishedSourceBundles(badHash, evaluationCases), /havo-2021-t1-q01/);

  assert.throws(() => validatePublishedSourceBundles({schemaVersion:1,questions:{}}, evaluationCases), /manifesten of benchmarkcases/);
});

test("the model benchmark validates the exact bundle bytes and source fingerprint", () => {
  const questionId = "havo-2021-t1-q01";
  const manifest = approvedSourceManifest();
  const entry = manifest.questions[questionId];
  const bundle = {
    schemaVersion: 1,
    questionId,
    bundleVersion: manifest.bundleVersion,
    complete: true,
    review: {status:"approved"},
    sourceFingerprint: entry.sourceFingerprint
  };
  const bytes = Buffer.from(JSON.stringify(bundle), "utf8");
  entry.bundleSha256 = createHash("sha256").update(bytes).digest("hex");

  assert.deepEqual(
    validatePublishedSourceBundleBytes(bytes, entry, questionId, manifest.bundleVersion),
    bundle
  );
  assert.throws(
    () => validatePublishedSourceBundleBytes(Buffer.from("{}"), entry, questionId, manifest.bundleVersion),
    /SHA-256.*geen modelaanroepen/i
  );

  const mismatched = {...bundle, sourceFingerprint:"f".repeat(64)};
  const mismatchedBytes = Buffer.from(JSON.stringify(mismatched), "utf8");
  entry.bundleSha256 = createHash("sha256").update(mismatchedBytes).digest("hex");
  assert.throws(
    () => validatePublishedSourceBundleBytes(mismatchedBytes, entry, questionId, manifest.bundleVersion),
    /goedgekeurde manifest.*geen modelaanroepen/i
  );
});

const valid = {
  BIOSCOPE_AI_EVAL_ENDPOINT: "https://bioscope-ai-exam-coach-eval.bioscopeaccount.workers.dev",
  BIOSCOPE_AI_EVAL_RUNNER_SECRET: "x".repeat(32),
  BIOSCOPE_AI_EVAL_WORKERS_DEV_SUBDOMAIN: "bioscopeaccount",
  BIOSCOPE_AI_EVAL_CONFIRM: "RUN_ISOLATED_MODEL_EVALUATION"
};

test("the evaluation runner requires a healthy evaluation-only Worker running the exact benchmark model", () => {
  const expectedModel = "@cf/google/gemma-4-26b-a4b-it";
  assert.deepEqual(validateEvaluationHealth({
    enabled: true,
    evaluationOnly: true,
    model: expectedModel
  }, expectedModel), {
    enabled: true,
    evaluationOnly: true,
    model: expectedModel
  });
  assert.throws(() => validateEvaluationHealth({
    enabled: true,
    evaluationOnly: false,
    model: expectedModel
  }, expectedModel), /niet aantoonbaar geïsoleerd/i);
  assert.throws(() => validateEvaluationHealth({
    enabled: true,
    evaluationOnly: true,
    model: "@cf/another/model"
  }, expectedModel), /niet het vooraf goedgekeurde model/i);
});

test("the model benchmark refuses to start without an endpoint and private runner secret", () => {
  withEnvironment({}, () => {
    assert.throws(() => readConfiguration(), /BIOSCOPE_AI_EVAL_ENDPOINT/);
  });
});

test("the model benchmark rejects runner secrets shorter than 32 UTF-8 bytes", () => {
  for (const secret of ["x".repeat(31), "é".repeat(15)]) {
    withEnvironment({
      ...valid,
      BIOSCOPE_AI_EVAL_RUNNER_SECRET: secret
    }, () => {
      assert.throws(() => readConfiguration(), /minimaal 32 bytes/i);
    });
  }

  withEnvironment({
    ...valid,
    BIOSCOPE_AI_EVAL_RUNNER_SECRET: "é".repeat(16)
  }, () => {
    assert.equal(readConfiguration().runnerSecret, "é".repeat(16));
  });
});

test("the model benchmark refuses the production Worker hostname", () => {
  withEnvironment({
    ...valid,
    BIOSCOPE_AI_EVAL_ENDPOINT: "https://bioscope-ai-exam-coach.account.workers.dev"
  }, () => {
    assert.throws(() => readConfiguration(), /aparte bioscope-ai-exam-coach-eval Worker/);
  });
});

test("the model benchmark rejects arbitrary hosts that merely contain the word eval", () => {
  withEnvironment({
    ...valid,
    BIOSCOPE_AI_EVAL_ENDPOINT: "https://evil-eval.example.com"
  }, () => {
    assert.throws(() => readConfiguration(), /aparte bioscope-ai-exam-coach-eval Worker/);
  });
});

test("the model benchmark accepts only one Cloudflare account subdomain, not a nested workers.dev hostname", () => {
  withEnvironment({
    ...valid,
    BIOSCOPE_AI_EVAL_ENDPOINT: "https://bioscope-ai-exam-coach-eval.bioscopeaccount.attacker.workers.dev"
  }, () => {
    assert.throws(() => readConfiguration(), /aparte bioscope-ai-exam-coach-eval Worker/);
  });
});

test("the model benchmark rejects paths and ports on the evaluation Worker endpoint", () => {
  withEnvironment({
    ...valid,
    BIOSCOPE_AI_EVAL_ENDPOINT: "https://bioscope-ai-exam-coach-eval.bioscopeaccount.workers.dev/test"
  }, () => {
    assert.throws(() => readConfiguration(), /aparte bioscope-ai-exam-coach-eval Worker/);
  });
  withEnvironment({
    ...valid,
    BIOSCOPE_AI_EVAL_ENDPOINT: "https://bioscope-ai-exam-coach-eval.bioscopeaccount.workers.dev:8443"
  }, () => {
    assert.throws(() => readConfiguration(), /aparte bioscope-ai-exam-coach-eval Worker/);
  });
});

test("the model benchmark requires HTTPS and an evaluation-only hostname", () => {
  withEnvironment({
    ...valid,
    BIOSCOPE_AI_EVAL_ENDPOINT: "http://bioscope-ai-exam-coach-eval.account.workers.dev"
  }, () => {
    assert.throws(() => readConfiguration(), /HTTPS-URL/);
  });
});

test("the model benchmark requires its private runner secret and explicit confirmation", () => {
  const missingSecret = { ...valid };
  delete missingSecret.BIOSCOPE_AI_EVAL_RUNNER_SECRET;
  withEnvironment(missingSecret, () => {
    assert.throws(() => readConfiguration(), /BIOSCOPE_AI_EVAL_RUNNER_SECRET/);
  });

  withEnvironment({
    ...valid,
    BIOSCOPE_AI_EVAL_CONFIRM: "YES"
  }, () => {
    assert.throws(() => readConfiguration(), /RUN_ISOLATED_MODEL_EVALUATION/);
  });
});

test("the model benchmark is locked to exactly two repetitions and at least ten seconds between requests", () => {
  for (const repetitions of ["1", "3", "0", "2.5"]) {
    withEnvironment({
      ...valid,
      BIOSCOPE_AI_EVAL_REPETITIONS: repetitions
    }, () => {
      assert.throws(() => readConfiguration(), /staat vast op 2/,
        "A benchmark with " + repetitions + " repetitions cannot satisfy the fixed twenty-output release gate");
    });
  }

  withEnvironment({
    ...valid,
    BIOSCOPE_AI_EVAL_SPACING_MS: "9999"
  }, () => {
    assert.throws(() => readConfiguration(), /tussen 10000 en 60000/);
  });
});

test("the valid benchmark configuration needs only the isolated endpoint and private runner key", () => {
  withEnvironment(valid, () => {
    const config = readConfiguration();
    assert.equal(config.endpoint, valid.BIOSCOPE_AI_EVAL_ENDPOINT);
    assert.equal(config.expectedWorkersDevSubdomain, "bioscopeaccount");
    assert.equal(config.runnerSecret, valid.BIOSCOPE_AI_EVAL_RUNNER_SECRET);
    assert.equal(Object.hasOwn(config, "accessToken"), false);
    assert.equal(config.repetitions, 2);
    assert.equal(config.spacingMs, 10_500);
  });
});


test("the two-pass benchmark fits exactly within session, daily and per-question limits", () => {
  const evaluation = JSON.parse(fs.readFileSync(
    new URL("../../../ai-exam-bundles/model-evaluation-cases.json", import.meta.url),
    "utf8"
  ));
  const requestsPerQuestion = 2;
  const totalRequests = evaluation.cases.length * requestsPerQuestion;
  assert.equal(evaluation.cases.length, 10);
  assert.equal(totalRequests, 20);
  assert.equal(DEFAULT_LIMITS.maximumPerSession, totalRequests);
  assert.ok(DEFAULT_LIMITS.maximumPerDay >= totalRequests);
  assert.ok(DEFAULT_LIMITS.maximumPerQuestionPerDay >= requestsPerQuestion);
});

test("production and evaluation Worker configurations are separate and secrets are never checked in", () => {
  const production = JSON.parse(fs.readFileSync(new URL("../wrangler.jsonc", import.meta.url), "utf8"));
  const evaluation = JSON.parse(fs.readFileSync(new URL("../wrangler.eval.jsonc", import.meta.url), "utf8"));

  assert.equal(production.name, "bioscope-ai-exam-coach");
  assert.equal(production.vars.AI_ENABLED, "false");
  assert.equal(production.vars.AI_EVALUATION_MODE, undefined);

  assert.equal(evaluation.name, "bioscope-ai-exam-coach-eval");
  assert.equal(evaluation.vars.AI_ENABLED, "true");
  assert.equal(evaluation.vars.AI_EVALUATION_MODE, "true");
  assert.equal(evaluation.vars.ALLOWED_ORIGIN, "https://bioscope-ai-evaluation.invalid");
  assert.notEqual(evaluation.name, production.name);
  assert.equal(evaluation.vars.SUPABASE_URL, undefined);
  assert.equal(evaluation.vars.SUPABASE_PUBLISHABLE_KEY, undefined);
  assert.equal(evaluation.vars.SUPABASE_SERVICE_ROLE_KEY, undefined);
  assert.equal(evaluation.vars.BIOSCOPE_EVAL_RUNNER_SECRET, undefined);
});


test("the model benchmark rejects malformed Cloudflare account subdomain labels", () => {
  const cases = [
    { value: "-bioscopeaccount", error: /workers.dev-accountsubdomein/i },
    { value: "bioscopeaccount-", error: /workers.dev-accountsubdomein/i },
    // A dot changes the hostname shape, so the earlier exact Worker-host guard rejects it.
    { value: "bi.oscope", error: /aparte bioscope-ai-exam-coach-eval Worker/i },
    { value: "a".repeat(64), error: /workers.dev-accountsubdomein/i }
  ];
  for (const item of cases) {
    withEnvironment({
      ...valid,
      BIOSCOPE_AI_EVAL_WORKERS_DEV_SUBDOMAIN: item.value,
      BIOSCOPE_AI_EVAL_ENDPOINT: "https://bioscope-ai-exam-coach-eval." + item.value + ".workers.dev"
    }, () => {
      assert.throws(() => readConfiguration(), item.error,
        "An invalid DNS label must be rejected before the runner secret is sent: " + item.value);
    });
  }
});

test("the model benchmark requires a separately pinned Cloudflare account subdomain", () => {
  const missingPin = { ...valid };
  delete missingPin.BIOSCOPE_AI_EVAL_WORKERS_DEV_SUBDOMAIN;
  withEnvironment(missingPin, () => {
    assert.throws(() => readConfiguration(), /vaste Cloudflare workers\.dev-accountsubdomein/i);
  });

  withEnvironment({
    ...valid,
    BIOSCOPE_AI_EVAL_ENDPOINT: "https://bioscope-ai-exam-coach-eval.otheraccount.workers.dev"
  }, () => {
    assert.throws(() => readConfiguration(), /af van het vastgelegde Cloudflare-accountsubdomein/i);
  });
});
