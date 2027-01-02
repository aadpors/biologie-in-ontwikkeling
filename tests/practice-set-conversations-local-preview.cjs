const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs");

const previewLauncher = fs.readFileSync("preview/practice-set-conversations/Start-BioScope-Preview.ps1", "utf8");
assert.match(previewLauncher, /--inprivate/, "De Windows-starter moet Microsoft Edge InPrivate ondersteunen.");
assert.match(previewLauncher, /--incognito/, "De Windows-starter moet Google Chrome Incognito ondersteunen.");
assert.match(previewLauncher, /--private-window/, "De Windows-starter moet Firefox Privénavigatie ondersteunen.");
assert.match(previewLauncher, /UrlAssociations\\http\\UserChoice/, "De Windows-starter moet de standaardbrowser herkennen.");
assert.match(previewLauncher, /Start-Process -FilePath \$browser\.Path -ArgumentList/, "De preview moet met de private-mode-optie worden gestart.");
assert.doesNotMatch(previewLauncher, /Start-Process \$url/, "De preview mag niet ongemerkt in een normale browser sessie openen.");

const SET_ID = "c2f6d5aa-1b7a-4f82-9a2c-7f6d31f4e805";
const HOME = "http://127.0.0.1:8000/preview/practice-set-conversations/";
const BASE = "http://127.0.0.1:8000/";
const diagnosticPageErrors = [];
const diagnosticConsoleErrors = [];

