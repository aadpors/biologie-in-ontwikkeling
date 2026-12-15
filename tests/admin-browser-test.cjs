const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs");

(async () => {
  fs.mkdirSync("artifacts", { recursive: true });
  const browser = await chromium.launch({ headless: true });
  const errors = [];
  const mockModule = `
    export function createClient() {
      const role = localStorage.getItem("mockRole") || "admin";
      const user = { id: "mock-user", email: role === "admin" ? "admin@example.test" : role === "anonymous" ? null : "user@example.test", app_metadata: role === "admin" ? { role: "admin" } : {}, is_anonymous: role === "anonymous" };
      return {
        auth: {
          getUser: async () => ({ data: { user }, error: null }),
          signOut: async () => ({ error: null }),
          signInWithPassword: async () => ({ error: null }),
          resetPasswordForEmail: async () => ({ error: null }),
          onAuthStateChange: () => ({ data: { subscription: { unsubscribe() {} } } })
        },
        from(table) {
          const rows = table === "exam_ingest_jobs" ? [{
            id: "job-1", original_filename: "havo-2026-tv1.pdf", status: "review_required",
            stage: "inventory_complete", progress: 100, message: "Inventarisatie afgerond",
            detected_metadata: { level: "havo", year: 2026, period: 1 }, created_at: "2026-12-14T10:00:00Z"
          }] : [{ level: "info", stage: "inventory", message: "Bestand ontvangen", created_at: "2026-12-14T10:01:00Z" }];
          const query = {
            select() { return query; }, order() { return query; }, limit() { return query; }, eq() { return query; },
            then(resolve) { return Promise.resolve({ data: rows, error: null }).then(resolve); }
          };
          return query;
        }
      };
    }
  `;
  async function openRole(role) {
    const context = await browser.newContext({ viewport: { width: 1365, height: 900 } });
    await context.addInitScript(value => localStorage.setItem("mockRole", value), role);
    const page = await context.newPage();
    page.on("pageerror", e => errors.push(role + ": " + e.message));
    await page.route("https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.120.0/+esm", route => route.fulfill({
      status: 200, contentType: "application/javascript",
      headers: { "Access-Control-Allow-Origin": "*" }, body: mockModule
    }));
    await page.goto("http://127.0.0.1:8000/beheer/", { waitUntil: "networkidle" });
    return { context, page };
  }
  try {
    const admin = await openRole("admin");
    await admin.page.locator("#admin-view").waitFor({ state: "visible" });
    await admin.page.locator("#ingest-panel").waitFor({ state: "visible" });
    await admin.page.locator("#job-rows tr").first().waitFor();
    assert.match(await admin.page.locator("#job-summary").innerText(), /1 uploads/);
    assert.match(await admin.page.locator("#job-rows").innerText(), /havo-2026-tv1.pdf/);
    assert.match(await admin.page.locator("#job-rows").innerText(), /Controle nodig/);
    await admin.page.getByRole("button", { name: "Logboek" }).click();
    assert.match(await admin.page.locator("#event-rows").innerText(), /Bestand ontvangen/);
    assert.match(await admin.page.locator("#admin-view").innerText(), /Portable Windows-pakket/);
    await admin.page.screenshot({ path: "artifacts/admin-dashboard-desktop.png", fullPage: true });
    const normal = await openRole("user");
    await normal.page.locator("#denied-view").waitFor({ state: "visible" });
    assert.equal(await normal.page.locator("#ingest-panel").isVisible(), false, "Gewone gebruiker mag de uploadinventaris niet zien");
    const anonymous = await openRole("anonymous");
    await anonymous.page.locator("#denied-view").waitFor({ state: "visible" });
    assert.equal(await anonymous.page.locator("#ingest-panel").isVisible(), false, "Anonieme sessie mag de uploadinventaris niet zien");
    assert.deepEqual(errors, [], "JavaScript-fouten: " + errors.join(" | "));
    console.log(JSON.stringify({ result: "PASS", checks: ["admin dashboard", "job list", "event log", "regular user denied", "anonymous user denied"], pageErrors: errors }, null, 2));
    await admin.context.close(); await normal.context.close(); await anonymous.context.close();
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exit(1); });
