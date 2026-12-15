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
      const jobs = [{
        id: "job-1", original_filename: "havo-2026-tv1.pdf", storage_path: "job-1/source.pdf", file_size_bytes: 100,
        status: "review_required", stage: "inventory_complete", progress: 100, message: "Inventarisatie afgerond",
        detected_metadata: { level: "havo", year: 2026, period: 1, inventoryPath: "job-1/inventory.json" }, created_at: "2026-12-14T10:00:00Z"
      }];
      const events = [{ level: "info", stage: "inventory", message: "Bestand ontvangen", created_at: "2026-12-14T10:01:00Z" }];
      return {
        auth: {
          getUser: async () => ({ data: { user }, error: null }),
          signOut: async () => ({ error: null }),
          signInWithPassword: async () => ({ error: null }),
          resetPasswordForEmail: async () => ({ error: null }),
          onAuthStateChange: () => ({ data: { subscription: { unsubscribe() {} } } })
        },
        storage: { from() { return { upload: async () => ({ error: null }), remove: async () => ({ error: null }), download: async path => ({ data: path.endsWith("inventory.json") ? new Blob([JSON.stringify({ files: [{ filename: "havo-2026-tv1-o.pdf", documentType: "opgaven", storagePath: "job-1/source.pdf", level: "havo", year: 2026, period: 1, pageCount: 4 }] })]) : new Blob(["pdf"]), error: null }) }; } },
        functions: { invoke: async () => ({ data: { ok: true }, error: null }) },
        from(table) {
          const rows = table === "exam_ingest_jobs" ? jobs : events;
          let operation = "select", payload = null;
          const query = {
            select() { operation = "select"; return query; }, order() { return query; }, limit() { return query; }, eq() { return query; },
            insert(value) { operation = "insert"; payload = value; if (table === "exam_ingest_jobs") rows.push(value); return query; },
            update(value) { operation = "update"; payload = value; return query; },
            delete() { operation = "delete"; return query; },
            then(resolve) {
              let data = rows;
              if (operation === "insert") data = payload;
              if (operation === "update" || operation === "delete") data = null;
              return Promise.resolve({ data, error: null }).then(resolve);
            }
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
    await page.route("https://cdn.jsdelivr.net/npm/jszip@3.10.1/+esm", route => route.fulfill({
      status: 200, contentType: "application/javascript",
      headers: { "Access-Control-Allow-Origin": "*" },
      body: 'export default class JSZip { file() {} async generateAsync() { return new Blob(["zip"]); } }'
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
    assert.equal(await admin.page.locator("#files").count(), 1, "Beheerder moet PDF/ZIP-upload kunnen starten");
    assert.equal(await admin.page.locator("#inventory").isVisible(), true, "Inventarisatieknop moet zichtbaar zijn voor beheerder");
    assert.equal(await admin.page.locator("#export-chatgpt").isVisible(), true, "Verwerkingspakket moet beschikbaar zijn voor beheerder");
    await admin.page.locator("#files").setInputFiles({ name: "vwo-2026-tv1-o.pdf", mimeType: "application/pdf", buffer: Buffer.from("%PDF-test") });
    await admin.page.getByRole("button", { name: "Upload geselecteerde bestanden" }).click();
    await admin.page.waitForFunction(() => document.querySelector("#job-summary").textContent.includes("2 uploads"));
    assert.match(await admin.page.locator("#upload-message").innerText(), /veilig opgeslagen/);
    await admin.page.getByRole("button", { name: "Inventariseer", exact: true }).last().click();
    await admin.page.waitForFunction(() => document.querySelector("#selection-note").textContent.includes("1 geslaagd"));
    await admin.page.getByRole("button", { name: "Download ChatGPT-verwerkingspakket" }).click();
    await admin.page.waitForFunction(() => document.querySelector("#upload-message").textContent.includes("Verwerkingspakket gemaakt"));
    await admin.page.getByRole("button", { name: "Logboek" }).first().click();
    assert.match(await admin.page.locator("#event-rows").innerText(), /Bestand ontvangen/);
    assert.match(await admin.page.locator("#admin-view").innerText(), /Portable Windows-pakket/);
    await admin.page.screenshot({ path: "artifacts/admin-dashboard-desktop.png", fullPage: true });
    await admin.page.goto("http://127.0.0.1:8000/beheer-7f4d9b2c/", { waitUntil: "networkidle" });
    await admin.page.waitForURL("**/beheer/");
    assert.match(admin.page.url(), /\/beheer\/$/, "Oude beheerroute moet naar de beveiligde beheeromgeving verwijzen");
    const normal = await openRole("user");
    await normal.page.locator("#denied-view").waitFor({ state: "visible" });
    assert.equal(await normal.page.locator("#ingest-panel").isVisible(), false, "Gewone gebruiker mag de uploadinventaris niet zien");
    const anonymous = await openRole("anonymous");
    await anonymous.page.locator("#denied-view").waitFor({ state: "visible" });
    assert.equal(await anonymous.page.locator("#ingest-panel").isVisible(), false, "Anonieme sessie mag de uploadinventaris niet zien");
    assert.deepEqual(errors, [], "JavaScript-fouten: " + errors.join(" | "));
    console.log(JSON.stringify({ result: "PASS", checks: ["admin dashboard", "job list", "secure PDF/ZIP upload", "inventory action", "ChatGPT package export", "event log", "legacy route redirects to secure admin", "regular user denied", "anonymous user denied"], pageErrors: errors }, null, 2));
    await admin.context.close(); await normal.context.close(); await anonymous.context.close();
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exit(1); });
