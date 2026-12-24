const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs");

(async () => {
  fs.mkdirSync("artifacts", { recursive: true });
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  try {
    const home = "http://127.0.0.1:8000/preview/practice-set-conversations/";
    await page.goto(home, { waitUntil: "domcontentloaded" });
    assert.equal(await page.evaluate(() => localStorage.getItem("bioscope-local-preview")), "1",
      "De previewstartpagina moet expliciet de lokale mock activeren.");

    await page.locator('a[data-role="learner"][href*="examenoefenen.html"]').click();
    await page.locator("#practiceSetIntro").waitFor({ state: "visible", timeout: 30000 });
    const question = page.locator('#contextStage [data-question-id="havo-2023-t1-q23"]');
    await question.waitFor({ state: "visible", timeout: 30000 });
    const askTeacher = question.locator(".teacher-question-conversation a");
    await askTeacher.waitFor({ state: "visible" });
    assert.match(await askTeacher.innerText(), /Vraag stellen aan docent/);
    await askTeacher.click();
    await page.waitForFunction(() => {
      const content = document.querySelector("#thread-content");
      const error = document.querySelector("#thread-error");
      return Boolean((content && !content.hidden) || (error && !error.hidden));
    }, null, { timeout: 30000 });
    if (await page.locator("#thread-error").isVisible()) {
      throw new Error("Lokale leerlinggesprek-preview: " + await page.locator("#thread-error-message").innerText());
    }
    assert.ok(await page.locator("#thread-source .thread-source-card").count() >= 2,
      "Het gesprek moet contextfragmenten en de bijbehorende examenvraag tonen.");
    await page.locator("#thread-message").fill("Ik begrijp deze examenvraag nog niet. Kun je uitleggen waar ik op moet letten?");
    await page.locator("#thread-send").click();
    await page.locator("#thread-send-status").getByText("Bericht verzonden.").waitFor();
    assert.match(await page.locator("#thread-send-status").innerText(), /e-mail/,
      "De demo moet expliciet laten zien dat er geen echte e-mail wordt verstuurd.");

    await page.goto(home, { waitUntil: "domcontentloaded" });
    await page.locator('a[data-role="teacher"][href*="toetsen.html"]').click();
    await page.locator("#teacher-view").waitFor({ state: "visible", timeout: 30000 });
    const reportLink = page.locator("#my-sets .practice-set-row a").filter({ hasText: "Rapportage" }).first();
    await reportLink.waitFor({ state: "visible" });
    await reportLink.click();
    await page.locator("#report-content").waitFor({ state: "visible", timeout: 30000 });
    assert.match(await page.locator("#report-participant-rows").innerText(), /PREVIEW1234/);
    const conversationLink = page.locator("#report-participant-rows .report-conversation-link").first();
    await conversationLink.waitFor({ state: "visible" });
    await conversationLink.click();
    await page.waitForFunction(() => {
      const content = document.querySelector("#thread-content");
      const error = document.querySelector("#thread-error");
      return Boolean((content && !content.hidden) || (error && !error.hidden));
    }, null, { timeout: 30000 });
    if (await page.locator("#thread-error").isVisible()) {
      throw new Error("Lokale docentgesprek-preview: " + await page.locator("#thread-error-message").innerText());
    }
    assert.equal(await page.locator("#thread-cv-section").isVisible(), true,
      "De docentweergave moet het correctievoorschrift tonen.");
    assert.equal(await page.locator("#thread-learner-answer-section").isVisible(), true,
      "De docentweergave moet het opgeslagen leerlingantwoord tonen.");
    assert.equal(await page.locator("#thread-messages .thread-message").count(), 1);
    await page.locator("#thread-message").fill("Kijk nog eens naar de informatie in de context.");
    await page.locator("#thread-send").click();
    await page.locator("#thread-send-status").getByText("Bericht verzonden.").waitFor();

    await page.goto(home, { waitUntil: "domcontentloaded" });
    await page.locator('a[data-role="learner"][href*="oefenset-gesprek.html"]').click();
    await page.locator("#thread-content").waitFor({ state: "visible", timeout: 30000 });
    assert.equal(await page.locator("#thread-messages .thread-message").count(), 2,
      "De leerling moet het antwoord van de docent en het eigen eerdere bericht kunnen teruglezen.");
    assert.match(await page.locator("#thread-messages").innerText(), /Kijk nog eens naar de informatie in de context/);
    assert.equal(await page.locator("#thread-cv-section").isVisible(), false,
      "De leerlingweergave mag het correctievoorschrift niet tonen.");
    await page.screenshot({ path: "artifacts/practice-set-local-preview.png", fullPage: true });

    assert.deepEqual(errors, [], "JavaScript-fouten: " + errors.join(" | "));
    console.log(JSON.stringify({ result: "PASS", checks: [
      "local mock switch",
      "learner question navigation",
      "context and exam fragment rendering",
      "learner message and notification boundary",
      "teacher report and question link",
      "teacher CV and stored learner answer",
      "teacher reply",
      "learner unread conversation view",
      "learner cannot see CV"
    ], pageErrors: errors }, null, 2));
  } finally {
    await context.close();
    await browser.close();
  }
})().catch(error => { console.error(error); process.exit(1); });
