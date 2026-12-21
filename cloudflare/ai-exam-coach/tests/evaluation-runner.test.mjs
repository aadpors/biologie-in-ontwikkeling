import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import { readConfiguration, validateEvaluationHealth } from "../../../scripts/run-ai-model-evaluation.mjs";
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
