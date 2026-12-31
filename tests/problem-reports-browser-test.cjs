const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs");

(async () => {
  fs.mkdirSync("artifacts", { recursive: true });
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1365, height: 900 } });
  const mockModule = [
    "export function createClient() {",
    "  return { from(table) { return { insert(payload) { window.__problemReportWrites = window.__problemReportWrites || []; window.__problemReportWrites.push({ table, payload }); return Promise.resolve({ error: null }); } }; } };",
    "}"
  ].join("\n");
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  try {
    await page.route("https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.120.0/+esm", route => route.fulfill({
      status: 200, contentType: "application/javascript",
      headers: { "Access-Control-Allow-Origin": "*" }, body: mockModule
    }));
    await page.goto("http://127.0.0.1:8000/tests/fixtures/problem-reports.html?oefenen=private-access-code", { waitUntil: "networkidle" });
    const stylesheetHref = await page.locator('link[href*="problem-reports.css"]').getAttribute("href");
    assert.match(stylesheetHref, /\/assets\/css\/problem-reports\.css$/);
    await page.getByRole("button", { name: "Meld een probleem", exact: true }).click();
    assert.equal(await page.locator(".bs-problem-dialog").isVisible(), true);
    await page.locator("#bs-problem-category").selectOption("technical_issue");
    await page.locator("#bs-problem-description").fill("De bronlink opent niet wanneer ik erop klik.");
    await page.locator(".bs-problem-submit").click();
    await page.waitForFunction(() => window.__problemReportWrites?.length === 1);
    const pageReport = await page.evaluate(() => window.__problemReportWrites[0]);
    assert.equal(pageReport.table, "bioscope_problem_reports");
    assert.equal(pageReport.payload.report_origin, "page");
    assert.equal(pageReport.payload.page_key, "other");
    assert.equal(pageReport.payload.page_path, "/tests/fixtures/problem-reports.html");
    assert.equal(Object.hasOwn(pageReport.payload, "access_code"), false);
    assert.equal(Object.hasOwn(pageReport.payload, "user_id"), false);
    assert.equal(Object.hasOwn(pageReport.payload, "learner_answer"), false);
    await page.screenshot({ path: "artifacts/problem-report-page-form.png", fullPage: true });

    await page.locator(".bs-problem-close").click();
    await page.locator(".bs-problem-question-trigger").click();
    assert.match(await page.locator(".bs-problem-context").innerText(), /vraag 4/i);
    await page.locator("#bs-problem-category").selectOption("content_error");
    await page.locator("#bs-problem-description").fill("De bronverwijzing bij deze examenvraag ontbreekt.");
    await page.locator(".bs-problem-submit").click();
    await page.waitForFunction(() => window.__problemReportWrites?.length === 2);
    const questionReport = await page.evaluate(() => window.__problemReportWrites[1].payload);
    assert.equal(questionReport.report_origin, "question");
    assert.equal(questionReport.question_id, "havo-2025-t1-q04");
    assert.equal(questionReport.question_number, 4);
    assert.equal(questionReport.exam_level, "havo");
    assert.equal(questionReport.exam_year, 2025);
    assert.equal(questionReport.exam_period, 1);
    assert.equal(questionReport.context_label, "Celbiologie · Stofwisseling");
    assert.equal(questionReport.page_path, "/tests/fixtures/problem-reports.html");
    await page.screenshot({ path: "artifacts/problem-report-question-form.png", fullPage: true });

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
      "question-level reporting and exam metadata",
      "URL query/access-code exclusion",
      "no learner identity or answer fields",
      "mobile dialog fit",
      "no JavaScript page errors"
    ], pageErrors: errors }, null, 2));
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exit(1); });
