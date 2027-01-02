import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";

const migration = fs.readFileSync("supabase/migrations/20261231170000_bioscope_problem_reports.sql", "utf8");
const rateLimitMigration = fs.readFileSync("supabase/migrations/20261231180000_bioscope_problem_report_rate_limit.sql", "utf8");
const reporter = fs.readFileSync("assets/problem-reports.js", "utf8");
const edge = fs.readFileSync("supabase/functions/bioscope-submit-problem-report/index.ts", "utf8");
const analytics = fs.readFileSync("assets/site-analytics.js", "utf8");
const admin = fs.readFileSync("beheer/index.html", "utf8");
const config = fs.readFileSync("supabase/config.jsonc", "utf8");
const sitekeyConfig = fs.readFileSync("assets/problem-reports-config.js", "utf8");
const notificationEdge = fs.readFileSync("supabase/functions/bioscope-practice-set-message-notification/index.ts", "utf8");
const learnerAccountsEdge = fs.readFileSync("supabase/functions/bioscope-learner-accounts/index.ts", "utf8");
const learnerDeleteEdge = fs.readFileSync("supabase/functions/bioscope-delete-learner-account/index.ts", "utf8");
const learnerLoginEdge = fs.readFileSync("supabase/functions/bioscope-learner-login/index.ts", "utf8");
const privacyPage = fs.readFileSync("privacyverklaring.html", "utf8");
const reportRetention = fs.readFileSync("supabase/migrations/20261231180000_bioscope_problem_report_rate_limit.sql", "utf8");

test("problem report storage is readable only by admins and writable only by the backend", () => {
  assert.match(migration, /create table if not exists public\.bioscope_problem_reports/i);
  assert.match(migration, /enable row level security/i);
  assert.match(migration, /for select\s+to authenticated/i);
  assert.match(migration, /app_metadata.*role.*admin/s);
  assert.match(migration, /for update\s+to authenticated/i);
  assert.match(migration, /revoke all on table public\.bioscope_problem_reports from public, anon, authenticated/i);
  assert.match(migration, /grant insert \([\s\S]*?\) on public\.bioscope_problem_reports to service_role/i);
  assert.ok(migration.includes(") on public.bioscope_problem_reports to service_role;"));
  assert.ok(!migration.includes(") on public.bioscope_problem_reports to anon;"));
  assert.ok(!migration.includes(") on public.bioscope_problem_reports to authenticated;"))
  assert.doesNotMatch(migration, /Public can submit BioScope problem reports/i);
  const reportTableStart = migration.indexOf(
    "create table if not exists public.bioscope_problem_reports ("
  );
  const reportTableEnd = migration.indexOf("\n);", reportTableStart);
  assert.ok(reportTableStart >= 0 && reportTableEnd > reportTableStart,
    "The problem-report table definition must be present.");
  const reportTableDefinition = migration.slice(reportTableStart, reportTableEnd);
  const reportColumns = reportTableDefinition
    .split("\n")
    .slice(1)
    .map((line) => line.trim().split(/\s+/, 1)[0].replace(/,$/, ""));
  assert.equal(
    ["ip_address", "email", "user_id", "learner_answer", "session_id"].some((column) =>
      reportColumns.includes(column)
    ),
    false,
    "Problem-report rows must not persist network identifiers, account identifiers or learner answers."
  );
});