async function openHome(page, role) {
  await page.goto(HOME, { waitUntil: "domcontentloaded" });
  await page.locator(`a[data-role="${role}"][href*="${role === "learner" ? "examenoefenen.html" : "toetsen.html"}"]`).click();
}
async function openLearnerSet(page) {
  // Keep the first conversation-list RPC pending long enough to inspect the
  // very first question render, before any asynchronous status refresh runs.
  await page.addInitScript(() => { window.__bioscopeDelayConversationSync = true; });
  await openHome(page, "learner");
  try {
    await page.waitForFunction(() => document.body.classList.contains("practice-set-mode"), null, { timeout: 30000 });
    await page.locator("#practiceSetIntro").waitFor({ state: "visible", timeout: 30000 });
    await page.locator('#contextStage [data-question-id="havo-2021-t1-q01"]').waitFor({ state: "visible", timeout: 30000 });
    const firstRender = await page.locator("#contextStage [data-teacher-chat-slot]").evaluateAll(slots => ({
      slots: slots.length,
      buttons: slots.filter(slot => slot.querySelector("button.teacher-chat-icon-button")).length,
      empty: slots.filter(slot => !slot.querySelector("button.teacher-chat-icon-button")).length
    }));
    assert.ok(firstRender.slots > 0, "De preview moet vraaggebonden chatplaatsen renderen.");
    assert.equal(firstRender.empty, 0,
      "Alle toegestane vraaggebonden chatknoppen moeten in de eerste vraagrender bestaan, vóór de conversation-RPC terugkomt: " + JSON.stringify(firstRender));
    await page.waitForFunction(() =>
      Number(window.__bioscopeConversationSyncStarted || 0) > 0 &&
      Number(window.__bioscopeConversationSyncCompleted || 0) >= Number(window.__bioscopeConversationSyncStarted || 0),
    null, { timeout: 10000 });
  } catch (error) {
    const diagnostic = await page.evaluate(() => ({
      url: location.href,
      localPreview: localStorage.getItem("bioscope-local-preview"),
      previewRole: sessionStorage.getItem("bioscope-preview-role"),
      bodyClasses: document.body.className,
      practiceSetIntroHidden: document.querySelector("#practiceSetIntro")?.hidden,
      practiceSetStatus: document.querySelector("#practiceSetStatus")?.innerText || "",
      gateMessage: document.querySelector("#practiceSetGateMessage")?.innerText || "",
      learnerStatus: document.querySelector("#learnerStatus")?.innerText || "",
      filterCount: document.querySelector("#filterCount")?.innerText || "",
      snapshot: window.BioScopeExam?.snapshot?.() || null,
      contextHtml: document.querySelector("#contextStage")?.innerText?.slice(0, 1000) || ""
    }));
    diagnostic.pageErrors = diagnosticPageErrors;
    diagnostic.consoleErrors = diagnosticConsoleErrors;
    throw new Error("Preview leerlingomgeving werd niet geactiveerd: " + JSON.stringify(diagnostic) + " · " + error.message);
  }
}
async function openChatFromQuestion(page, questionId, expectedQuestionLabel) {
  const question = page.locator(`#contextStage [data-question-id="${questionId}"]`);
  await question.waitFor({ state: "visible" });
  const link = question.locator(".teacher-question-conversation button.teacher-chat-icon-button");
  await link.waitFor({ state: "visible" });
  assert.match(await link.getAttribute("aria-label"), /vraag|gesprek/i,
    "Het chaticoontje moet een toegankelijke naam hebben.");
  assert.equal(await link.locator("svg").count(), 1, "De vraag moet een duidelijk chatpictogram tonen.");
  const answerPanelPlacement = await link.evaluate(element => ({
    insideAnswerPanel: Boolean(element.closest(".answer-panel")),
    ancestors: (() => { const items=[]; for(let node=element;node&&items.length<9;node=node.parentElement) items.push({tag:node.tagName,className:node.className}); return items; })()
  }));
  assert.equal(answerPanelPlacement.insideAnswerPanel, true,
    "Het chatpictogram moet binnen het antwoordkader staan, naast de kop van het antwoordveld: " + JSON.stringify(answerPanelPlacement));
  // Let the browser scroll every relevant ancestor, including nested
  // overflow containers. Do not assume the document window owns this element.
  await link.evaluate(element => {
    element.scrollIntoView({ block: "center", inline: "nearest", behavior: "instant" });
  });
  await page.evaluate(() => new Promise(resolve =>
    requestAnimationFrame(() => requestAnimationFrame(resolve))
  ));
  await page.waitForTimeout(120);
  const positionedTrigger = await link.boundingBox();
  const targetTriggerVisible = await link.evaluate(element => {
    const rect = element.getBoundingClientRect();
    if (rect.top < 0 || rect.bottom > window.innerHeight) return false;
    for (let node = element.parentElement; node && node !== document.body; node = node.parentElement) {
      const style = getComputedStyle(node);
      const scrollableY = /^(auto|scroll|overlay)$/.test(style.overflowY) &&
        node.scrollHeight > node.clientHeight + 1;
      if (!scrollableY) continue;
      const bounds = node.getBoundingClientRect();
      const clipTop = bounds.top + node.clientTop;
      const clipBottom = clipTop + node.clientHeight;
      if (rect.top < clipTop - 1 || rect.bottom > clipBottom + 1) return false;
    }
    return true;
  });
  assert.equal(targetTriggerVisible, true,
    "De aangeklikte chatknop moet vóór de nulmeting volledig in beeld staan.");
  const scrollDiagnostics = await link.evaluate(element => {
    const ancestors = [];
    for (let node = element; node; node = node.parentElement) {
      const style = getComputedStyle(node);
      ancestors.push({
        tag: node.tagName,
        id: node.id || "",
        className: typeof node.className === "string" ? node.className : "",
        overflowY: style.overflowY,
        position: style.position,
        height: node.clientHeight,
        scrollHeight: node.scrollHeight,
        scrollTop: node.scrollTop
      });
    }
    const root = document.scrollingElement;
    return {
      windowY: window.scrollY,
      rootTag: root?.tagName,
      rootHeight: root?.clientHeight,
      rootScrollHeight: root?.scrollHeight,
      rootScrollTop: root?.scrollTop,
      htmlOverflowY: getComputedStyle(document.documentElement).overflowY,
      bodyOverflowY: getComputedStyle(document.body).overflowY,
      ancestors
    };
  });
  assert.ok(positionedTrigger && positionedTrigger.y >= 0 &&
    positionedTrigger.y + positionedTrigger.height <= page.viewportSize().height,
  "De chatknop moet vóór de nulmeting volledig in beeld staan: " + JSON.stringify({
    positionedTrigger,
    viewport: page.viewportSize(),
    scrollDiagnostics
  }));
  const readScrollSnapshot = () => link.evaluate(element => {
    const ancestors = [];
    for (let node = element; node; node = node.parentElement) {
      const style = getComputedStyle(node);
      const isDocumentScroller = node === document.scrollingElement;
      const isElementScroller = node.scrollHeight > node.clientHeight + 1 &&
        /(auto|scroll)/.test(style.overflowY);
      if (isDocumentScroller || isElementScroller) {
        ancestors.push({
          id: node.id || "",
          className: typeof node.className === "string" ? node.className : "",
          top: node.scrollTop,
          left: node.scrollLeft
        });
      }
    }
    const widget = document.querySelector("#practiceSetChatWidget");
    const widgetStyle = widget ? getComputedStyle(widget) : null;
    const widgetRect = widget?.getBoundingClientRect();
    const main = document.querySelector("main");
    const contextStage = document.querySelector("#contextStage");
    return {
      windowX: window.scrollX,
      windowY: window.scrollY,
      documentHeight: document.scrollingElement?.scrollHeight || null,
      bodyHeight: document.body.getBoundingClientRect().height,
      mainHeight: main?.getBoundingClientRect().height || null,
      contextStageHeight: contextStage?.getBoundingClientRect().height || null,
      viewportHeight: window.innerHeight,
      widget: widget && widgetStyle ? {
        hidden: widget.hidden,
        display: widgetStyle.display,
        position: widgetStyle.position,
        height: widgetStyle.height,
        top: widgetRect?.top ?? null,
        bottom: widgetRect?.bottom ?? null,
        offsetParent: widget.offsetParent?.tagName || null,
        offsetTop: widget.offsetTop
      } : null,
      ancestors
    };
  });
  const scrollBefore = await readScrollSnapshot();
  const scrollMilestones = [];
  const captureScroll = async name => {
    scrollMilestones.push({ name, snapshot: await readScrollSnapshot() });
  };
  const conversationSyncCountBefore = await page.evaluate(() =>
    Number(window.__bioscopeConversationSyncStarted || 0)
  );
  await link.click();
  await captureScroll("immediately-after-click");
  await page.locator("#practiceSetChatWidget").waitFor({ state: "visible", timeout: 30000 });
  const overlayPlacement = await page.locator("#practiceSetChatWidget").evaluate(element => ({
    parent: element.parentElement?.tagName || null,
    insideMain: Boolean(element.closest("main"))
  }));
  assert.deepEqual(overlayPlacement, { parent: "BODY", insideMain: false },
    "De vaste chatoverlay moet buiten het layout-grid van de examenpagina staan.");
  await captureScroll("widget-visible");
  await page.waitForFunction(() => {
    const input = document.querySelector("#practiceSetChatInput");
    const root = document.querySelector("#practiceSetChatMessages");
    return Boolean(input && !input.disabled && root && root.querySelector(".practice-set-chat-empty, .practice-set-chat-message"));
  }, null, { timeout: 30000 });
  await captureScroll("chat-thread-loaded");
  await page.waitForFunction(previousCount =>
    Number(window.__bioscopeConversationSyncStarted || 0) > previousCount &&
    Number(window.__bioscopeConversationSyncCompleted || 0) >= Number(window.__bioscopeConversationSyncStarted || 0),
  conversationSyncCountBefore, { timeout: 10000 });
  const scrollAfterLoad = await readScrollSnapshot();
  scrollMilestones.push({ name: "conversation-sync-completed", snapshot: scrollAfterLoad });
  assert.match(await page.locator("#practiceSetChatWidgetTitle").innerText(), new RegExp(expectedQuestionLabel));
  assert.equal(page.url().includes("examenoefenen.html"), true, "Het openen van de chat mag de leerling niet naar een aparte pagina navigeren.");
  const scrollPosition = snapshot => ({
    windowX: snapshot.windowX,
    windowY: snapshot.windowY,
    viewportHeight: snapshot.viewportHeight,
    ancestors: snapshot.ancestors
  });
  assert.deepEqual(scrollPosition(scrollAfterLoad), scrollPosition(scrollBefore),
    "Het openen en laden van de chat mag de scrollpositie van de examenvraag niet veranderen: " +
    JSON.stringify({ scrollBefore, scrollMilestones }));
  assert.equal(await page.locator("#practiceSetChatBody iframe").count(), 0,
    "De chat moet rechtstreeks in de oefenpagina staan, niet in een iframe.");
  return page;
}
async function sendChatMessage(chat, message) {
  const input = chat.locator("#practiceSetChatInput");
  await input.fill(message);
  const before = await chat.locator("#practiceSetChatMessages .practice-set-chat-message").count();
  await input.press("Control+Enter");
  await chat.locator("#practiceSetChatStatus").getByText("Bericht verzonden.").waitFor({ timeout: 30000 });
  assert.equal(await chat.locator("#practiceSetChatMessages .practice-set-chat-message").count(), before + 1,
    "Ctrl+Enter moet het bericht versturen.");
  assert.equal(await chat.locator("#practiceSetChatStatus").innerText(), "Bericht verzonden.");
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
  const consoleErrors = [];
  page.on("pageerror", error => {
    errors.push("learner: " + error.message);
    diagnosticPageErrors.push(error.message);
  });
  page.on("console", message => {
    if (message.type() === "error") diagnosticConsoleErrors.push(message.text());
  });
  let liveTeacherPage = null;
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

    // Het chatvenster blijft op de leerlingpagina, toont alleen berichten en is gebonden aan vraag 3.
    const learnerChatQ3 = await openChatFromQuestion(page, "havo-2021-t1-q03", "Vraag 3");
    assert.equal(await learnerChatQ3.locator("#practiceSetChatComposeLabel").innerText(),
      "Typ hier je vraag voor je docent:");
    const q3Card = page.locator('#contextStage [data-question-id="havo-2021-t1-q03"]');
    assert.doesNotMatch(await q3Card.innerText(), /(?:Aanvulling )?correctievoorschrift \(PDF\)/i,
      "De oefenmodule mag geen link naar het correctievoorschrift of een aanvulling tonen.");

    // Enter blijft een regelafbreking; Ctrl+Enter verzendt.
    const q3Input = learnerChatQ3.locator("#practiceSetChatInput");
    await q3Input.fill("Bij vraag 3 begrijp ik niet waarom de huidlaag belangrijk is.");
    const beforePlainEnter = await learnerChatQ3.locator("#practiceSetChatMessages .practice-set-chat-message").count();
    await q3Input.press("End");
    await q3Input.press("Enter");
    await q3Input.type("Kun je dit uitleggen?");
    assert.equal(await learnerChatQ3.locator("#practiceSetChatMessages .practice-set-chat-message").count(), beforePlainEnter,
      "Een gewone Enter mag het bericht niet verzenden.");
    assert.match(await q3Input.inputValue(), /belangrijk is\.\nKun je dit uitleggen\?/,
      "Een gewone Enter moet een nieuwe regel invoegen.");
    await q3Input.press("Control+Enter");
    await learnerChatQ3.locator("#practiceSetChatStatus").getByText("Bericht verzonden.").waitFor({ timeout: 30000 });

    // Tweede browsercontextpagina: docent is gelijktijdig verbonden met hetzelfde gesprek.
    liveTeacherPage = await context.newPage();
    liveTeacherPage.on("pageerror", error => errors.push("teacher-live: " + error.message));
    await liveTeacherPage.addInitScript(() => sessionStorage.setItem("bioscope-preview-role", "teacher"));
    await liveTeacherPage.goto(HOME, { waitUntil: "domcontentloaded" });
    await liveTeacherPage.goto(BASE + "oefenset-gesprek.html?set=" + SET_ID + "&question=havo-2021-t1-q03", { waitUntil: "domcontentloaded" });
    await liveTeacherPage.locator("#thread-content").waitFor({ state: "visible", timeout: 30000 });
    assert.match(await liveTeacherPage.locator("#thread-compose").innerText(), /Ctrl \+ Enter om te verzenden/,
      "Ook de docent moet onder het invoerveld de sneltoets zien.");
    assert.equal(await liveTeacherPage.locator("#thread-messages .thread-message").count(), 1);
    // De leerlingchat blijft actief terwijl het venster is geminimaliseerd.
    await page.locator("#practiceSetChatMinimize").click();
    assert.equal(await page.locator("#practiceSetChatWidget").evaluate(element => element.classList.contains("is-minimized")), true);
    await liveTeacherPage.locator("#thread-message").fill("Ik geef je een aanwijzing over vraag 3.");
    await liveTeacherPage.locator("#thread-message").press("Control+Enter");
    await liveTeacherPage.locator("#thread-send-status").getByText("Bericht verzonden.").waitFor({ timeout: 30000 });
    const q3Toast = page.locator('#practiceSetChatToastList .practice-set-chat-toast[data-question-id="havo-2021-t1-q03"]');
    await q3Toast.waitFor({ state: "visible", timeout: 10000 });
    await q3Toast.locator(".practice-set-chat-toast-copy span").getByText(/Vraag 3/).waitFor();
    assert.equal(await page.locator("#practiceSetChatUnreadBadge").isVisible(), true,
      "Een nieuw bericht moet ook in de geminimaliseerde chat als ongelezen zichtbaar zijn.");
    await q3Toast.locator('button[data-chat-toast-action="open"]').click();
    assert.equal(await page.locator("#practiceSetChatWidget").evaluate(element => element.classList.contains("is-minimized")), false);
    await learnerChatQ3.locator("#practiceSetChatMessages").getByText("Ik geef je een aanwijzing over vraag 3.").waitFor({ timeout: 10000 });

    // Ook het leerlingantwoord moet onmiddellijk in de open docentchat verschijnen.
    await q3Input.fill("Dank je, ik begrijp de koppeling nu beter.");
    await q3Input.press("Control+Enter");
    await learnerChatQ3.locator("#practiceSetChatStatus").getByText("Bericht verzonden.").waitFor({ timeout: 30000 });
    await liveTeacherPage.locator("#thread-messages").getByText("Dank je, ik begrijp de koppeling nu beter.").waitFor({ timeout: 10000 });
    assert.equal(await liveTeacherPage.locator("#thread-messages .thread-message").count(), 3,
      "Beide kanten moeten nieuwe berichten direct via het live kanaal ontvangen.");

    await page.locator("#practiceSetChatMinimize").click();
    assert.equal(await page.locator("#practiceSetChatWidget").evaluate(element => element.classList.contains("is-minimized")), true,
      "Het chatvenster moet geminimaliseerd kunnen worden.");
    await page.locator("#practiceSetChatMinimize").click();
    assert.equal(await page.locator("#practiceSetChatWidget").evaluate(element => element.classList.contains("is-minimized")), false,
      "Het geminimaliseerde gesprek moet weer geopend kunnen worden.");
    await page.locator("#practiceSetChatClose").click();
    assert.equal(await page.locator("#practiceSetChatWidget").isVisible(), false);
    await liveTeacherPage.close();
    liveTeacherPage = null;

    // Leerling: tweede volledige contextgroep met vijf examenvragen.
    await openLearnerSet(page);
    await page.locator("#nextContext").click();
    await page.waitForFunction(() => window.BioScopeExam?.snapshot().currentIndex === 1, null, { timeout: 30000 });
    assert.match(await page.locator("#contextStage .context-group-heading h2").innerText(), /Groenten telen op Mars/);
    assert.equal(await page.locator("#contextStage .question-item").count(), 5,
      "De tweede contextgroep moet alle vijf bijbehorende examenvragen tonen.");
    const learnerChatQ10 = await openChatFromQuestion(page, "havo-2021-t1-q10", "Vraag 10");
    assert.equal(await learnerChatQ10.locator("#practiceSetChatComposeLabel").innerText(),
      "Typ hier je vraag voor je docent:");
    await sendChatMessage(learnerChatQ10, "Bij vraag 10 weet ik niet hoe ik de stoffen moet vergelijken.");
    await page.locator("#practiceSetChatClose").click();

    // Docent: de rapportage moet twee verschillende vraaggebonden gesprekken tonen.
    await openTeacherReport(page);
    assert.match(await page.locator("#report-meta").innerText(), /12 vragen/);
    assert.match(await page.locator("#report-participant-rows").innerText(), /PREVIEW1234/);
    const reportConversationLinks = page.locator("#report-participant-rows .report-conversation-link");
    assert.equal(await reportConversationLinks.count(), 2,
      "De docentrapportage moet twee aparte gesprekken tonen, één bij vraag 3 en één bij vraag 10.");
    assert.equal(await page.locator("#report-conversation-unread-dot").isVisible(), true,
      "De kolomkop Gesprekken moet een stip tonen wanneer een leerlingbericht ongelezen is.");
    await page.locator("#report-conversation-filter").selectOption("unread");
    assert.equal(await page.locator("#report-participant-rows tr").count(), 1,
      "Het filter Ongelezen gesprekken moet alleen leerlingen met nieuwe berichten tonen.");
    await page.locator("#report-learner-search").fill("geen-match");
    assert.equal(await page.locator("#report-participant-rows tr").count(), 0);
    await page.locator("#report-learner-search").fill("PREVIEW");
    await page.locator("#report-conversation-filter").selectOption("all");
    await page.locator('.report-table-sort[data-sort="points"]').click();
    assert.match(await page.locator('.report-table-sort[data-sort="points"] .report-sort-indicator').innerText(), /↑|↓/);

    // Een tweede leerlingpagina stuurt een bericht terwijl de docentrapportage open blijft.
    liveTeacherPage = await context.newPage();
    liveTeacherPage.on("pageerror", error => errors.push("learner-report-live: " + error.message));
    await openLearnerSet(liveTeacherPage);
    await liveTeacherPage.locator("#nextContext").click();
    await liveTeacherPage.waitForFunction(() => window.BioScopeExam?.snapshot().currentIndex === 1, null, { timeout: 30000 });
    // The next-context handler starts a smooth scroll of #contextStage.
    // Wait until that scroll reaches its target before scrolling to the
    // question chat control, otherwise the two scroll operations race.
    await liveTeacherPage.waitForFunction(() => {
      const stage = document.querySelector("#contextStage");
      return stage && Math.abs(stage.getBoundingClientRect().top - 18) < 2;
    }, null, { timeout: 10000 });
    const liveQ10 = await openChatFromQuestion(liveTeacherPage, "havo-2021-t1-q10", "Vraag 10");
    await sendChatMessage(liveQ10, "Nog een aanvullende vraag voor de docent.");
    await page.waitForFunction(() => {
      const links = [...document.querySelectorAll("#report-participant-rows .report-conversation-link")];
      return links.some(link => /Vraag 10/.test(link.title) && link.dataset.messageCount === "2");
    }, null, { timeout: 15000 });
    assert.equal(await page.locator("#report-conversation-unread-dot").isVisible(), true,
      "De rapportage moet de ongelezen stip live bijwerken na een nieuw bericht.");
    // Keep the learner online, but not reading question 10: the teacher's next
    // reply should remain unread and create its own notification.
    await liveTeacherPage.locator("#practiceSetChatMinimize").click();
    assert.equal(await liveTeacherPage.locator("#practiceSetChatWidget").evaluate(element => element.classList.contains("is-minimized")), true,
      "De live leerlingtab moet geminimaliseerd zijn voordat de docent op vraag 10 reageert.");
    const q3ReportLink = page.locator('#report-participant-rows .report-conversation-link[title*="Vraag 3"]');
    const q10ReportLink = page.locator('#report-participant-rows .report-conversation-link[title*="Vraag 10"]');
    await q3ReportLink.waitFor({ state: "visible" });
    await q3ReportLink.click();

    await page.locator("#thread-content").waitFor({ state: "visible", timeout: 30000 });
    assert.match(await page.locator("#thread-title").innerText(), /^Vraag 3(?:\s|$)/, "De docentweergave moet de juiste vraag als gesprekstitel tonen.");
    assert.equal(await page.locator("#thread-cv-section").isVisible(), true,
      "De docentweergave moet het correctievoorschrift tonen.");
    assert.equal(await page.locator("#thread-learner-answer-section").isVisible(), true,
      "De docentweergave moet het opgeslagen leerlingantwoord tonen.");
    assert.match(await page.locator("#thread-learner-answer").innerText(), /Gekozen antwoord: B/);
    assert.equal(await page.locator("#thread-messages .thread-message").count(), 3);
    await page.locator("#thread-message").fill("Kijk bij vraag 3 naar de bouw en functie van de huidlaag.");
    await page.locator("#thread-message").press("Control+Enter");
    await page.locator("#thread-send-status").getByText("Bericht verzonden.").waitFor();

    // Tweede docentgesprek: mag geen berichten uit het gesprek over vraag 3 bevatten.
    await page.goBack();
    await page.locator("#report-content").waitFor({ state: "visible", timeout: 30000 });
    await q10ReportLink.click();
    await page.locator("#thread-content").waitFor({ state: "visible", timeout: 30000 });
    assert.match(await page.locator("#thread-title").innerText(), /^Vraag 10(?:\s|$)/, "De docentweergave moet de juiste vraag als gesprekstitel tonen.");
    assert.equal(await page.locator("#thread-messages .thread-message").count(), 2,
      "Het gesprek bij vraag 10 moet twee leerlingberichten bevatten en geen berichten uit vraag 3.");
    assert.equal(await page.locator("#thread-learner-answer").innerText(), "Gekozen antwoord: D");
    await page.locator("#thread-message").fill("Vergelijk bij vraag 10 welke elementen in DNA en aminozuren voorkomen.");
    await page.locator("#thread-message").press("Control+Enter");
    await page.locator("#thread-send-status").getByText("Bericht verzonden.").waitFor();

    // Beide docentreacties moeten tegelijk als aparte meldingen zichtbaar blijven.
    await openLearnerSet(page);
    const q3Notification = page.locator('#practiceSetChatToastList .practice-set-chat-toast[data-question-id="havo-2021-t1-q03"]');
    const q10Notification = page.locator('#practiceSetChatToastList .practice-set-chat-toast[data-question-id="havo-2021-t1-q10"]');
    await q3Notification.waitFor({ state: "visible", timeout: 15000 });
    await q10Notification.waitFor({ state: "visible", timeout: 15000 });
    assert.equal(await page.locator("#practiceSetChatToastList .practice-set-chat-toast").count(), 2,
      "Twee ongelezen docentreacties bij verschillende examenvragen moeten twee afzonderlijke meldingen opleveren.");
    assert.equal(await page.locator('#contextStage [data-question-id="havo-2021-t1-q03"] .conversation-unread-dot').count(), 1,
      "De vraag met een ongelezen docentreactie moet een stip bij het chatpictogram tonen.");
    assert.equal(await page.locator("#practiceSetConversationNotice").count(), 0,
      "Ongelezen meldingen mogen geen inline banner boven de examenvragen toevoegen.");
    assert.equal(await page.locator("#practiceSetChatToasts").evaluate(element => getComputedStyle(element).position), "fixed",
      "Ongelezen meldingen moeten in een vaste laag staan en de examenvragen niet verschuiven.");
    await q3Notification.locator('button[data-chat-toast-action="open"]').click();
    await page.waitForFunction(() => document.querySelector("#practiceSetChatWidgetTitle")?.textContent.includes("Vraag 3"), null, { timeout: 15000 });
    await q10Notification.waitFor({ state: "visible", timeout: 10000 });
    assert.equal(await page.locator("#practiceSetChatToastList .practice-set-chat-toast").count(), 1,
      "Het openen van vraag 3 mag de melding voor vraag 10 niet verwijderen.");
    await page.locator('#practiceSetChatToastList .practice-set-chat-toast[data-question-id="havo-2021-t1-q10"] button[data-chat-toast-action="open"]').click();
    await page.waitForFunction(() => document.querySelector("#practiceSetChatWidgetTitle")?.textContent.includes("Vraag 10"), null, { timeout: 15000 });
    await page.waitForFunction(() => document.querySelectorAll("#practiceSetChatToastList .practice-set-chat-toast").length === 0, null, { timeout: 15000 });

    // Controleer beide vraaggebonden gesprekken nadat de melding is geopend.
    const learnerReplyQ10 = page.locator("#practiceSetChatWidget");
    assert.equal(await page.locator("#practiceSetChatMessages .practice-set-chat-message").count(), 3);
    assert.match(await page.locator("#practiceSetChatMessages").innerText(), /Vergelijk bij vraag 10/);
    assert.doesNotMatch(await learnerReplyQ10.locator("#practiceSetChatBody").innerText(), /Correctievoorschrift/,
      "De leerlingchat bevat geen correctievoorschrift.");
    await page.locator("#practiceSetChatClose").click();

    await openLearnerSet(page);
    const learnerReplyQ3 = await openChatFromQuestion(page, "havo-2021-t1-q03", "Vraag 3");
    assert.equal(await learnerReplyQ3.locator("#practiceSetChatMessages .practice-set-chat-message").count(), 4);
    assert.match(await learnerReplyQ3.locator("#practiceSetChatMessages").innerText(), /Kijk bij vraag 3/);
    assert.doesNotMatch(await learnerReplyQ3.locator("#practiceSetChatMessages").innerText(), /Vergelijk bij vraag 10/,
      "Berichten uit de twee examenvragen mogen niet door elkaar lopen.");
    assert.doesNotMatch(await learnerReplyQ3.locator("#practiceSetChatBody").innerText(), /Correctievoorschrift/,
      "De leerlingchat bevat geen correctievoorschrift.");
    await page.screenshot({ path: "artifacts/practice-set-local-preview.png", fullPage: true });

    assert.deepEqual(errors, [], "JavaScript-fouten: " + errors.join(" | "));
    console.log(JSON.stringify({ result: "PASS", checks: [
      "local mock switch",
      "two complete context groups and all 12 exam questions",
      "all seven questions in Pas op voor tekenbeten!",
      "all five questions in Groenten telen op Mars",
      "question-linked icon and popup without page navigation or scroll jump",
      "chat popup contains messages only",
      "chat minimize, restore and close",
      "Enter inserts a newline; Ctrl+Enter sends",
      "CV PDF link removed from practice questions",
      "learner-to-teacher live broadcast updates in open chat",
      "teacher-to-learner live broadcast updates in open popup",
      "two separate conversations in the teacher report",
      "teacher CV and stored learner answers",
      "no message leakage between question conversations",
      "learner cannot see the CV"
    ], pageErrors: errors }, null, 2));
  } finally {
    if (liveTeacherPage) await liveTeacherPage.close().catch(() => {});
    await context.close();
    await browser.close();
  }
})().catch(error => { console.error(error); process.exit(1); });
