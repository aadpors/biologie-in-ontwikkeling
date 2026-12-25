const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs");

const SET_ID = "c2f6d5aa-1b7a-4f82-9a2c-7f6d31f4e805";
const HOME = "http://127.0.0.1:8000/preview/practice-set-conversations/";

async function openHome(page, role) {
  await page.goto(HOME, { waitUntil: "domcontentloaded" });
  await page.locator(`a[data-role="${role}"][href*="${role === "learner" ? "examenoefenen.html" : "toetsen.html"}"]`).click();
}
async function openLearnerSet(page) {
  await openHome(page, "learner");
  await page.locator("#practiceSetIntro").waitFor({ state: "visible", timeout: 30000 });
  await page.locator('#contextStage [data-question-id="havo-2021-t1-q01"]').waitFor({ state: "visible", timeout: 30000 });
}
async function openChatFromQuestion(page, questionId, expectedTitle) {
  const question = page.locator(`#contextStage [data-question-id="${questionId}"]`);
  await question.waitFor({ state: "visible" });
  const link = question.locator(".teacher-question-conversation a");
  await link.waitFor({ state: "visible" });
  await question.scrollIntoViewIfNeeded();
  const scrollBefore = await page.evaluate(() => window.scrollY);
  await link.click();
  await page.locator("#practiceSetChatWidget").waitFor({ state: "visible", timeout: 30000 });
  const chat = page.frameLocator("#practiceSetChatFrame");
  await chat.locator("#thread-content").waitFor({ state: "visible", timeout: 30000 });
  assert.equal(await chat.locator("#thread-title").innerText(), expectedTitle);
  assert.equal(page.url().includes("examenoefenen.html"), true, "Het openen van de chat mag de leerling niet naar een aparte pagina navigeren.");
  assert.equal(await page.evaluate(() => window.scrollY), scrollBefore,
    "Het openen van het chatvenster mag de scrollpositie van de examenvraag niet veranderen.");
  return chat;
}
async function sendChatMessage(chat, message) {
  await chat.locator("#thread-message").fill(message);
  await chat.locator("#thread-send").click();
  await chat.locator("#thread-send-status").getByText("Bericht verzonden.").waitFor({ timeout: 30000 });
  assert.match(await chat.locator("#thread-send-status").innerText(), /e-mail/,
    "De demo moet expliciet aangeven dat er geen echte e-mail wordt verstuurd.");
}
async function openTeacherReport(page) {
  await openHome(page, "teacher");
  await page.locator("#teacher-view").waitFor({ state: "visible", timeout: 30000 });
  const reportLink = page.locator("#my-sets .practice-set-row a").filter({ hasText: "Rapportage" }).first();
  await reportLink.waitFor({ state: "visible" });
  await reportLink.click();
  await page.locator("#report-content").waitFor({ state: "visible", timeout: 30000 });
}

