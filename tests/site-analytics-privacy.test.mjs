import assert from "node:assert/strict";
import fs from "node:fs";
import test from "node:test";

const analytics = fs.readFileSync("assets/site-analytics.js", "utf8");

test("public browser telemetry stays disabled until legal and technical controls are approved", () => {
  assert.ok(analytics.includes('import("./problem-reports.js")'));
  assert.doesNotMatch(analytics, /createClient|site_usage_events|\.insert\(/);
  assert.match(analytics, /intentionally disabled in this preview/);
  assert.match(analytics, /legal basis, retention and abuse/);
});
