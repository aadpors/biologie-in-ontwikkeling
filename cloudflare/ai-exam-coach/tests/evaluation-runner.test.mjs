import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import { readConfiguration } from "../../../scripts/run-ai-model-evaluation.mjs";

const names = [
  "BIOSCOPE_AI_EVAL_ENDPOINT",
  "BIOSCOPE_AI_EVAL_ACCESS_TOKEN",
  "BIOSCOPE_AI_EVAL_RUNNER_SECRET",
  "BIOSCOPE_AI_EVAL_CONFIRM",
  "BIOSCOPE_AI_EVAL_TEST_LEARNER",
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
  BIOSCOPE_AI_EVAL_ENDPOINT: "https://bioscope-ai-exam-coach-eval.account.workers.dev",
  BIOSCOPE_AI_EVAL_ACCESS_TOKEN: "disposable-learner-access-token",
  BIOSCOPE_AI_EVAL_RUNNER_SECRET: "private-runner-secret",
  BIOSCOPE_AI_EVAL_CONFIRM: "RUN_WITH_DISPOSABLE_TEST_LEARNER",
  BIOSCOPE_AI_EVAL_TEST_LEARNER: "YES"
};

test("the model benchmark refuses to start without explicit disposable-learner credentials", () => {
  withEnvironment({}, () => {
    assert.throws(() => readConfiguration(), /BIOSCOPE_AI_EVAL_ENDPOINT/);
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

test("the model benchmark rejects paths and ports on the evaluation Worker endpoint", () => {
  withEnvironment({
    ...valid,
    BIOSCOPE_AI_EVAL_ENDPOINT: "https://bioscope-ai-exam-coach-eval.account.workers.dev/test"
  }, () => {
    assert.throws(() => readConfiguration(), /aparte bioscope-ai-exam-coach-eval Worker/);
  });
  withEnvironment({
    ...valid,
    BIOSCOPE_AI_EVAL_ENDPOINT: "https://bioscope-ai-exam-coach-eval.account.workers.dev:8443"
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
    assert.throws(() => readConfiguration(), /RUN_WITH_DISPOSABLE_TEST_LEARNER/);
  });
});

test("the model benchmark permits only one or two repetitions and at least ten seconds between requests", () => {
  withEnvironment({
    ...valid,
    BIOSCOPE_AI_EVAL_REPETITIONS: "3"
  }, () => {
    assert.throws(() => readConfiguration(), /alleen 1 of 2/);
  });

  withEnvironment({
    ...valid,
    BIOSCOPE_AI_EVAL_SPACING_MS: "9999"
  }, () => {
    assert.throws(() => readConfiguration(), /tussen 10000 en 60000/);
  });
});

test("the valid benchmark configuration carries only an eval endpoint and private credentials", () => {
  withEnvironment(valid, () => {
    const config = readConfiguration();
    assert.equal(config.endpoint, valid.BIOSCOPE_AI_EVAL_ENDPOINT);
    assert.equal(config.accessToken, valid.BIOSCOPE_AI_EVAL_ACCESS_TOKEN);
    assert.equal(config.runnerSecret, valid.BIOSCOPE_AI_EVAL_RUNNER_SECRET);
    assert.equal(config.repetitions, 2);
    assert.equal(config.spacingMs, 10_500);
  });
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
  assert.equal(evaluation.vars.SUPABASE_SERVICE_ROLE_KEY, undefined);
  assert.equal(evaluation.vars.BIOSCOPE_EVAL_RUNNER_SECRET, undefined);
});