(async () => {
  fs.mkdirSync("artifacts", { recursive: true });
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  try {
    await page.goto(HOME, { waitUntil: "domcontentloaded" });
    assert.equal(await page.evaluate(() => localStorage.getItem("bioscope-local-preview")), "1",
      "De previewstartpagina moet expliciet de lokale mock activeren.");

    // Leerling: volledige eerste contextgroep met zeven examenvragen.
    await openLearnerSet(page);
    let snapshot = await page.evaluate(() => window.BioScopeExam.snapshot());
    assert.equal(snapshot.filteredGroups, 2, "De gedeelde oefenset moet precies twee contextgroepen bevatten.");
    assert.equal(snapshot.filteredQuestions, 12, "De gedeelde oefenset moet alle twaalf vragen bevatten.");
    assert.match(await page.locator("#contextStage .context-group-heading h2").innerText(), /Pas op voor tekenbeten/);
    assert.equal(await page.locator("#contextStage .question-item").count(), 7,
      "De eerste contextgroep moet alle zeven bijbehorende examenvragen tonen.");

    // Het chatvenster blijft op de leerlingpagina en is gebonden aan vraag 3.
    const learnerChatQ3 = await openChatFromQuestion(page, "havo-2021-t1-q03", "Vraag 3 · gesprek");
    assert.ok(await learnerChatQ3.locator("#thread-source .thread-source-card").count() >= 2,
      "Het gesprek bij vraag 3 moet de bijbehorende contextfragmenten en examenvraag tonen.");
    await sendChatMessage(learnerChatQ3, "Bij vraag 3 begrijp ik niet waarom de huidlaag belangrijk is.");
    await page.locator("#practiceSetChatMinimize").click();
    assert.equal(await page.locator("#practiceSetChatWidget").evaluate(element => element.classList.contains("is-minimized")), true,
      "Het chatvenster moet geminimaliseerd kunnen worden.");
    await page.locator("#practiceSetChatMinimize").click();
    assert.equal(await page.locator("#practiceSetChatWidget").evaluate(element => element.classList.contains("is-minimized")), false,
      "Het geminimaliseerde gesprek moet weer geopend kunnen worden.");
    await page.locator("#practiceSetChatClose").click();
    assert.equal(await page.locator("#practiceSetChatWidget").isVisible(), false);

    // Leerling: tweede volledige contextgroep met vijf examenvragen.
    await openLearnerSet(page);
    await page.locator("#nextContext").click();
    await page.waitForFunction(() => window.BioScopeExam?.snapshot().currentIndex === 1, null, { timeout: 30000 });
    assert.match(await page.locator("#contextStage .context-group-heading h2").innerText(), /Groenten telen op Mars/);
    assert.equal(await page.locator("#contextStage .question-item").count(), 5,
      "De tweede contextgroep moet alle vijf bijbehorende examenvragen tonen.");
    const learnerChatQ10 = await openChatFromQuestion(page, "havo-2021-t1-q10", "Vraag 10 · gesprek");
    assert.ok(await learnerChatQ10.locator("#thread-source .thread-source-card").count() >= 2,
      "Het gesprek bij vraag 10 moet de eigen contextfragmenten en examenvraag tonen.");
    await sendChatMessage(learnerChatQ10, "Bij vraag 10 weet ik niet hoe ik de stoffen moet vergelijken.");
    await page.locator("#practiceSetChatClose").click();

    // Docent: de rapportage moet twee verschillende vraaggebonden gesprekken tonen.
    await openTeacherReport(page);
    assert.match(await page.locator("#report-meta").innerText(), /12 vragen/);
    assert.match(await page.locator("#report-participant-rows").innerText(), /PREVIEW1234/);
    const reportConversationLinks = page.locator("#report-participant-rows .report-conversation-link");
    assert.equal(await reportConversationLinks.count(), 2,
      "De docentrapportage moet twee aparte gesprekken tonen, één bij vraag 3 en één bij vraag 10.");
    const q3ReportLink = page.locator('#report-participant-rows .report-conversation-link[title*="Vraag 3"]');
    const q10ReportLink = page.locator('#report-participant-rows .report-conversation-link[title*="Vraag 10"]');
    await q3ReportLink.waitFor({ state: "visible" });
    await q3ReportLink.click();

    await page.locator("#thread-content").waitFor({ state: "visible", timeout: 30000 });
    assert.equal(await page.locator("#thread-title").innerText(), "Vraag 3 · gesprek");
    assert.equal(await page.locator("#thread-cv-section").isVisible(), true,
      "De docentweergave moet het correctievoorschrift tonen.");
    assert.equal(await page.locator("#thread-learner-answer-section").isVisible(), true,
      "De docentweergave moet het opgeslagen leerlingantwoord tonen.");
    assert.match(await page.locator("#thread-learner-answer").innerText(), /Gekozen antwoord: B/);
    assert.equal(await page.locator("#thread-messages .thread-message").count(), 1);
    await page.locator("#thread-message").fill("Kijk bij vraag 3 naar de bouw en functie van de huidlaag.");
    await page.locator("#thread-send").click();
    await page.locator("#thread-send-status").getByText("Bericht verzonden.").waitFor();

    // Tweede docentgesprek: mag geen berichten uit het gesprek over vraag 3 bevatten.
    await page.goBack();
    await page.locator("#report-content").waitFor({ state: "visible", timeout: 30000 });
    await q10ReportLink.click();
    await page.locator("#thread-content").waitFor({ state: "visible", timeout: 30000 });
    assert.equal(await page.locator("#thread-title").innerText(), "Vraag 10 · gesprek");
    assert.equal(await page.locator("#thread-messages .thread-message").count(), 1,
      "Het gesprek bij vraag 10 mag geen berichten uit het gesprek bij vraag 3 bevatten.");
    assert.equal(await page.locator("#thread-learner-answer").innerText(), "Gekozen antwoord: D");
    await page.locator("#thread-message").fill("Vergelijk bij vraag 10 welke elementen in DNA en aminozuren voorkomen.");
    await page.locator("#thread-send").click();
    await page.locator("#thread-send-status").getByText("Bericht verzonden.").waitFor();

    // Leerling ontvangt de twee docentreacties in de juiste afzonderlijke gesprekken.
    await openLearnerSet(page);
    await page.locator("#nextContext").click();
    await page.waitForFunction(() => window.BioScopeExam?.snapshot().currentIndex === 1, null, { timeout: 30000 });
    const learnerReplyQ10 = await openChatFromQuestion(page, "havo-2021-t1-q10", "Vraag 10 · gesprek");
    assert.equal(await learnerReplyQ10.locator("#thread-messages .thread-message").count(), 2);
    assert.match(await learnerReplyQ10.locator("#thread-messages").innerText(), /Vergelijk bij vraag 10/);
    assert.equal(await learnerReplyQ10.locator("#thread-cv-section").isVisible(), false,
      "De leerling mag het correctievoorschrift niet zien.");
    await page.locator("#practiceSetChatClose").click();

    await openLearnerSet(page);
    const learnerReplyQ3 = await openChatFromQuestion(page, "havo-2021-t1-q03", "Vraag 3 · gesprek");
    assert.equal(await learnerReplyQ3.locator("#thread-messages .thread-message").count(), 2);
    assert.match(await learnerReplyQ3.locator("#thread-messages").innerText(), /Kijk bij vraag 3/);
    assert.doesNotMatch(await learnerReplyQ3.locator("#thread-messages").innerText(), /Vergelijk bij vraag 10/,
      "Berichten uit de twee examenvragen mogen niet door elkaar lopen.");
    assert.equal(await learnerReplyQ3.locator("#thread-cv-section").isVisible(), false,
      "De leerling mag het correctievoorschrift bij vraag 3 niet zien.");
    await page.screenshot({ path: "artifacts/practice-set-local-preview.png", fullPage: true });

    assert.deepEqual(errors, [], "JavaScript-fouten: " + errors.join(" | "));
    console.log(JSON.stringify({ result: "PASS", checks: [
      "local mock switch",
      "two complete context groups and all 12 exam questions",
      "all seven questions in Pas op voor tekenbeten!",
      "all five questions in Groenten telen op Mars",
      "question-linked floating chat without page navigation or scroll jump",
      "chat minimize, restore and close",
      "question 3 context fragments, learner message and teacher reply",
      "question 10 context fragments, learner message and teacher reply",
      "two separate conversations in the teacher report",
      "teacher CV and stored learner answers",
      "no message leakage between question conversations",
      "learner cannot see the CV"
    ], pageErrors: errors }, null, 2));
  } finally {
    await context.close();
    await browser.close();
  }
})().catch(error => { console.error(error); process.exit(1); });
