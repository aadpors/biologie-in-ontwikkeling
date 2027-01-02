const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs");

(async () => {
  fs.mkdirSync("artifacts", { recursive: true });
  const browser = await chromium.launch({ headless: true });
  const errors = [];
  const mockModule = [
    "export function createClient() {",
    "  const role = localStorage.getItem('mockRole') || 'admin';",
    "  const isAdmin = ['admin', 'adminaal1', 'adminchallenge'].includes(role);",
    "  const user = role === 'signedout' ? null : { id: 'mock-user', email: isAdmin ? 'admin@example.test' : role === 'anonymous' ? null : 'user@example.test', app_metadata: isAdmin ? { role: 'admin' } : {}, is_anonymous: role === 'anonymous' };",
    "  const events = [",
    "    { event_type: 'page_view', page_key: 'home', created_at: new Date().toISOString() },",
    "    { event_type: 'page_view', page_key: 'practice', created_at: new Date().toISOString() },",
    "    { event_type: 'module_open', page_key: 'home', created_at: new Date().toISOString() }",
    "  ];",
    "  const practiceSets = [{ id: 'set-1', title: 'Biologie toets', status: 'published', updated_at: new Date().toISOString() }];",
    "  const problemReports = [{ id: 'report-1', category: 'content_error', description: 'De antwoordindicatie lijkt niet aan te sluiten bij de bron.', page_key: 'practice', page_path: '/examenoefenen.html', page_title: 'BioScope | Examenoefenen', report_origin: 'question', question_id: 'havo-2025-t1-q04', question_number: 4, exam_level: 'havo', exam_year: 2025, exam_period: 1, context_label: 'Celbiologie', status: 'new', admin_note: '', created_at: new Date().toISOString(), updated_at: new Date().toISOString(), resolved_at: null }];",
  "  let authStateListener = null;",
    "  return {",
    "    auth: { getUser: async () => ({ data: { user }, error: null }), signOut: async () => { window.__signedOut = true; authStateListener?.('SIGNED_OUT', null); return { error: null }; }, signInWithPassword: async () => ({ error: null }), resetPasswordForEmail: async (email, options) => { window.__resetEmail = { email, ...options }; return { error: null }; }, updateUser: async ({ password }) => { window.__updatedPassword = password; return { data: { user }, error: null }; }, onAuthStateChange: callback => { authStateListener = callback; return { data: { subscription: { unsubscribe() { authStateListener = null; } } } }; }, mfa: { getAuthenticatorAssuranceLevel: async () => { const current = localStorage.getItem('mockAal') || (role === 'admin' ? 'aal2' : 'aal1'); const hasFactor = localStorage.getItem('mockVerifiedFactor') === '1' || role === 'adminchallenge' || role === 'admin'; const next = hasFactor ? 'aal2' : current; return { data: { currentLevel: current, nextLevel: next }, error: null }; }, listFactors: async () => ({ data: { totp: localStorage.getItem('mockVerifiedFactor') === '1' || role === 'adminchallenge' || role === 'admin' ? [{ id: 'mock-factor', status: 'verified' }] : [], phone: [] }, error: null }), enroll: async () => { const result = { data: { id: 'mock-new-factor', totp: { qr_code: 'data:image/svg+xml,%3Csvg%20xmlns=%22http://www.w3.org/2000/svg%22%20viewBox=%220%200%201%201%22/%3E', secret: 'MOCK-TOTP-SECRET' } }, error: null }; if (localStorage.getItem('mockDelayMfaEnrollment') === '1') return await new Promise(resolve => { window.__releaseMfaEnrollment = () => resolve(result); }); return result; }, challenge: async ({ factorId }) => ({ data: { id: 'mock-challenge-' + factorId }, error: null }), verify: async () => { localStorage.setItem('mockAal', 'aal2'); localStorage.setItem('mockVerifiedFactor', '1'); return { data: {}, error: null }; }, unenroll: async () => { localStorage.removeItem('mockVerifiedFactor'); return { data: {}, error: null }; } } },",
    "    from(table) { const rows = table === 'teacher_practice_sets' ? practiceSets : table === 'bioscope_problem_reports' ? problemReports : events; const query = { select() { return query; }, gte() { return query; }, order() { return query; }, limit() { return query; }, update(payload) { query.updatePayload = payload; return query; }, eq(column, value) { if (table === 'bioscope_problem_reports') { const forceNoMatch = window.__problemReportUpdateNoMatch === true; window.__problemReportUpdateNoMatch = false; const row = forceNoMatch ? null : problemReports.find(item => item.id === value); if (row) Object.assign(row, query.updatePayload); window.__problemReportUpdate = { column, value, payload: query.updatePayload, matchedRows: row ? 1 : 0 }; return Promise.resolve({ data: row ? [{ id: value }] : [], error: null }); } return Promise.resolve({ error: null }); }, then(resolve) { const result = () => ({ data: rows, error: null }); if (table === 'bioscope_problem_reports' && localStorage.getItem('mockDelayProblemReports') === '1') return new Promise(release => { window.__releaseProblemReports = () => release(result()); }).then(resolve); return Promise.resolve(result()).then(resolve); } }; return query; },",
    "    rpc(name) { if (name === 'get_teacher_practice_set_report') return Promise.resolve({ data: { set: { question_count: 12 }, participants: [{ answered_count: 4, scored_count: 3, ai_response_count: 2 }] }, error: null }); if (name === 'get_teacher_practice_set_conversation_report') return Promise.resolve({ data: [{ message_count: 2, unread_for_teacher_count: 1 }], error: null }); return Promise.resolve({ data: null, error: { message: 'Unexpected RPC ' + name } }); }",
    "  };",
    "}"
  ].join("\n");

  async function openRole(role, recovery = false, initialState = {}) {
    const context = await browser.newContext({ viewport: { width: 1365, height: 900 } });
    await context.addInitScript(({ value, state }) => { localStorage.setItem("mockRole", value); for (const [key, setting] of Object.entries(state)) localStorage.setItem(key, setting); }, { value: role, state: initialState });
    const page = await context.newPage();
    const githubUrls = [];
    page.on("pageerror", error => errors.push(role + ": " + error.message));
    await page.route("https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.121.0/+esm", route => route.fulfill({
      status: 200, contentType: "application/javascript",
      headers: { "Access-Control-Allow-Origin": "*" }, body: mockModule
    }));
    await page.route("https://api.github.com/repos/aadpors/biologie-in-ontwikkeling/**", async route => {
      const url = route.request().url();
      githubUrls.push(url);
      if (url.includes("/branches/")) {
        return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({
          commit: { sha: "current-release-sha" }
        }) });
      }
      if (url.includes("/actions/workflows/")) {
        return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({
          workflow_runs: [
            { id: 99, status: "completed", conclusion: "success", event: "push", head_branch: "main", head_sha: "stale-release-sha", updated_at: new Date().toISOString(), html_url: "https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/99" },
            { id: 101, status: "completed", conclusion: "success", event: "push", head_branch: "main", head_sha: "current-release-sha", updated_at: new Date().toISOString(), html_url: "https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/101" }
          ]
        }) });
      }
      if (url.includes("/actions/runs/99/artifacts")) {
        return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({
          artifacts: [{ id: 201, name: "examenverwerker-0.19.49-portable", expired: false, expires_at: "2027-01-15T00:00:00Z", archive_download_url: "https://api.github.com/repos/aadpors/biologie-in-ontwikkeling/actions/artifacts/201/zip" }]
        }) });
      }
      if (url.includes("/actions/runs/101/artifacts")) {
        return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({
          artifacts: [{ id: 202, name: "examenverwerker-1.0.1-portable", expired: false, expires_at: "2027-01-15T00:00:00Z", archive_download_url: "https://api.github.com/repos/aadpors/biologie-in-ontwikkeling/actions/artifacts/202/zip" }]
        }) });
      }
      return route.fulfill({ status: 404, contentType: "application/json", body: "{}" });
    });
    await page.route("**/ai-exam-bundles/cloudflare-ai-review-ledger.json", async route => {
      const ledger = JSON.parse(fs.readFileSync("ai-exam-bundles/cloudflare-ai-review-ledger.json", "utf8"));
      // Keep this dashboard fixture independent of real Cloudflare review history.
      // The repository ledger grows over time, so preserve one deterministic test trace.
      for (const entry of Object.values(ledger.questions || {})) {
        if (entry?.syllabus && typeof entry.syllabus === "object") {
          delete entry.syllabus.selectionTrace;
        }
      }
      const questionId = Object.keys(ledger.questions || {})[0] || "havo-2022-t1-q01";
      const existing = ledger.questions?.[questionId] || {};
      ledger.questions = ledger.questions || {};
      ledger.questions[questionId] = {
        ...existing,
        syllabus: {
          ...(existing.syllabus || {}),
          selectionTrace: {
            longlist: [
              { rank: 1, specification_ref: "P3.2, specificatie 1", endterm_code: "P3", concept_code: "P3.2 Duurzame ontwikkeling", retrieval_score: 9, matched_terms: ["duurzaam"] },
              { rank: 2, specification_ref: "M2.3, specificatie 1", endterm_code: "M2", concept_code: "M2.3 Assimilatie", retrieval_score: 5, matched_terms: ["assimilatie"] }
            ],
            primaryShortlist: [
              { specification_ref: "P3.2, specificatie 1", rationale: "De vraag vraagt om beoordeling van de invloed van duurzame voedselproductie." },
              { specification_ref: "M2.3, specificatie 1", rationale: "Dit alternatief past bij de genoemde celstofwisseling maar verklaart de punten minder goed." }
            ],
            primaryFinal: {
              endterm_code: "P3", endterm_label: "P3 · Interactie in ecosystemen",
              concept_code: "P3.2 Duurzame ontwikkeling", specification_ref: "P3.2, specificatie 1",
              mastery_level: "beargumenteren", mastery_verb: "Beoordelen"
            },
            independentShortlist: [
              { specification_ref: "P3.2, specificatie 1", probability: 0.94 },
              { specification_ref: "M2.3, specificatie 1", probability: 0.06 }
            ],
            independentFinal: {
              endterm_code: "P3", endterm_label: "P3 · Interactie in ecosystemen",
              concept_code: "P3.2 Duurzame ontwikkeling", specification_ref: "P3.2, specificatie 1",
              mastery_level: "beargumenteren", mastery_verb: "Beoordelen"
            },
            comparison: {
              finalAgreement: true, primaryFinalInLonglist: true, primaryFinalLonglistRank: 1,
              primaryFinalLonglistScore: 9, independentFinalInLonglist: true,
              independentFinalLonglistRank: 1, primaryFinalInIndependentShortlist: true,
              independentFinalInPrimaryShortlist: true,
              shortlistOverlap: ["P3.2, specificatie 1", "M2.3, specificatie 1"]
            }
          }
        }
      };
      return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(ledger) });
    });
    const target = recovery ? "http://127.0.0.1:8000/beheer/#access_token=mock&type=recovery" : "http://127.0.0.1:8000/beheer/";
    await page.goto(target, { waitUntil: "networkidle" });
    return { context, page, githubUrls };
  }

  try {
    const admin = await openRole("admin");
    await admin.page.locator("#admin-view").waitFor({ state: "visible" });
    await admin.page.getByText("Examenverwerker 1.0.1").waitFor();
    assert.equal(await admin.page.locator("#package-version").innerText(), "Examenverwerker 1.0.1");
    await admin.page.getByText("BioScope in cijfers").waitFor();
    const currentDataset = JSON.parse(fs.readFileSync("exam-data/bioscope-examenoefenen.json", "utf8"));
    await admin.page.waitForFunction(
      expected => document.querySelector("#exam-count").textContent === String(expected),
      currentDataset.totals.examCount
    );
    assert.equal((await admin.page.locator("#question-count").innerText()).replaceAll(".", ""), String(currentDataset.totals.questionCount));
    assert.equal(await admin.page.locator("#views-30").innerText(), "2");
    assert.equal(await admin.page.locator("#interaction-count").innerText(), "1");
    assert.equal(await admin.page.locator("#daily-chart .bar-col").count(), 30);
    const aiManifest = JSON.parse(fs.readFileSync("ai-exam-bundles/manifest.json", "utf8"));
    const binasProgress = JSON.parse(fs.readFileSync("ai-exam-bundles/binas-review-progress.json", "utf8"));
    const reviewLedger = JSON.parse(fs.readFileSync("ai-exam-bundles/cloudflare-ai-review-ledger.json", "utf8"));
    const aiUsage = JSON.parse(fs.readFileSync("ai-exam-bundles/cloudflare-ai-usage.json", "utf8"));
    const expectedControlRequired = Object.values(reviewLedger.questions || {}).flatMap(entry => Object.values(entry || {})).filter(lane => lane?.status === "control_required").length;
    assert.equal(await admin.page.locator("#ai-bundle-complete").innerText(), aiManifest.totals.complete.toLocaleString("nl-NL"));
    assert.equal(await admin.page.locator("#ai-bundle-approved").innerText(), aiManifest.totals.approved.toLocaleString("nl-NL"));
    assert.equal((await admin.page.locator("#binas-hints-drafted").innerText()).replaceAll(".", ""), String(Object.values(binasProgress.questions).filter(item => item.hintsStatus === "drafted" || item.hintsStatus === "machine_drafted").length));
    assert.equal(await admin.page.locator("#ai-control-required").innerText(), expectedControlRequired.toLocaleString("nl-NL"));
    assert.equal(await admin.page.locator("#ai-calls-today").innerText(), aiUsage.calls.toLocaleString("nl-NL"));
    assert.equal(await admin.page.locator("#ai-attempts-today").innerText(), aiUsage.requestAttempts.toLocaleString("nl-NL"));
    assert.equal(await admin.page.locator("#ai-neurons-reserved").innerText(), aiUsage.estimatedNeuronsReserved.toLocaleString("nl-NL"));
    assert.match(await admin.page.locator("#ai-evaluation-status").innerText(), /Nog niet uitgevoerd/);
    await admin.page.waitForFunction(() => document.querySelector("#syllabus-trace-count").textContent === "1");
    assert.equal(await admin.page.locator("#syllabus-trace-agreement").innerText(), "1");
    assert.equal(await admin.page.locator("#syllabus-trace-differences").innerText(), "0");
    assert.equal(await admin.page.locator("#syllabus-trace-misses").innerText(), "0");
    assert.match(await admin.page.locator("#syllabus-trace-list").textContent(), /P3\.2, specificatie 1/);
    assert.match(await admin.page.locator("#syllabus-trace-list").textContent(), /M2\.3, specificatie 1/);
    assert.equal(await admin.page.locator("#export-syllabus-traces").isEnabled(), true);
    const [traceDownload] = await Promise.all([
      admin.page.waitForEvent("download"),
      admin.page.locator("#export-syllabus-traces").click()
    ]);
    assert.equal(traceDownload.suggestedFilename(), "bioscope-syllabus-2028-selectievergelijkingen.json");
    await admin.page.waitForFunction(() => document.querySelector("#practice-set-count").textContent === "1");
    // A report query already in flight must not restore private inbox content after logout.
    const delayedReports = await openRole("admin", false, { mockDelayProblemReports: "1" });
    await delayedReports.page.locator("#admin-view").waitFor({ state: "visible" });
    await delayedReports.page.waitForFunction(() => typeof window.__releaseProblemReports === "function");
    await delayedReports.page.locator("#signout-button").click();
    await delayedReports.page.locator("#login-view").waitFor({ state: "visible" });
    assert.equal(await delayedReports.page.locator("#problem-reports-list").innerText(), "",
      "Uitloggen moet de meldingsinhoud direct uit de DOM verwijderen.");
    await delayedReports.page.evaluate(() => window.__releaseProblemReports());
    await delayedReports.page.waitForTimeout(100);
    assert.equal(await delayedReports.page.locator("#problem-reports-list").innerText(), "",
      "Een laat antwoord van Supabase mag de gewiste meldingen niet opnieuw tonen.");
    await delayedReports.context.close();

    // A pending TOTP enrollment must not restore its QR code or secret after logout.
    const delayedMfa = await openRole("adminaal1", false, { mockDelayMfaEnrollment: "1" });
    await delayedMfa.page.locator("#admin-view").waitFor({ state: "visible" });
    await delayedMfa.page.locator("#problem-report-mfa-enroll-start").click();
    await delayedMfa.page.waitForFunction(() => typeof window.__releaseMfaEnrollment === "function");
    await delayedMfa.page.locator("#signout-button").click();
    await delayedMfa.page.locator("#login-view").waitFor({ state: "visible" });
    assert.equal(await delayedMfa.page.locator("#problem-report-mfa-secret").innerText(), "",
      "Uitloggen moet het tijdelijke TOTP-geheim uit de DOM wissen.");
    await delayedMfa.page.evaluate(() => window.__releaseMfaEnrollment());
    await delayedMfa.page.waitForTimeout(100);
    assert.equal(await delayedMfa.page.locator("#problem-report-mfa-secret").innerText(), "",
      "Een late MFA-enrollmentrespons mag het TOTP-geheim niet terugplaatsen.");
    assert.equal(await delayedMfa.page.locator("#problem-report-mfa-enroll-setup").isVisible(), false);
    await delayedMfa.context.close();

    // Reports are separately gated by a verified second factor, even for an admin.
    const aal1Admin = await openRole("adminaal1");
    await aal1Admin.page.locator("#admin-view").waitFor({ state: "visible" });
    await aal1Admin.page.locator("#problem-report-mfa-gate").waitFor({ state: "visible" });
    assert.equal(await aal1Admin.page.locator("#problem-reports-content").isVisible(), false);
    await aal1Admin.page.locator("#problem-report-mfa-enroll-start").click();
    await aal1Admin.page.locator("#problem-report-mfa-enroll-setup").waitFor({ state: "visible" });
    assert.match(await aal1Admin.page.locator("#problem-report-mfa-secret").innerText(), /MOCK-TOTP-SECRET/);
    await aal1Admin.page.locator("#problem-report-mfa-enroll-code").fill("123456");
    await aal1Admin.page.locator("#problem-report-mfa-enroll-verify").click();
    await aal1Admin.page.locator("#problem-reports-list .problem-report-card").waitFor({ state: "visible" });
    assert.equal(await aal1Admin.page.locator("#problem-report-mfa-gate").isVisible(), false);
    await aal1Admin.context.close();

    const existingMfaAdmin = await openRole("adminchallenge");
    await existingMfaAdmin.page.locator("#admin-view").waitFor({ state: "visible" });
    await existingMfaAdmin.page.locator("#problem-report-mfa-challenge").waitFor({ state: "visible" });
    assert.equal(await existingMfaAdmin.page.locator("#problem-reports-content").isVisible(), false);
    await existingMfaAdmin.page.locator("#problem-report-mfa-challenge-code").fill("123456");
    await existingMfaAdmin.page.locator("#problem-report-mfa-challenge-verify").click();
    await existingMfaAdmin.page.locator("#problem-reports-list .problem-report-card").waitFor({ state: "visible" });
    assert.equal(await existingMfaAdmin.page.locator("#problem-report-mfa-gate").isVisible(), false);
    await existingMfaAdmin.context.close();


    assert.equal(await admin.page.locator("#practice-learner-count").innerText(), "1");
    assert.equal(await admin.page.locator("#practice-first-attempt-count").innerText(), "3");
    assert.equal(await admin.page.locator("#practice-ai-count").innerText(), "2");
    assert.equal(await admin.page.locator("#practice-conversation-count").innerText(), "1");
    assert.equal(await admin.page.locator("#practice-unread-count").innerText(), "1");
    assert.equal(await admin.page.locator(".practice-card h4").innerText(), "Biologie toets");
    assert.match(await admin.page.locator("#practice-dashboard-message").innerText(), /alleen aantallen/i);

    await admin.page.locator("#problem-reports-list .problem-report-card").waitFor({ state: "visible" });
    assert.equal(await admin.page.locator("#problem-report-total").innerText(), "1");
    assert.match(await admin.page.locator("#problem-reports-list").innerText(), /De antwoordindicatie lijkt niet aan te sluiten/);
    assert.match(await admin.page.locator("#problem-reports-list").innerText(), /havo-2025-t1-q04/);
    await admin.page.locator("#problem-reports-list select").selectOption("in_progress");
    await admin.page.locator("#problem-reports-list textarea").fill("Antwoordindicatie wordt nagekeken.");
    await admin.page.locator("#problem-reports-list button").click();
    assert.equal(await admin.page.evaluate(() => window.__problemReportUpdate?.payload?.status), "in_progress");
    assert.equal(await admin.page.evaluate(() => window.__problemReportUpdate?.payload?.admin_note), "Antwoordindicatie wordt nagekeken.");
    assert.equal(await admin.page.evaluate(() => window.__problemReportUpdate?.matchedRows), 1,
      "Beheer moet een door de database bevestigde update ontvangen.");
    assert.match(await admin.page.locator("#problem-reports-message").innerText(), /Melding bijgewerkt/i,
      "Een door de database bevestigde update moet als succes worden weergegeven.");
    await admin.page.screenshot({ path: "artifacts/admin-dashboard-desktop.png", fullPage: true });

    await admin.page.evaluate(() => { window.__problemReportUpdateNoMatch = true; });
    await admin.page.locator("#problem-reports-list textarea").fill("Controle op een verouderde sessie.");
    await admin.page.locator("#problem-reports-list button").click();
    assert.equal(await admin.page.evaluate(() => window.__problemReportUpdate?.matchedRows), 0);
    assert.match(await admin.page.locator("#problem-reports-message").innerText(),
      /niet door de database bevestigd/i,
      "Een update van nul rijen mag niet als succes worden getoond.");

    assert.equal(await admin.page.locator("#ingest-panel").count(), 0, "De tweede exameninvoerroute moet verwijderd zijn");
    assert.equal(await admin.page.locator('input[type="file"]').count(), 0, "De beheerpagina mag geen examenbestanden uploaden");
    assert.equal(await admin.page.getByText(/ChatGPT-verwerkingspakket/i).count(), 0, "Het dubbele ChatGPT-verwerkingspakket mag niet aanwezig zijn");
    assert.match(await admin.page.locator("#admin-view").innerText(), /enige verwerkingsroute/);
    assert.equal(await admin.page.locator("#package-link").getAttribute("href"), "https://api.github.com/repos/aadpors/biologie-in-ontwikkeling/actions/artifacts/202/zip", "Downloadknop moet rechtstreeks naar het ZIP-artifact verwijzen");
    assert.ok(admin.githubUrls.some(url => url.endsWith("/branches/main")),
      "Beheerpagina moet de actuele main-branchhead controleren, niet de oude 0.21-branch.");
    assert.ok(admin.githubUrls.some(url => url.includes("/actions/workflows/examenverwerker-019.yml/runs") && url.includes("branch=main")),
      "Beheerpagina moet uitsluitend workflowruns van main beoordelen.");
    // Password reset must return to this page and expose a working password-update form.
    const resetUser = await openRole("signedout");
    await resetUser.page.locator("#email").fill("admin@example.test");
    await resetUser.page.locator("#reset-button").click();
    assert.deepEqual(await resetUser.page.evaluate(() => window.__resetEmail), {
      email: "admin@example.test",
      redirectTo: "http://127.0.0.1:8000/beheer/"
    }, "Herstelmail moet naar de huidige beheerpagina terugkeren");

    const recovery = await openRole("signedout", true);
    await recovery.page.locator("#recovery-view").waitFor({ state: "visible" });
    await recovery.page.locator("#new-password").fill("BioScope!Test123");
    await recovery.page.locator("#confirm-password").fill("BioScope!Test124");
    await recovery.page.locator("#recovery-form button[type=submit]").click();
    assert.match(await recovery.page.locator("#message").innerText(), /komen niet overeen/);
    assert.equal(await recovery.page.evaluate(() => window.__updatedPassword), undefined,
      "Een niet-bevestigd wachtwoord mag niet worden opgeslagen");
    await recovery.page.locator("#confirm-password").fill("BioScope!Test123");
    await recovery.page.locator("#recovery-form button[type=submit]").click();
    await recovery.page.locator("#login-view").waitFor({ state: "visible" });
    assert.match(await recovery.page.locator("#message").innerText(), /Wachtwoord bijgewerkt/);
    assert.equal(await recovery.page.evaluate(() => window.__updatedPassword), "BioScope!Test123");
    assert.equal(await recovery.page.evaluate(() => window.__signedOut), true,
      "Na wachtwoordwijziging moet de herstelsessie worden beëindigd");

    await admin.page.goto("http://127.0.0.1:8000/beheer-7f4d9b2c/", { waitUntil: "networkidle" });
    await admin.page.waitForURL("**/beheer/");
    assert.match(admin.page.url(), /\/beheer\/$/, "Oude beheerroute moet naar de beveiligde beheeromgeving verwijzen");

    const normal = await openRole("user");
    await normal.page.locator("#denied-view").waitFor({ state: "visible" });
    assert.equal(await normal.page.locator("#admin-view").isVisible(), false, "Gewone gebruiker mag het dashboard niet zien");

    const anonymous = await openRole("anonymous");
    await anonymous.page.locator("#denied-view").waitFor({ state: "visible" });
    assert.equal(await anonymous.page.locator("#admin-view").isVisible(), false, "Anonieme sessie mag het dashboard niet zien");

    assert.deepEqual(errors, [], "JavaScript-fouten: " + errors.join(" | "));
    console.log(JSON.stringify({
      result: "PASS",
      checks: [
        "admin login and role gate",
        "password reset redirect and recovery form",
        "latest portable package discovery",
        "published exam dataset statistics",
        "30-day pageview chart",
        "AI source, BiNaS hint and model review status dashboard",
        "teacher practice-set, AI-response and unread conversation dashboard",
        "report inbox TOTP enrollment and existing-factor challenge",
        "no upload, inventory or ChatGPT processing route",
        "legacy route redirects",
        "regular user denied",
        "anonymous user denied"
      ],
      pageErrors: errors
    }, null, 2));
    await admin.context.close(); await normal.context.close(); await anonymous.context.close();
    await resetUser.context.close(); await recovery.context.close();
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exit(1); });
