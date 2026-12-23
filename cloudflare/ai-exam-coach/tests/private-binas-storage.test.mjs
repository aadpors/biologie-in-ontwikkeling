import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const production = JSON.parse(readFileSync(new URL("../wrangler.jsonc", import.meta.url), "utf8"));
const evaluation = JSON.parse(readFileSync(new URL("../wrangler.eval.jsonc", import.meta.url), "utf8"));
const workerSource = readFileSync(new URL("../src/index.mjs", import.meta.url), "utf8");
const setupScript = readFileSync(new URL("../../../scripts/setup-private-binas-r2.ps1", import.meta.url), "utf8");

test("BiNaS R2 is bound only to the disabled production Worker in the EU jurisdiction", () => {
  assert.equal(production.vars.AI_ENABLED, "false");
  assert.deepEqual(production.r2_buckets, [{
    binding: "BINAS_PRIVATE",
    bucket_name: "bioscope-private-binas",
    jurisdiction: "eu"
  }]);
  assert.equal(evaluation.r2_buckets, undefined);
  assert.equal(evaluation.vars.AI_EVALUATION_MODE, "true");
});

test("BiNaS learner-facing policy remains written-only and edition 7 until edition 8", () => {
  assert.match(workerSource, /BiNaS 7e editie totdat de 8e editie verschijnt/i);
  assert.match(workerSource, /BioScope deelt nooit afbeeldingen, scans, paginaweergaven/i);
  assert.match(workerSource, /uitsluitend tekstueel en in eigen bewoordingen/i);
  assert.match(workerSource, /reconstrueer geen tabel/i);
});

test("private R2 setup verifies the exact source file and disables public delivery", () => {
  assert.match(setupScript, /3cc3083cc4a8f6b11f55cba870b00947d771d3bd0a5e9f5a89e13b68b37bf5c3/i);
  assert.match(setupScript, /--jurisdiction eu/);
  assert.match(setupScript, /r2 bucket dev-url disable/);
  assert.match(setupScript, /r2 bucket domain list/);
  assert.match(setupScript, /domainMatches\.Count -gt 0/);
  assert.match(setupScript, /"r2", "object", "put"/);
  assert.match(setupScript, /"r2", "object", "get"/);
  assert.match(setupScript, /deploy --dry-run/);
  assert.match(setupScript, /AI_ENABLED blijft false/);
});
