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
    "  const user = { id: 'mock-user', email: role === 'admin' ? 'admin@example.test' : role === 'anonymous' ? null : 'user@example.test', app_metadata: role === 'admin' ? { role: 'admin' } : {}, is_anonymous: role === 'anonymous' };",
    "  const events = [",
    "    { event_type: 'page_view', page_key: 'home', created_at: new Date().toISOString() },",
    "    { event_type: 'page_view', page_key: 'practice', created_at: new Date().toISOString() },",
    "    { event_type: 'module_open', page_key: 'home', created_at: new Date().toISOString() }",
    "  ];",
    "  return {",
    "    auth: { getUser: async () => ({ data: { user }, error: null }), signOut: async () => ({ error: null }), signInWithPassword: async () => ({ error: null }), resetPasswordForEmail: async () => ({ error: null }), onAuthStateChange: () => ({ data: { subscription: { unsubscribe() {} } } }) },",
    "    from() { const query = { select() { return query; }, gte() { return query; }, order() { return query; }, limit() { return query; }, then(resolve) { return Promise.resolve({ data: events, error: null }).then(resolve); } }; return query; }",
    "  };",
    "}"
  ].join("\n");

  async function openRole(role) {
    const context = await browser.newContext({ viewport: { width: 1365, height: 900 } });
    await context.addInitScript(value => localStorage.setItem("mockRole", value), role);
    const page = await context.newPage();
    page.on("pageerror", error => errors.push(role + ": " + error.message));
    await page.route("https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.120.0/+esm", route => route.fulfill({
      status: 200, contentType: "application/javascript",
      headers: { "Access-Control-Allow-Origin": "*" }, body: mockModule
    }));
    await page.route("https://api.github.com/repos/aadpors/biologie-in-ontwikkeling/actions/**", async route => {
      const url = route.request().url();
      if (url.includes("/actions/workflows/")) {
        return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({
          workflow_runs: [{ id: 101, status: "completed", conclusion: "success", head_branch: "main", updated_at: new Date().toISOString(), html_url: "https://github.com/aadpors/biologie-in-ontwikkeling/actions/runs/101" }]
        }) });
      }
      if (url.includes("/actions/runs/101/artifacts")) {
        return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({
          artifacts: [{ name: "examenverwerker-0.19.48-portable", expired: false, expires_at: "2027-01-15T00:00:00Z" }]
        }) });
      }
      return route.fulfill({ status: 404, contentType: "application/json", body: "{}" });
    });
    await page.goto("http://127.0.0.1:8000/beheer/", { waitUntil: "networkidle" });
    return { context, page };
  }

  try {
    const admin = await openRole("admin");
    await admin.page.locator("#admin-view").waitFor({ state: "visible" });
    await admin.page.getByText("Examenverwerker 0.19.48").waitFor();
    await admin.page.getByText("BioScope in cijfers").waitFor();
    await admin.page.waitForFunction(() => document.querySelector("#exam-count").textContent === "16");
    assert.equal(await admin.page.locator("#question-count").innerText(), "691");
    assert.equal(await admin.page.locator("#views-30").innerText(), "2");
    assert.equal(await admin.page.locator("#interaction-count").innerText(), "1");
    assert.equal(await admin.page.locator("#daily-chart .bar-col").count(), 30);
    assert.equal(await admin.page.locator("#ingest-panel").count(), 0, "De tweede exameninvoerroute moet verwijderd zijn");
    assert.equal(await admin.page.locator('input[type="file"]').count(), 0, "De beheerpagina mag geen examenbestanden uploaden");
    assert.equal(await admin.page.getByText(/ChatGPT-verwerkingspakket/i).count(), 0, "Het dubbele ChatGPT-verwerkingspakket mag niet aanwezig zijn");
    assert.match(await admin.page.locator("#admin-view").innerText(), /enige verwerkingsroute/);
    assert.match(await admin.page.locator("#package-link").getAttribute("href"), /actions\/runs\/101/);
    await admin.page.screenshot({ path: "artifacts/admin-dashboard-desktop.png", fullPage: true });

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
        "latest portable package discovery",
        "published exam dataset statistics",
        "30-day pageview chart",
        "no upload, inventory or ChatGPT processing route",
        "legacy route redirects",
        "regular user denied",
        "anonymous user denied"
      ],
      pageErrors: errors
    }, null, 2));
    await admin.context.close(); await normal.context.close(); await anonymous.context.close();
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exit(1); });
