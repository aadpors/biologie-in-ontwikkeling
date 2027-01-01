const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs");

(async () => {
  fs.mkdirSync("artifacts", { recursive: true });
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1365, height: 900 } });
  const mockModule = [
    "export function createClient() {",
    "  return { functions: { invoke(name, options) { window.__problemReportWrites = window.__problemReportWrites || []; window.__problemReportWrites.push({ name, body: options.body }); return Promise.resolve({ data: { ok: true }, error: null }); } } };",
    "}"
  ].join("\n");
  const errors = [];
  await page.addInitScript(() => {
    let nextId = 0;
    const widgets = new Map();
    window.turnstile = {
      render(container, options) {
        const id = ++nextId;
        widgets.set(id, options);
        container.textContent = "Testweergave: botcontrole gesimuleerd (geen echte controle).";
        container.style.cssText = "font:11px/1.4 Arial,sans-serif;color:#66736b;padding:8px 0;";
        window.__turnstileOptions = { sitekey: options.sitekey, action: options.action };
        queueMicrotask(() => options.callback("test-turnstile-token-" + id));
        return id;
      },
      reset(id) {
        const options = widgets.get(id);
        window.__turnstileResets = (window.__turnstileResets || 0) + 1;
        if (options) queueMicrotask(() => options.callback("test-turnstile-token-" + id + "-r" + window.__turnstileResets));
      }
    };
  });
  page.on("pageerror", error => errors.push(error.message));
  try {
    await page.route("https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.120.0/+esm", route => route.fulfill({
      status: 200, contentType: "application/javascript",
      headers: { "Access-Control-Allow-Origin": "*" }, body: mockModule
    }));
    await page.goto("http://127.0.0.1:8000/tests/fixtures/problem-reports.html?oefenen=private-access-code", { waitUntil: "networkidle" });
    const stylesheetHref = await page.locator('link[href*="problem-reports.css"]').getAttribute("href");
    assert.match(stylesheetHref, /\/assets\/css\/problem-reports\.css$/);
    await page.evaluate(() => {
      const unrelated = document.createElement("article");
      unrelated.className = "question-item";
      unrelated.dataset.questionId = "practice-set-custom-question";
      document.body.append(unrelated);
    });
    assert.equal(await page.locator(".bs-problem-question-trigger").count(), 1,
      "Alleen officiële havo/vwo-examenvragen krijgen een vraagmeldknop.");

    await page.getByRole("button", { name: "Meld een probleem", exact: true }).click();
    assert.equal(await page.locator(".bs-problem-dialog").isVisible(), true);
    assert.equal(await page.locator(".bs-problem-dialog").getAttribute("id"), "bs-problem-dialog");
    assert.equal(await page.getByRole("button", { name: "Meld een probleem", exact: true }).getAttribute("aria-controls"), "bs-problem-dialog",
      "De paginameldknop moet het dialoogvenster zelf besturen.");
    assert.equal(await page.evaluate(() => document.activeElement?.id), "bs-problem-category",
      "Bij openen moet de focus op de verplichte categoriekeuze staan.");
    assert.equal(await page.locator(".bs-problem-dialog").getAttribute("aria-describedby"),
      "bs-problem-intro bs-problem-context");
    assert.equal(await page.locator("#bs-problem-context").count(), 1);
    assert.match(await page.locator(".bs-problem-helper").innerText(),
      /geen namen of andere persoonsgegevens.*alleen BioScope-beheerders/i,
      "De privacywaarschuwing en beperkte inzage moeten zichtbaar zijn.");
    await page.waitForFunction(() => window.__turnstileOptions?.action === "problem_report");
    assert.equal(await page.evaluate(() => window.__turnstileOptions.sitekey), "1x00000000000000000000AA");
    assert.equal(await page.locator("#bs-problem-category").inputValue(), "");
    await page.locator("#bs-problem-description").fill("De bronlink opent niet wanneer ik erop klik.");
    await page.waitForFunction(() => !document.querySelector(".bs-problem-submit").disabled);
    await page.locator(".bs-problem-submit").click();
    assert.match(await page.locator(".bs-problem-status").innerText(), /kies eerst een categorie/i);
    assert.equal(await page.evaluate(() => window.__problemReportWrites?.length || 0), 0);
    await page.locator("#bs-problem-category").selectOption("technical_issue");
    assert.equal(await page.locator(".bs-problem-status").innerText(), "",
      "De ontbrekende-categorie-fout moet verdwijnen zodra de categorie is gekozen.");
    await page.locator("#bs-problem-description").fill("De bronlink opent niet wanneer ik erop klik.");
    await page.waitForFunction(() => !document.querySelector(".bs-problem-submit").disabled);
    await page.screenshot({ path: "artifacts/problem-report-page-form.png", fullPage: true });
    await page.locator(".bs-problem-submit").click();
    await page.waitForFunction(() => window.__problemReportWrites?.length === 1);
    const pageReport = await page.evaluate(() => window.__problemReportWrites[0]);
    assert.equal(pageReport.name, "bioscope-submit-problem-report");
    assert.equal(pageReport.body.report_origin, "page");
    assert.equal(pageReport.body.page_key, "other");
    assert.equal(pageReport.body.page_path, "/tests/fixtures/problem-reports.html");
    assert.equal(pageReport.body.turnstileToken, "test-turnstile-token-1");
    assert.equal(Object.hasOwn(pageReport.body, "access_code"), false);
    assert.equal(Object.hasOwn(pageReport.body, "user_id"), false);
    assert.equal(Object.hasOwn(pageReport.body, "learner_answer"), false);
    assert.ok(await page.evaluate(() => window.__turnstileResets >= 1), "Na verzending moet het Turnstile-token worden gereset.");
    assert.equal(await page.locator(".bs-problem-submit").isDisabled(), true, "Een verzonden melding mag niet dubbel worden verstuurd.");
    const resetsBeforeEscape = await page.evaluate(() => window.__turnstileResets || 0);
    await page.keyboard.press("Escape");
    assert.equal(await page.locator(".bs-problem-dialog").isVisible(), false, "Escape moet het meldvenster sluiten.");
    assert.ok(await page.evaluate(() => window.__turnstileResets || 0) > resetsBeforeEscape,
      "Sluiten met Escape moet de Turnstile-token resetten.");
    await page.locator(".bs-problem-question-trigger").click();
    assert.equal(await page.locator("#bs-problem-category").inputValue(), "",
      "Na form.reset() moet de melder opnieuw een categorie kiezen.");
    await page.waitForFunction(() => !document.querySelector(".bs-problem-submit").disabled);
    assert.match(await page.locator(".bs-problem-context").innerText(), /vraag 4/i);
    assert.equal(await page.locator(".bs-problem-question-trigger").getAttribute("aria-controls"), "bs-problem-dialog",
      "De vraagmeldknop moet naar hetzelfde dialoogvenster verwijzen.");
    await page.locator("#bs-problem-category").selectOption("content_error");
    await page.locator("#bs-problem-description").fill("De bronverwijzing bij deze examenvraag ontbreekt.");
    await page.screenshot({ path: "artifacts/problem-report-question-form.png", fullPage: true });
    await page.locator(".bs-problem-submit").click();
    await page.waitForFunction(() => window.__problemReportWrites?.length === 2);
    const questionReport = await page.evaluate(() => window.__problemReportWrites[1].body);
    assert.equal(questionReport.report_origin, "question");
    assert.equal(questionReport.question_id, "havo-2025-t1-q04");
    assert.equal(questionReport.question_number, 4);
    assert.equal(questionReport.exam_level, "havo");
    assert.equal(questionReport.exam_year, 2025);
    assert.equal(questionReport.exam_period, 1);
    assert.equal(questionReport.context_label, "Celbiologie · Stofwisseling");
    assert.equal(questionReport.page_path, "/tests/fixtures/problem-reports.html");
    assert.ok(questionReport.turnstileToken.startsWith("test-turnstile-token-"));
    await page.setViewportSize({ width: 390, height: 844 });
    const dimensions = await page.evaluate(() => ({
      width: document.documentElement.scrollWidth,
      viewport: window.innerWidth,
      dialogWidth: document.querySelector(".bs-problem-dialog").getBoundingClientRect().width
    }));
    assert.ok(dimensions.width <= dimensions.viewport, "Mobiel: geen horizontale pagina-overflow");
    assert.ok(dimensions.dialogWidth <= dimensions.viewport, "Mobiel: meldvenster past binnen viewport");
    assert.deepEqual(errors, [], "JavaScript-fouten: " + errors.join(" | "));
    console.log(JSON.stringify({ result: "PASS", checks: [
      "page-level reporting and dialog",
      "mandatory category selection",
      "Escape closes dialog and resets Turnstile token",
      "question-level reporting only for official exam IDs",
      "question-level reporting and exam metadata",
      "Turnstile widget action and one-use token reset",
      "URL query/access-code exclusion",
      "no learner identity or answer fields",
      "mobile dialog fit",
      "no JavaScript page errors"
    ], pageErrors: errors }, null, 2));
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exit(1); });
