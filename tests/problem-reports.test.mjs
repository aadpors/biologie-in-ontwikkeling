import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";

const migration = fs.readFileSync("supabase/migrations/20261231170000_bioscope_problem_reports.sql", "utf8");
const reporter = fs.readFileSync("assets/problem-reports.js", "utf8");
const analytics = fs.readFileSync("assets/site-analytics.js", "utf8");
const admin = fs.readFileSync("beheer/index.html", "utf8");

test("problem report storage keeps public submission separate from admin review", () => {
  assert.match(migration, /create table if not exists public\.bioscope_problem_reports/i);
  assert.match(migration, /enable row level security/i);
  assert.match(migration, /for insert\s+to anon, authenticated/i);
  assert.match(migration, /for select\s+to authenticated/i);
  assert.match(migration, /app_metadata.*role.*admin/s);
  assert.match(migration, /for update\s+to authenticated/i);
  assert.match(migration, /revoke all on table public\.bioscope_problem_reports from public, anon, authenticated/i);
  assert.doesNotMatch(migration, /grant select .* to anon/i);
  assert.doesNotMatch(migration, /ip_address|email|user_id|learner_answer|session_id/i);
});

test("public feedback does not collect URL query strings or learner data", () => {
  assert.match(reporter, /page_path: location\.pathname/);
  assert.doesNotMatch(reporter, /location\.(?:search|hash|href)/);
  assert.doesNotMatch(reporter, /learner_answer|answer_text|email|user_id|session_id|navigator\.userAgent/i);
  assert.match(reporter, /\.from\("bioscope_problem_reports"\)\.insert/);
  assert.match(reporter, /heading\.id = "bs-problem-title"/);
  assert.match(reporter, /stylesheet\.href = new URL\("css\/problem-reports\.css", assetRoot\)\.href/);
  assert.match(reporter, /\.bs-problem-question-trigger/);
  assert.match(reporter, /MutationObserver/);
});

test("the homepage, student page and teacher publication page inherit the widget safely", () => {
  assert.match(analytics, /import\(["\\']\.\/problem-reports\.js/);
  for (const [file, pageName] of [
    ["contextenbibliotheek.html", "Contextenbibliotheek"],
    ["gedeelde-oefenset.html", "Gedeelde oefenset"],
    ["oefenset-gesprek.html", "Gesprekken"],
    ["oefenset-rapportage.html", "Rapportage"],
    ["toetsen.html", "Oefensets"]
  ]) {
    const html = fs.readFileSync(file, "utf8");
    assert.match(html, /assets\/problem-reports\.js/, file + " moet de meldmodule laden");
  }
});

test("admin review panel is wired to the existing protected admin session", () => {
  assert.match(admin, /id="problem-reports-list"/);
  assert.match(admin, /loadProblemReports\(\)/);
  assert.match(admin, /bioscope_problem_reports/);
  assert.match(admin, /problem-report-status-filter/);
  assert.match(admin, /loadProblemReports\(\)/);
});
