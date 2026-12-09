const { chromium } = require("playwright");
const assert = require("node:assert/strict");

(async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
  const pageErrors = [];
  page.on("pageerror", error => pageErrors.push(error.message));
  page.on("console", message => {
    if (message.type() === "error") pageErrors.push(message.text());
  });
  page.on("requestfailed", request => pageErrors.push("request failed: " + request.url()));

  try {
    await page.goto("http://127.0.0.1:8000/examenoefenen.html", { waitUntil: "networkidle" });
    await page.waitForFunction(() => window.BioScopeExam?.snapshot().totalQuestions === 519);
    await page.waitForFunction(() => document.querySelectorAll("#groupDots .context-dot").length === 73);

    const initial = await page.evaluate(() => window.BioScopeExam.snapshot());
    assert.deepEqual(initial, {
      totalQuestions: 519,
      totalGroups: 73,
      filteredQuestions: 519,
      filteredGroups: 73,
      currentIndex: 0
    }, "De volledige nieuwe database moet met contextgroepen worden geladen");
    assert.match(await page.locator("#filterCount").innerText(), /73 contexten · 519 vragen/);
    assert.equal(await page.locator("#groupDots .context-dot").count(), 73,
      "Elk bolletje moet precies één contextgroep voorstellen");

    const firstGroup = page.locator(".context-group");
    assert.match(await firstGroup.getAttribute("data-context-id"), /^havo-2024-t1::context-1$/);
    const firstQuestionCount = await firstGroup.locator(".question-item").count();
    assert.ok(firstQuestionCount >= 5, "De eerste contextgroep moet meerdere afzonderlijke vraagfragmenten tonen");
    assert.equal(await firstGroup.locator(".question-item").first().getAttribute("data-level"), "havo");
    assert.ok(await firstGroup.locator(".context-group-heading h2").innerText());

    // Original question fragments must be real PNG images, not references to legacy snippets.
    const firstImage = firstGroup.locator(".question-fragment img").first();
    await firstImage.scrollIntoViewIfNeeded();
    await firstImage.evaluate(img => img.decode());
    const imageState = await firstImage.evaluate(img => ({
      src: img.getAttribute("src"),
      complete: img.complete,
      width: img.naturalWidth,
      height: img.naturalHeight
    }));
    assert.match(imageState.src, /^exam-data\/claude-2024-2026\/snippets\/.*\.png$/);
    assert.ok(imageState.complete && imageState.width > 0 && imageState.height > 0, JSON.stringify(imageState));

    // Theme filter narrows each context to the questions that actually have that theme.
    await page.locator("#theme").selectOption("Ecologie en ecosystemen");
    let filtered = await page.evaluate(() => window.BioScopeExam.snapshot());
    assert.ok(filtered.filteredGroups > 0 && filtered.filteredGroups < 73);
    assert.ok(filtered.filteredQuestions > 0 && filtered.filteredQuestions < 519);
    let groups = await page.evaluate(() => window.BioScopeExam.getFilteredGroups());
    assert.ok(groups.every(group => group.themes.every(theme => theme === "Ecologie en ecosystemen")),
      "Een themaverfijning mag binnen contextgroepen geen vragen met andere thema's tonen");
    assert.equal(await page.locator(".question-item").evaluateAll(items =>
      items.every(item => item.dataset.theme === "Ecologie en ecosystemen")), true);

    // Concepts available in the selected theme are a dependent filter.
    const conceptValues = await page.locator("#concept option").evaluateAll(options =>
      options.map(option => option.value).filter(Boolean));
    assert.ok(conceptValues.length > 0, "De themakeuze moet passende concepten beschikbaar maken");
    await page.locator("#concept").selectOption(conceptValues[0]);
    filtered = await page.evaluate(() => window.BioScopeExam.snapshot());
    groups = await page.evaluate(() => window.BioScopeExam.getFilteredGroups());
    assert.ok(filtered.filteredGroups > 0 && filtered.filteredQuestions > 0);
    assert.ok(groups.every(group => group.concepts.every(concept => concept === conceptValues[0])),
      "Een conceptfilter mag alleen vragen met het gekozen concept tonen");
    assert.equal(await page.locator(".question-item").evaluateAll((items, selectedConcept) =>
      items.every(item => item.dataset.concept === selectedConcept), conceptValues[0]), true);

    // Context navigation moves between groups, never between individual questions.
    if (filtered.filteredGroups > 1) {
      const firstId = await page.locator(".context-group").getAttribute("data-context-id");
      await page.locator("#groupDots .context-dot").nth(1).click();
      const secondId = await page.locator(".context-group").getAttribute("data-context-id");
      assert.notEqual(secondId, firstId);
      assert.match(await page.locator("#contextNavLabel").innerText(), /^Context 2 \//);
      await page.locator("#previousContext").click();
      assert.equal(await page.locator(".context-group").getAttribute("data-context-id"), firstId);
    }

    // Reset, then test MCQ answer feedback and persistence with the new IDs.
    await page.locator("#resetFilters").click();
    await page.locator("#questionType").selectOption("mcq");
    const mcqGroupIndex = await page.evaluate(() =>
      window.BioScopeExam.getFilteredGroups().findIndex(group => group.types.includes("mcq")));
    assert.ok(mcqGroupIndex >= 0, "Er moet minstens één context met meerkeuzevragen beschikbaar zijn");
    await page.locator("#groupDots .context-dot").nth(mcqGroupIndex).click();
    const mcqCard = page.locator('.question-item[data-type="mcq"]').first();
    const mcqId = await mcqCard.getAttribute("data-question-id");
    const mcqChoice = mcqCard.locator('input[type="radio"][value="A"]');
    await mcqChoice.check();
    assert.equal(await mcqCard.locator(".answer-feedback").isVisible(), true);
    assert.ok(await mcqCard.locator(".answer-feedback").innerText());
    await page.reload({ waitUntil: "networkidle" });
    await page.waitForFunction(() => window.BioScopeExam?.snapshot().totalQuestions === 519);
    await page.locator("#groupDots .context-dot").nth(mcqGroupIndex).click();
    const restoredMcq = page.locator('.question-item[data-type="mcq"][data-question-id="' + mcqId + '"]');
    assert.equal(await restoredMcq.locator('input[type="radio"]:checked').getAttribute("value"), "A",
      "De gekozen meerkeuzeletter moet bewaard blijven na verversen");

    // Open answers unlock their model answer only after a response is entered.
    await page.locator("#resetFilters").click();
    await page.locator("#questionType").selectOption("open");
    const openGroupIndex = await page.evaluate(() =>
      window.BioScopeExam.getFilteredGroups().findIndex(group => group.types.includes("open")));
    assert.ok(openGroupIndex >= 0);
    await page.locator("#groupDots .context-dot").nth(openGroupIndex).click();
    const openCard = page.locator('.question-item[data-type="open"]').first();
    const openId = await openCard.getAttribute("data-question-id");
    const reveal = openCard.locator(".show-model");
    assert.equal(await reveal.isDisabled(), true);
    await openCard.locator("textarea[data-response]").fill("Mijn uitgewerkte antwoord.");
    assert.equal(await reveal.isDisabled(), false);
    await reveal.click();
    assert.equal(await openCard.locator(".answer-model").isVisible(), true);
    assert.ok(await openCard.locator(".answer-model").innerText());
    await page.reload({ waitUntil: "networkidle" });
    await page.waitForFunction(() => window.BioScopeExam?.snapshot().totalQuestions === 519);
    await page.locator("#groupDots .context-dot").nth(openGroupIndex).click();
    const restoredOpen = page.locator('.question-item[data-question-id="' + openId + '"]');
    assert.equal(await restoredOpen.locator("textarea[data-response]").inputValue(), "Mijn uitgewerkte antwoord.");
    assert.equal(await restoredOpen.locator(".answer-model").isVisible(), true);

    // Official exam PDF and any provided appendix/correction supplement links remain available.
    const examLink = restoredOpen.locator('.question-source a[href^="examens/"]').first();
    const examHref = await examLink.getAttribute("href");
    const examResponse = await page.request.get(new URL(examHref, page.url()).toString());
    assert.equal(examResponse.status(), 200, "Het officiële examen-PDF moet bereikbaar zijn");
    assert.match(examResponse.headers()["content-type"] || "", /pdf/i);

    await page.locator("#resetFilters").click();
    await page.locator("#level").selectOption("havo");
    await page.locator("#year").selectOption("2025");
    await page.locator("#period").selectOption("1");
    const appendix = page.locator('a[href="examens/ha-1018-a-25-1-u.pdf"]');
    const supplement = page.locator('a[href="examens/ha-1018-a-26-1-c-a1_0.pdf"]');
    assert.ok(await appendix.count() > 0, "De volledige uitwerkbijlage van havo 2025-I moet beschikbaar blijven");
    await page.locator("#resetFilters").click();
    await page.locator("#level").selectOption("havo");
    await page.locator("#year").selectOption("2026");
    await page.locator("#period").selectOption("1");
    assert.ok(await supplement.count() > 0, "De officiële aanvulling op het correctievoorschrift moet beschikbaar blijven");

    // Responsive layout must not introduce horizontal page overflow.
    await page.setViewportSize({ width: 390, height: 844 });
    await page.waitForTimeout(100);
    const overflow = await page.evaluate(() => ({
      viewport: window.innerWidth,
      document: document.documentElement.scrollWidth
    }));
    assert.ok(overflow.document <= overflow.viewport + 1, JSON.stringify(overflow));

    assert.deepEqual(pageErrors, [], "Browserconsole bevat fouten: " + pageErrors.join(" | "));
    console.log(JSON.stringify({
      result: "PASS",
      totalQuestions: 519,
      totalContexts: 73,
      themeConceptFilters: "PASS",
      contextOnlyNavigation: "PASS",
      mcqPersistence: "PASS",
      openAnswerAndMarkSchemeGate: "PASS",
      originalQuestionImage: imageState,
      examPdf: { href: examHref, status: examResponse.status() },
      responsiveOverflow: overflow,
      pageErrors
    }, null, 2));
  } finally {
    await browser.close();
  }
})().catch(error => {
  console.error(error);
  process.exit(1);
});