test("local development origins are rejected by the hosted Edge Function", () => {
  const start = edge.indexOf("const PRODUCTION_ORIGINS = new Set([");
  const end = edge.indexOf("]);", start);
  assert.ok(start >= 0 && end > start, "Production origin allowlist must be explicit.");
  const productionOrigins = edge.slice(start, end);
  assert.doesNotMatch(productionOrigins, /localhost|127\\.0\\.0\\.1/i,
    "Localhost must never be in the hosted production allowlist.");
  assert.ok(edge.includes("!HOSTED_EDGE_RUNTIME && LOCAL_DEVELOPMENT_ORIGINS.has(origin)"),
    "Local development origins may be accepted only outside the hosted runtime.");
});
test("public feedback does not collect URL query strings or learner data", () => {
  assert.match(reporter, /page_path: location\.pathname/);
  assert.doesNotMatch(reporter, /location\.(?:search|hash|href)/);
  assert.doesNotMatch(reporter, /learner_answer|answer_text|email|user_id|session_id|navigator\.userAgent/i);
  assert.match(reporter, /functions\.invoke\("bioscope-submit-problem-report"/);
  assert.doesNotMatch(reporter, /\.from\("bioscope_problem_reports"\)\.insert/);
  assert.match(reporter, /turnstile\.render/);
  assert.match(reporter, /turnstile\.reset/);
  assert.match(reporter, /categoryPlaceholder\.selected = true/);
  assert.match(reporter, /Kies eerst een categorie voor je melding/);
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

test("the report inbox requires a verified TOTP second factor before the UI is shown", () => {
  assert.ok(admin.includes("supabase.auth.mfa.getAuthenticatorAssuranceLevel()"));
  assert.ok(admin.includes("supabase.auth.mfa.listFactors()"));
  assert.ok(admin.includes("supabase.auth.mfa.enroll("));
  assert.ok(admin.includes("supabase.auth.mfa.challenge("));
  assert.ok(admin.includes("supabase.auth.mfa.verify("));
  assert.ok(admin.includes('assurance.data.currentLevel === "aal2" && assurance.data.nextLevel === "aal2"'));
  assert.ok(admin.includes('assurance.data?.nextLevel !== "aal2"'));
  assert.match(admin, /problem-report-mfa-gate/);
  assert.match(admin, /problem-reports-content/);
});

test("verified MFA factor lookup stays private and grants no Auth-table read access to browser roles", () => {
  assert.ok(migration.includes("create or replace function bioscope_private.current_user_has_verified_mfa_factor()"));
  assert.ok(migration.includes("security definer"));
  assert.ok(migration.includes("set search_path = ''"));
  assert.ok(migration.includes("revoke all on function bioscope_private.current_user_has_verified_mfa_factor() from public, anon, authenticated;"));
  assert.ok(migration.includes("grant execute on function bioscope_private.current_user_has_verified_mfa_factor() to authenticated;"));
  assert.ok(!config.includes('"bioscope_private"'), "The private schema must not be exposed through the Supabase Data API.");
});

test("admin review panel is wired to the existing protected admin session", () => {
  assert.match(admin, /id="problem-reports-list"/);
  assert.match(admin, /loadProblemReports\(\)/);
  assert.match(admin, /bioscope_problem_reports/);
  assert.match(admin, /problem-report-status-filter/);
});

test("the Edge Function requires Turnstile, trusted host and server-side validation", () => {
  assert.match(edge, /siteverify/);
  const allowedFieldsStart = edge.indexOf("const allowedFields = new Set([");
  const allowedFieldsEnd = edge.indexOf("]);", allowedFieldsStart);
  assert.ok(allowedFieldsStart >= 0 && allowedFieldsEnd > allowedFieldsStart,
    "The report Edge Function must keep an explicit request-field allowlist.");
  const allowedFieldsBlock = edge.slice(allowedFieldsStart, allowedFieldsEnd);
  assert.doesNotMatch(allowedFieldsBlock, /email|user_id|learner_answer|session_id|ip_address/i,
    "Personal identifiers and learner answers must not be accepted report fields.");
  assert.ok(edge.includes("Object.keys(body).some(field => !allowedFields.has(field))"),
    "Unexpected request fields must be rejected, not silently forwarded.");
  assert.doesNotMatch(edge, /remoteip/, "The optional client IP must not be sent separately to Siteverify.");
  assert.match(edge, /result\?\.success !== true/);
  assert.match(edge, /result\.hostname === expectedHostname/);
  assert.match(edge, /result\.action === "problem_report"/);
  assert.match(edge, /TURNSTILE_TEST_TOKEN = "XXXX\.DUMMY\.TOKEN\.XXXX"/);
  assert.match(edge, /token === TURNSTILE_TEST_TOKEN/);
  assert.match(edge, /cf-connecting-ip/);
  assert.match(edge, /MAX_REQUEST_BODY_BYTES = 8192/);
  assert.match(edge, /reader\.read\(\)/);
  assert.match(edge, /reader\.cancel\(\)/);
  assert.doesNotMatch(edge, /req\.json\(\)/);
  assert.doesNotMatch(edge, /headers\.get\(["']x-forwarded-for["']\)/i);
  assert.match(edge, /reserve_bioscope_problem_report_slot/);
  assert.match(edge, /claim_bioscope_problem_report_token/);
  assert.match(edge, /async function hashToken\(token\)/);
  assert.match(edge, /p_token_hash: tokenHash/);
  assert.match(edge, /claimResult === "duplicate_token"/);
  const reserveIndex = edge.indexOf('rpc("reserve_bioscope_problem_report_slot"');
  const verifyIndex = edge.indexOf("verifyTurnstile(body.turnstileToken", reserveIndex);
  const claimIndex = edge.indexOf('rpc("claim_bioscope_problem_report_token"');
  assert.ok(reserveIndex >= 0 && verifyIndex > reserveIndex && claimIndex > verifyIndex,
    "The IP rate limit must run before Siteverify and token claiming after Siteverify");
  assert.match(edge, /bioscope:problem-reports:ip-rate-limit:v1/);
  assert.match(edge, /x-content-type-options/);
  assert.match(edge, /referrer-policy/);
  assert.match(edge, /bioscope_problem_reports/);
  const parseable = edge.split("\n").filter(line => !line.trim().startsWith("import ")).join("\n");
  assert.doesNotThrow(() => new Function(parseable));
});

test("the rate limiter stores privacy-preserving digests and enforces classroom-friendly ceilings", () => {
  assert.match(rateLimitMigration, /create table if not exists bioscope_private\.problem_report_attempts/);
  assert.match(rateLimitMigration, /enable row level security/i);
  assert.match(rateLimitMigration, /revoke all on bioscope_private\.problem_report_attempts from public, anon, authenticated/i);
  assert.ok(!rateLimitMigration.includes(" on bioscope_private.problem_report_attempts to service_role;"));
  assert.match(rateLimitMigration, /v_recent_count >= 40 or v_daily_count >= 200/);
  assert.match(rateLimitMigration, /interval '24 hours'/);
  assert.match(rateLimitMigration, /create table if not exists bioscope_private\.problem_report_token_claims/i);
  assert.match(rateLimitMigration, /revoke all on function public\.reserve_bioscope_problem_report_slot\(text\) from public, anon, authenticated/i);
  assert.match(rateLimitMigration, /grant execute on function public\.reserve_bioscope_problem_report_slot\(text\) to service_role/i);
  assert.match(rateLimitMigration, /revoke all on function public\.claim_bioscope_problem_report_token\(text\) from public, anon, authenticated/i);
  assert.match(rateLimitMigration, /grant execute on function public\.claim_bioscope_problem_report_token\(text\) to service_role/i);
  assert.match(rateLimitMigration, /problem_report_token_claims[\s\S]*?interval '10 minutes'/i);
  assert.match(rateLimitMigration, /drop function if exists public\.consume_bioscope_problem_report_slot\(text, text\)/i);
  assert.ok(reportRetention.includes("interval '180 days'"));
  assert.ok(reportRetention.includes("bioscope-problem-report-report-retention"));
});

test("the public submit function is configured without JWT but uses server-side bot verification", () => {
  assert.match(config, /"bioscope-submit-problem-report"\s*:\s*\{\s*"verify_jwt"\s*:\s*false\s*\}/);
  assert.match(sitekeyConfig, /PROBLEM_REPORTS_TURNSTILE_SITE_KEY = "[A-Za-z0-9_-]{20,}"/);
  assert.match(edge, /CLOUDFLARE_TURNSTILE_SECRET_KEY/);
  assert.match(edge, /Deno\.env\.get\("SB_REGION"\)/);
  assert.match(edge, /Deno\.env\.get\("DENO_DEPLOYMENT_ID"\)/);
  assert.match(edge, /HOSTED_EDGE_RUNTIME && TURNSTILE_SECRET === TURNSTILE_TEST_SECRET/);
});


test("the teacher-notification Edge Function limits input and keeps message/provider data out of logs", () => {
  assert.ok(notificationEdge.includes('"https://bioscope.edu.eu.org"'));
  assert.ok(notificationEdge.includes("const PRODUCTION_ORIGINS = new Set(["));
  assert.ok(notificationEdge.includes("!HOSTED_EDGE_RUNTIME && LOCAL_DEVELOPMENT_ORIGINS.has(origin)"));
  assert.ok(notificationEdge.includes("if (!isAllowedOrigin(origin))"));
  assert.ok(notificationEdge.includes('const allowedOrigin = isAllowedOrigin(origin) ? origin : "null";'));
  for (const [name, source] of [
    ["problem report", edge],
    ["teacher notification", notificationEdge],
    ["learner accounts", learnerAccountsEdge],
    ["learner account deletion", learnerDeleteEdge],
    ["learner login", learnerLoginEdge]
  ]) {
    assert.ok(source.includes("npm:@supabase/supabase-js@2.121.0"), name + " must use the current pinned Supabase JS SDK.");
    assert.ok(!source.includes("@supabase/supabase-js@2.49.1"), name + " must not use the obsolete SDK pin.");
  }
  assert.ok(notificationEdge.includes("MAX_REQUEST_BODY_BYTES = 8192"));
  assert.ok(notificationEdge.includes('requestContentType !== "application/json"'));
  assert.ok(notificationEdge.includes("AbortSignal.timeout(10000)"));
  assert.ok(!notificationEdge.includes("responseText"));
  assert.ok(!notificationEdge.includes("mailResponse.text()"));
  assert.ok(!notificationEdge.includes('console.error("Practice-set message notification failed:", error)'));
  assert.ok(notificationEdge.includes("mark_practice_set_message_notification_sent"));
  assert.ok(notificationEdge.includes("Voor dit bericht is al een notificatie verwerkt"));
});

test("browser dependencies are pinned and included in the privacy inventory", () => {
  const library = fs.readFileSync("bibliotheek.html", "utf8");
  assert.ok(library.includes("supabase-js@2.121.0"));
  assert.ok(!library.includes("supabase-js@2</script>"));
  assert.ok(privacyPage.includes("Google Fonts"));
  assert.ok(privacyPage.includes("jsDelivr CDN"));
  assert.ok(privacyPage.includes("jsDelivr CDN"));
  assert.ok(privacyPage.includes("jsDelivr-privacyverklaring"));
  assert.ok(privacyPage.includes("CDN-verzoeken kunnen onder meer IP-adres"));
});

test("the privacy statement is clearly marked as a non-public draft and linked from the main pages", () => {
  assert.ok(privacyPage.includes('name="robots" content="noindex,nofollow"'));
  assert.ok(privacyPage.includes("CONCEPT — nog niet publiceren"));
  assert.ok(privacyPage.includes("[volledige juridische naam"));
  assert.ok(privacyPage.includes("[per doel de bevestigde AVG-grondslag invullen]"));
  for (const page of [
    "index.html","examenoefenen.html","bibliotheek.html","contextenbibliotheek.html",
    "toetsen.html","gedeelde-oefenset.html","oefenset-gesprek.html","oefenset-rapportage.html"
  ]) {
    const html = fs.readFileSync(page, "utf8");
    assert.ok(html.includes('href="./privacyverklaring.html"'),
      page + " must link to the draft privacy notice");
  }
});

test("admin problem-report content is cleared from memory and the DOM on sign-out", () => {
  assert.ok(admin.includes("function clearProblemReportSensitiveState() {"));
  assert.ok(admin.includes("problemReportsCache = [];"));
  assert.ok(admin.includes("let problemReportsLoadGeneration=0;"));
  assert.ok(admin.includes("problemReportsLoadGeneration++;"));
  assert.ok(admin.includes("let problemReportMfaGeneration = 0;"));
  assert.ok(admin.includes("problemReportMfaGeneration++;"));
  assert.ok(admin.includes("const generation = ++problemReportMfaGeneration;"));
  assert.ok(admin.includes("async function ensureProblemReportMfa(generation = problemReportMfaGeneration)"));
  assert.ok(admin.includes("if (generation !== problemReportMfaGeneration) return false;"));
  assert.ok(admin.includes("if (generation !== problemReportMfaGeneration) return;"));
  assert.ok(admin.includes("problemReportMfaBusy = false;"));
  assert.ok(admin.includes("const loadGeneration=++problemReportsLoadGeneration;"));
  const staleRequestGuard = "if (loadGeneration !== problemReportsLoadGeneration) return;";
  assert.ok(admin.split(staleRequestGuard).length - 1 >= 4,
    "Stale MFA and database requests must not repopulate report data after sign-out.");
  assert.ok(admin.includes('$("problem-reports-list")?.replaceChildren();'));
  assert.ok(admin.includes('$("problem-report-mfa-secret").textContent = "";'));
  const authHandlerStart = admin.indexOf("supabase.auth.onAuthStateChange(event=>");
  const authHandlerEnd = admin.indexOf("});", authHandlerStart);
  assert.ok(authHandlerStart >= 0 && authHandlerEnd > authHandlerStart,
    "The Supabase auth state handler must be present.");
  const authHandler = admin.slice(authHandlerStart, authHandlerEnd);
  assert.ok(authHandler.includes('event==="SIGNED_OUT"'));
  assert.ok(authHandler.includes("clearProblemReportSensitiveState();"));
});
