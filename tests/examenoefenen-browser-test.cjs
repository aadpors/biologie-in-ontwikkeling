const { chromium } = require("playwright");
const { buildExamContentSequence } = require("../scripts/exam-content-sequence-utils.js");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { createHash } = require("node:crypto");
const { execFileSync } = require("node:child_process");
fs.mkdirSync("artifacts", { recursive: true });
const testStartedAt = Date.now();
function progress(message) { console.log(`[browser-test +${Math.round((Date.now() - testStartedAt) / 1000)}s] ${message}`); }

(async () => {
  const sequenceDataset = JSON.parse(fs.readFileSync("exam-data/bioscope-examenoefenen.json", "utf8"));
  const sequenceGroup = sequenceDataset.contextGroups.find(group => group.id === "04315bb45dd3ca224cf1-context-01");
  assert.ok(sequenceGroup, "De tekenbeten-contextgroep moet als volgorderegressie beschikbaar zijn");
  const sequenceQuestionsById = new Map(sequenceDataset.questions.map(question => [question.id, question]));
  const completeSequenceQuestions = sequenceGroup.questionIds.map(id => sequenceQuestionsById.get(id));
  assert.ok(completeSequenceQuestions.every(Boolean), "De regressiegroep moet alle oorspronkelijke vragen bevatten");
  const fullSequence = buildExamContentSequence({
    questions: completeSequenceQuestions,
    visibleQuestionIds: sequenceGroup.questionIds,
    fragments: sequenceGroup.fragments
  });
  assert.deepEqual(fullSequence.map(item => item.type === "context" ? "context:" + (item.fragmentIndex + 1) : "question:" + item.questionId),
    [
      "context:1", "question:havo-2021-t1-q01", "question:havo-2021-t1-q02",
      "question:havo-2021-t1-q03", "context:2", "question:havo-2021-t1-q04",
      "context:3", "question:havo-2021-t1-q05", "question:havo-2021-t1-q06",
      "question:havo-2021-t1-q07"
    ], "Een complete contextgroep moet de oorspronkelijke examenvolgorde behouden");
  const filteredSequence = buildExamContentSequence({
    questions: completeSequenceQuestions,
    visibleQuestionIds: ["havo-2021-t1-q04"],
    fragments: sequenceGroup.fragments
  });
  assert.deepEqual(filteredSequence.map(item => item.type === "context" ? "context:" + (item.fragmentIndex + 1) : "question:" + item.questionId),
    ["context:1", "context:2", "question:havo-2021-t1-q04"],
    "Een contextfragment dat uitsluitend bij niet-geselecteerde vragen hoort, mag niet worden getoond");

  const vwoGroup = sequenceDataset.contextGroups.find(group => group.id === "f0a2f11e42b6c02f96bc-context-01");
  assert.ok(vwoGroup, "De contextgroep VWO 2021 tijdvak 1 opgave 1 moet beschikbaar zijn");
  const vwoQuestionsById = new Map(sequenceDataset.questions.map(question => [question.id, question]));
  const completeVwoQuestions = vwoGroup.questionIds.map(id => vwoQuestionsById.get(id));
  assert.ok(completeVwoQuestions.every(Boolean), "De VWO-contextgroep moet alle oorspronkelijke vragen bevatten");
  const selectedVwoQuestionIds = [
    "vwo-2021-t1-q01", "vwo-2021-t1-q02", "vwo-2021-t1-q03", "vwo-2021-t1-q04"
  ];
  const vwoSelectionSequence = buildExamContentSequence({
    questions: completeVwoQuestions,
    visibleQuestionIds: selectedVwoQuestionIds,
    fragments: vwoGroup.fragments
  });
  assert.deepEqual(vwoSelectionSequence.map(item => item.type === "context" ? "context:" + (item.fragmentIndex + 1) : "question:" + item.questionId), [
    "context:1", "question:vwo-2021-t1-q01",
    "context:2", "question:vwo-2021-t1-q02", "question:vwo-2021-t1-q03",
    "context:3", "question:vwo-2021-t1-q04"
  ], "Na vraag 4 mag geen contextfragment voor alleen vraag 5 en 6 verschijnen");

  const shuffledVwoSequence = buildExamContentSequence({
    questions: [completeVwoQuestions[3], completeVwoQuestions[0], completeVwoQuestions[2], completeVwoQuestions[1]],
    visibleQuestionIds: selectedVwoQuestionIds,
    fragments: vwoGroup.fragments,
    unmatchedAtStart: true,
    groupQuestionNumbers: completeVwoQuestions.map(question => question.number)
  });
  assert.deepEqual(shuffledVwoSequence.map(item => item.type === "context" ? "context:" + (item.fragmentIndex + 1) : "question:" + item.questionId), [
    "context:1", "context:3", "question:vwo-2021-t1-q04",
    "question:vwo-2021-t1-q01", "context:2", "question:vwo-2021-t1-q03",
    "question:vwo-2021-t1-q02"
  ], "Ook bij een willekeurige vraagvolgorde mogen verborgen latere contextfragmenten niet verschijnen");
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
  const pageErrors = [];
  // The production analytics migration is intentionally not applied by CI.
  // Mock only its endpoint so this browser test never writes to the live project.
  await page.route("https://xhlkjruauimxrjyvqiac.supabase.co/rest/v1/site_usage_events", async route => {
    const headers = {
      "Access-Control-Allow-Origin": "*",
      "Access-Control-Allow-Methods": "POST,OPTIONS",
      "Access-Control-Allow-Headers": "apikey,authorization,content-type,prefer,x-client-info",
      "Access-Control-Max-Age": "86400"
    };
    if (route.request().method() === "OPTIONS") {
      await route.fulfill({ status: 204, headers });
    } else {
      await route.fulfill({ status: 201, headers, contentType: "application/json", body: "[]" });
    }
  });
  let activeExamFilter = null;
  let intentionalRetryProbeInProgress = false;
  page.on("pageerror", error => pageErrors.push(error.message));
  page.on("response", response => {
    const url = new URL(response.url());
    const intentionalRetryProbe = url.searchParams.has("bioscope_retry_probe");
    if (response.status() >= 400 && !intentionalRetryProbe) pageErrors.push("HTTP " + response.status() + ": " + response.url());
  });
  page.on("console", message => {
    if (message.type() !== "error") return;
    // Chromium omits the request URL from the generic 503 console message.
    // Suppress only that exact status while the deliberately injected probe is active;
    // every other 4xx/5xx is still caught by the URL-aware response listener above.
    const expectedProbeFailure = intentionalRetryProbeInProgress &&
      /503\s*\(Service Unavailable\)/i.test(message.text());
    if (!expectedProbeFailure) pageErrors.push(message.text());
  });
  page.on("requestfailed", request => { const failure = request.failure()?.errorText || ""; if (!failure.includes("ERR_ABORTED")) pageErrors.push("request failed: " + request.url() + " (" + failure + ")"); });

  let sourceDataset;
  let sourceTotals;
  async function waitForDataset() {
    await page.waitForFunction(expected => window.BioScopeExam?.snapshot().totalQuestions === expected,
      sourceTotals.questionCount);
  }

  try {
    const datasetResponse = await page.request.get("http://127.0.0.1:8000/exam-data/bioscope-examenoefenen.json");
    assert.equal(datasetResponse.status(), 200);
    sourceDataset = await datasetResponse.json();
    sourceTotals = sourceDataset.totals;

    const sourceCommitPath = "/" + sourceDataset.source.commit + "/";

    // Verify source bytes locally against the immutable sync manifest. This avoids
    // turning a transient raw.githubusercontent.com outage into a false data failure.
    // The browser test later serves these exact bytes under the original pinned URLs.
    const sourceCheckoutCandidates = [
      path.resolve("examenverwerker-source"),
      path.resolve("..", "examenverwerker-source")
    ];
    const sourceCheckoutRoot = sourceCheckoutCandidates.find(candidate =>
      fs.existsSync(path.join(candidate, "examenverwerker", "0.19", "synced-data", "sync-manifest.json"))
    );
    assert.ok(sourceCheckoutRoot, "De exacte Examenverwerker-broncheckout met sync-manifest moet beschikbaar zijn");
    const sourceSyncRoot = path.join(sourceCheckoutRoot, "examenverwerker", "0.19", "synced-data");
    const checkedOutSourceCommit = execFileSync("git", ["-C", sourceCheckoutRoot, "rev-parse", "HEAD"], { encoding: "utf8" }).trim();
    assert.equal(checkedOutSourceCommit, sourceDataset.source.commit,
      "De lokaal uitgecheckte Examenverwerker-snapshot moet exact overeenkomen met de commit in de oefendataset");
    const syncManifest = JSON.parse(fs.readFileSync(path.join(sourceSyncRoot, "sync-manifest.json"), "utf8"));
    assert.ok(Array.isArray(syncManifest.files), "Het sync-manifest moet een bestandsinventaris bevatten");
    const sourceManifestFiles = new Map(syncManifest.files.map(file => [file.path, file]));
    const verifiedSourceFiles = new Map();

    function verifyPinnedSourceUrl(value) {
      const parsed = new URL(value);
      if (parsed.hostname !== "raw.githubusercontent.com" || !parsed.pathname.includes(sourceCommitPath)) return null;
      const markerIndex = parsed.pathname.indexOf(sourceCommitPath);
      const relativePath = decodeURIComponent(parsed.pathname.slice(markerIndex + sourceCommitPath.length));
      assert.ok(relativePath.startsWith("examenverwerker/0.19/synced-data/"),
        "Bronbestand valt buiten de gesynchroniseerde Examenverwerker-map: " + relativePath);
      assert.ok(!relativePath.split("/").some(part => part === ".." || part === "." || part === ""),
        "Bron-URL bevat onveilige padsegmenten: " + relativePath);
      if (verifiedSourceFiles.has(relativePath)) return verifiedSourceFiles.get(relativePath);

      const manifestEntry = sourceManifestFiles.get(relativePath);
      assert.ok(manifestEntry, "Bronbestand ontbreekt in sync-manifest: " + relativePath);
      assert.match(manifestEntry.sha256 || "", /^[a-f0-9]{64}$/i,
        "Ongeldige SHA-256 in sync-manifest: " + relativePath);
      const localPath = path.resolve(sourceCheckoutRoot, ...relativePath.split("/"));
      assert.ok(localPath.startsWith(sourceCheckoutRoot + path.sep),
        "Bronbestand valt buiten de lokale broncheckout: " + relativePath);
      const stats = fs.statSync(localPath);
      assert.ok(stats.isFile() && stats.size > 0, "Bronbestand ontbreekt of is leeg: " + relativePath);
      assert.equal(stats.size, Number(manifestEntry.size_bytes),
        "Bestandsgrootte wijkt af van sync-manifest: " + relativePath);
      const actualSha256 = createHash("sha256").update(fs.readFileSync(localPath)).digest("hex");
      assert.equal(actualSha256, manifestEntry.sha256,
        "SHA-256 wijkt af van sync-manifest: " + relativePath);
      const verified = {
        relativePath,
        localPath,
        sizeBytes: stats.size,
        sha256: actualSha256
      };
      verifiedSourceFiles.set(relativePath, verified);
      return verified;
    }

    // Serve the verified checkout bytes for pinned raw GitHub URLs during browser
    // testing. UI/render/decode checks remain real; only the flaky external origin is
    // replaced with the exact bytes from the checked-out source commit.
    const browserSourceBytes = new Map();
    await page.route("https://raw.githubusercontent.com/**", async route => {
      try {
        const verified = verifyPinnedSourceUrl(route.request().url());
        if (!verified) return route.continue();
        const extension = path.extname(verified.localPath).toLowerCase();
        const contentType = extension === ".png" ? "image/png" :
          extension === ".jpg" || extension === ".jpeg" ? "image/jpeg" :
          extension === ".webp" ? "image/webp" :
          extension === ".pdf" ? "application/pdf" : "application/octet-stream";
        let bytes = browserSourceBytes.get(verified.relativePath);
        if (!bytes) {
          bytes = fs.readFileSync(verified.localPath);
          browserSourceBytes.set(verified.relativePath, bytes);
        }
        await route.fulfill({
          status: 200,
          contentType,
          headers: { "cache-control": "no-store" },
          body: route.request().method() === "HEAD" ? "" : bytes
        });
      } catch (error) {
        console.error("Lokale bronverificatie voor browserverzoek mislukt:", error.message);
        await route.abort("failed");
      }
    });


    const vwo2021t2q30 = sourceDataset.questions.find(question =>
      question.examId === "vwo-2021-t2" && question.number === 30);
    assert.ok(vwo2021t2q30, "VWO 2021 TV2 vraag 30 moet in de live oefendataset staan");
    assert.deepEqual(vwo2021t2q30.correctAnswerLetters, ["D", "B"],
      "Vraag 30 moet beide door de aanvulling goedgekeurde antwoorden bevatten");
    assert.equal(vwo2021t2q30.maxPoints, 2,
      "Beide goedgekeurde antwoorden moeten de volledige maximumscore geven");
    const vwo2021t2ClosedCounts = Object.fromEntries(
      sourceDataset.questions
        .filter(question => question.examId === "vwo-2021-t2" && question.interactionType === "gesloten")
        .map(question => [question.number, question.closedAnswerItemCount])
    );
    assert.deepEqual(vwo2021t2ClosedCounts, {3: 4, 4: 3, 7: 3, 10: 3, 32: 3, 38: 3, 39: 3},
      "Alle gesloten vraagmatrices in VWO 2021 TV2 moeten het juiste aantal onderdelen tonen");
    await page.goto("http://127.0.0.1:8000/examenoefenen.html", { waitUntil: "domcontentloaded" });
    await waitForDataset();

    // Exacte regressietest van het gemelde voorbeeld: C is fout, E is juist.
    const vwo2023t2q4 = sourceDataset.questions.find(question => question.id === "vwo-2023-t2-q04");
    assert.ok(vwo2023t2q4 && (vwo2023t2q4.correctAnswerLetters || []).includes("E"));
    const vwoQ4Card = await openQuestionById("vwo-2023-t2-q04", "vwo", 2023, 2);
    const q4C = vwoQ4Card.locator('.answer-option:has(input[data-choice-radio][value="C"])');
    const q4E = vwoQ4Card.locator('.answer-option:has(input[data-choice-radio][value="E"])');
    assert.equal(await vwoQ4Card.locator("[data-feedback]").count(), 0,
      "De meerkeuzevraag bevat geen losse feedbackbalk");
    await vwoQ4Card.locator('[data-choice-radio][value="C"]').check();
    assert.equal(await q4C.evaluate(option => option.classList.contains("is-correct") || option.classList.contains("is-incorrect")), false,
      "C blijft neutraal voordat de leerling op Kijk na klikt");
    assert.equal(await q4C.evaluate(option => getComputedStyle(option).backgroundColor), "rgb(232, 234, 236)",
      "Een geselecteerd maar nog niet nagekeken antwoord heeft een duidelijk neutrale grijze achtergrond");
    assert.equal(await q4C.locator("input").evaluate(input => getComputedStyle(input).accentColor), "rgb(92, 98, 104)",
      "Ook het geselecteerde radioknopje blijft grijs in plaats van groen");
    assert.equal(await q4E.evaluate(option => option.classList.contains("is-correct")), false,
      "Het juiste antwoord wordt niet voortijdig verklapt");
    await vwoQ4Card.locator("[data-check-answer]").click();
    assert.equal(await q4C.evaluate(option => option.classList.contains("is-incorrect")), true,
      "De fout gekozen optie C wordt na controle rood");
    assert.equal(await q4E.evaluate(option => option.classList.contains("is-correct")), true,
      "Het juiste antwoord E wordt na controle groen");
    assert.deepEqual(await Promise.all([
      q4C.evaluate(option => getComputedStyle(option).backgroundColor),
      q4E.evaluate(option => getComputedStyle(option).backgroundColor)
    ]), ["rgb(248, 236, 236)", "rgb(237, 245, 233)"],
      "Rood en groen moeten ook in de daadwerkelijk gerenderde stijlen zichtbaar zijn");
    await vwoQ4Card.locator('[data-choice-radio][value="E"]').check();
    assert.equal(await q4C.evaluate(option => option.classList.contains("is-incorrect")), false,
      "Bij wijzigen verdwijnt rood onmiddellijk");
    assert.equal(await q4E.evaluate(option => option.classList.contains("is-correct")), false,
      "Bij wijzigen verdwijnt groen onmiddellijk");
    await vwoQ4Card.locator("[data-check-answer]").click();
    assert.equal(await q4E.evaluate(option => option.classList.contains("is-correct")), true,
      "Na de nieuwe controle kleurt de correcte keuze E groen");
    assert.equal(await q4C.evaluate(option => option.classList.contains("is-incorrect")), false);

    const vwoQ30Card = await openQuestionById("vwo-2021-t2-q30", "vwo", 2021, 2);
    assert.equal(await vwoQ30Card.locator("[data-feedback]").count(), 0, "Een meerkeuzevraag toont geen feedbackbalk");
    const q30B = vwoQ30Card.locator('.answer-option:has(input[data-choice-radio][value="B"])');
    const q30D = vwoQ30Card.locator('.answer-option:has(input[data-choice-radio][value="D"])');
    await vwoQ30Card.locator('[data-choice-radio][value="B"]').check();
    assert.equal(await q30B.evaluate(option => option.classList.contains("is-correct") || option.classList.contains("is-incorrect")), false,
      "Een geselecteerd antwoord krijgt vóór Kijk na geen goed-/foutkleur");
    await vwoQ30Card.locator("[data-check-answer]").click();
    assert.equal(await q30B.evaluate(option => option.classList.contains("is-correct")), true,
      "Het eerste officieel juiste antwoord wordt na Kijk na groen");
    assert.equal(await q30D.evaluate(option => option.classList.contains("is-correct")), true,
      "Ook het tweede officieel juiste antwoord wordt na Kijk na groen");
    await vwoQ30Card.locator('[data-choice-radio][value="D"]').check();
    assert.equal(await q30B.evaluate(option => option.classList.contains("is-correct") || option.classList.contains("is-incorrect")), false,
      "Een antwoordwijziging wist de vorige kleurfeedback");
    assert.equal(await q30D.evaluate(option => option.classList.contains("is-correct") || option.classList.contains("is-incorrect")), false,
      "Een gewijzigde keuze wordt opnieuw neutraal tot de volgende controle");
    await vwoQ30Card.locator("[data-check-answer]").click();
    assert.equal(await q30B.evaluate(option => option.classList.contains("is-correct")), true);
    assert.equal(await q30D.evaluate(option => option.classList.contains("is-correct")), true);
    await page.locator("#resetFilters").click();

    // The publication workflow builds the search index from approved PDF selections.
    // The separate website workflow uses the checked-in bundle, which may predate
    // that generated index; full-text assertions are run there after index generation.
    if (sourceDataset.searchIndexVersion === "1") {
      const groupsById = new Map(sourceDataset.contextGroups.map(group => [group.id, group]));
      const allSearchRecords = [
        ...sourceDataset.contextGroups.map(group => String(group.searchText || "")),
        ...sourceDataset.questions.map(question => String(question.searchText || ""))
      ];
      const uniqueSearchTerm = sourceText => {
        const tokens = [...new Set((String(sourceText || "").match(/[A-Za-zÀ-ÿ0-9]{5,}/g) || []).map(token => token.toLocaleLowerCase("nl")))];
        return tokens.find(token => allSearchRecords.filter(record => record.includes(token)).length === 1) || tokens[0] || "";
      };
      const expectedSearchCount = term => sourceDataset.questions.filter(question => {
        const group = groupsById.get(question.contextGroupId);
        return String(group?.searchText || "").includes(term) || String(question.searchText || "").includes(term);
      }).length;
      const amendmentText = sourceDataset.questions.find(question => question.cvSupplementText)?.cvSupplementText || "";
      const searchCases = [
        ["context", uniqueSearchTerm(sourceDataset.contextGroups.find(group => group.contextText)?.contextText)],
        ["vraag", uniqueSearchTerm(sourceDataset.questions.find(question => question.questionText)?.questionText)],
        ["correctievoorschrift", uniqueSearchTerm(sourceDataset.questions.find(question => question.cvText)?.cvText || sourceDataset.questions.find(question => question.answerText)?.answerText)],
        ...(amendmentText ? [["CV-aanvulling", uniqueSearchTerm(amendmentText)]] : [])
      ];
      for (const [kind, term] of searchCases) {
        assert.ok(term, "De gepubliceerde dataset moet een zoekterm uit de tekst van " + kind + " bevatten");
        const expected = expectedSearchCount(term);
        assert.ok(expected > 0, "Een term uit " + kind + " moet ten minste één examenvraag vinden");
        await page.locator("#search").fill(term);
        await page.waitForFunction(count => window.BioScopeExam.snapshot().filteredQuestions === count, expected);
        assert.equal((await page.locator("#filterCount").innerText()).split(" · ")[1], expected + " vragen",
          "Zoeken in " + kind + " moet alle bijbehorende examenvragen vinden");
        await page.locator("#resetFilters").click();
      }
      progress("Volledige tekstzoekproeven geslaagd; begin context- en afbeeldingscontroles.");
    } else {
      progress("Volledige tekstzoekproeven worden in de publicatieworkflow uitgevoerd na indexbouw; begin overige context- en afbeeldingscontroles.");
    }
    const datasetRequestUrl = await page.evaluate(() => performance.getEntriesByType("resource").map(entry => entry.name).find(url => url.includes("exam-data/bioscope-examenoefenen.json")));
    assert.ok(datasetRequestUrl, "De nieuwe examendatabase moet als resource worden geladen");
    assert.match(new URL(datasetRequestUrl).searchParams.get("v") || "", /^\d+$/, "De cachekey moet een dynamische versie bevatten");
    await page.waitForFunction(expected => document.querySelectorAll("#groupDots .context-dot").length === expected,
      sourceTotals.contextGroupCount);

    const initial = await page.evaluate(() => window.BioScopeExam.snapshot());
    assert.deepEqual(initial, {
      totalQuestions: sourceTotals.questionCount,
      totalGroups: sourceTotals.contextGroupCount,
      filteredQuestions: sourceTotals.questionCount,
      filteredGroups: sourceTotals.contextGroupCount,
      currentIndex: 0
    }, "De volledige oefenmodule moet met examencontexten worden geladen");
    assert.match(await page.locator("#filterCount").innerText(),
      new RegExp(sourceTotals.contextGroupCount + " contexten · " + sourceTotals.questionCount + " vragen"));
    assert.equal(await page.locator("#groupDots .context-dot").count(), sourceTotals.contextGroupCount,
      "Elk bolletje moet precies één examenopgave voorstellen");

    // The full published inventory now includes Havo 2021-I, so do not assume
    // the Havo 2023-I visual sample is the first context in year-sorted data.
    const exampleGroupId = "02bc2c7b77e88f1a4a02-context-01";
    const exampleGroupIndex = sourceDataset.contextGroups.findIndex(group => group.id === exampleGroupId);
    assert.ok(exampleGroupIndex >= 0, "De bekende HAVO 2023-I-contextgroep moet beschikbaar zijn");
    await page.locator("#groupDots .context-dot").nth(exampleGroupIndex).click();
    const firstGroup = page.locator(".context-group");
    assert.equal(await firstGroup.getAttribute("data-context-id"), exampleGroupId);
    assert.equal(await firstGroup.locator("h2").innerText(), "Rivierdonderpad in de Leidse grachten",
      "De context moet de inhoudelijke opgavetitel tonen");
    const visibleStudentText = await page.locator("body").innerText();
    assert.doesNotMatch(visibleStudentText, /Examenverwerker|database|contextgroep|rubricering|niet ingedeeld|verwerkt/i,
      "De leerlingweergave mag geen interne verwerkingsinformatie bevatten");
    assert.ok(sourceDataset.contextGroups.every(group =>
      typeof group.title === "string" && group.title.trim() && !/^Context bij vragen/i.test(group.title)),
      "Alle contextgroepen moeten een inhoudelijke titel hebben");
    assert.equal(await firstGroup.locator(".context-fragment").count(), 2,
      "De eerste contextgroep moet beide afzonderlijke contextfragmenten tonen");
    assert.equal(await firstGroup.locator(".question-item").count(), 4,
      "De eerste contextgroep moet de vier gekoppelde vragen bevatten");
    const fullPageLinks = firstGroup.locator(".context-source-links a");
    assert.equal(await fullPageLinks.count(), 2, "De oorspronkelijke volledige contextpagina’s moeten rechtstreeks vanuit de contextgroep bereikbaar zijn");
    const fullPageReferences = await fullPageLinks.evaluateAll(links => links.map(link => ({
      href: link.getAttribute("href"),
      sourceDocumentId: link.getAttribute("data-bioscope-source-document-id"),
      sourcePage: link.getAttribute("data-bioscope-source-page")
    })));
    const fullPageNumbers = fullPageReferences.map(reference => {
      const hrefPage = String(reference.href || "").match(/#page=(\d+)$/);
      return Number(reference.sourcePage || hrefPage?.[1] || 0);
    });
    assert.ok(fullPageNumbers.includes(2) && fullPageNumbers.includes(3),
      "Beide volledige examenpagina's moeten bereikbaar zijn via directe of gechunkte PDF-bronlinks");
    assert.ok(fullPageReferences.every(reference =>
      (reference.sourceDocumentId && reference.sourcePage) ||
      (typeof reference.href === "string" && reference.href.startsWith("https://")
    )), "Elke PDF-paginaverwijzing moet een directe URL of een geregistreerde chunk-PDF-bron bevatten");
    const groupWithoutPageNumber = await page.evaluate(() => window.BioScopeExam.getFilteredGroups().findIndex(group => group.sourcePages.length === 0));
    assert.ok(groupWithoutPageNumber >= 0, "De brondata bevat ook contextgroepen zonder exact paginanummer");
    await page.locator("#groupDots .context-dot").nth(groupWithoutPageNumber).click();
    assert.equal(await page.locator(".context-source-links a").count(), 1);
    assert.match(await page.locator(".context-source-links").innerText(), /Volledig opgavenboekje \(PDF\)/);
    await page.locator("#groupDots .context-dot").nth(exampleGroupIndex).click();

    const contextImage = firstGroup.locator(".context-fragment img").first();
    await contextImage.scrollIntoViewIfNeeded();

    // Simulate one transient upstream 503 and verify the displayed source image retries.
    const originalContextImageUrl = await contextImage.getAttribute("data-snippet-retry-source");
    assert.ok(originalContextImageUrl, "Contextafbeeldingen bewaren hun onveranderde bron-URL");
    const contextImagePath = new URL(originalContextImageUrl).pathname;
    let simulatedImageFailures = 0;
    let retriedImageRequests = 0;
    const retryProbeMatcher = url => url.hostname === "raw.githubusercontent.com" &&
      url.pathname === contextImagePath &&
      (url.searchParams.has("bioscope_retry_probe") || url.searchParams.has("bioscope_retry"));
    const retryProbeHandler = async route => {
      const requestUrl = new URL(route.request().url());
      if (requestUrl.searchParams.has("bioscope_retry_probe")) {
        simulatedImageFailures += 1;
        await route.fulfill({ status: 503, contentType: "text/html", body: "Temporary upstream failure" });
      } else {
        retriedImageRequests += 1;
        const verified = verifyPinnedSourceUrl(route.request().url());
        assert.ok(verified, "De retry moet exact dezelfde vastgelegde bronafbeelding opvragen");
        const extension = path.extname(verified.localPath).toLowerCase();
        const contentType = extension === ".png" ? "image/png" :
          extension === ".jpg" || extension === ".jpeg" ? "image/jpeg" :
          extension === ".webp" ? "image/webp" : "application/octet-stream";
        await route.fulfill({
          status: 200,
          contentType,
          body: fs.readFileSync(verified.localPath)
        });
      }
    };
    await page.route(retryProbeMatcher, retryProbeHandler);
    intentionalRetryProbeInProgress = true;
    try {
      await contextImage.evaluate((img, sourceUrl) => {
        img.dataset.snippetRetrySource = sourceUrl;
        img.dataset.snippetRetryAttempt = "0";
        const probe = new URL(sourceUrl);
        probe.searchParams.set("bioscope_retry_probe", "1");
        img.src = probe.href;
      }, originalContextImageUrl);
      const retryProbeHandle = await contextImage.elementHandle();
      await page.waitForFunction(img => img.dataset.snippetRetryAttempt !== "0" &&
        img.complete && img.naturalWidth > 0, retryProbeHandle, { timeout: 30000 });
      assert.equal(simulatedImageFailures, 1, "De gesimuleerde 503 moet exact eenmaal optreden");
      assert.ok(retriedImageRequests >= 1, "Na de 503 moet de browser een nieuwe bronaanvraag doen");
    } finally {
      intentionalRetryProbeInProgress = false;
      await page.unroute(retryProbeMatcher, retryProbeHandler);
    }

    try {
      const contextImageHandle = await contextImage.elementHandle();
      await page.waitForFunction(img => img.complete && img.naturalWidth > 0,
        contextImageHandle, { timeout: 30000 });
      await contextImage.evaluate(img => img.decode());
    } catch (error) {
      const failedImage = await contextImage.evaluate(img => ({
        src: img.currentSrc || img.src,
        complete: img.complete,
        naturalWidth: img.naturalWidth,
        naturalHeight: img.naturalHeight
      }));
      console.error("Contextafbeelding decode mislukt:", JSON.stringify(failedImage), error.message);
      throw error;
    }
    const contextImageState = await contextImage.evaluate(img => ({
      src: img.dataset.snippetRetrySource || img.getAttribute("src"),
      complete: img.complete,
      width: img.naturalWidth,
      height: img.naturalHeight
    }));
    assert.ok(contextImageState.src.includes("/" + sourceDataset.source.commit + "/"),
      "Contextafbeelding moet uit de vastgelegde broncommit komen");
    assert.ok(contextImageState.complete && contextImageState.width > 0 && contextImageState.height > 0,
      JSON.stringify(contextImageState));
    const contextImageLayout = await contextImage.evaluate(img => ({
      naturalWidth: img.naturalWidth,
      renderedWidth: img.getBoundingClientRect().width
    }));
    assert.ok(contextImageLayout.renderedWidth <= contextImageLayout.naturalWidth + 1,
      "Contextfragmenten mogen op desktop niet groter dan hun bronresolutie worden uitgerekt: " + JSON.stringify(contextImageLayout));
    assert.equal(await firstGroup.locator(".context-fragment").first().locator(".fragment-image-link").getAttribute("href"), contextImageState.src);
    assert.equal(await firstGroup.locator(".context-fragment").first().locator("figcaption a").getAttribute("href"), contextImageState.src);

    const firstQuestionImage = firstGroup.locator(".question-fragment img").first();
    await firstQuestionImage.scrollIntoViewIfNeeded();
    const firstQuestionImageHandle = await firstQuestionImage.elementHandle();
    await page.waitForFunction(img => img.complete && img.naturalWidth > 0,
      firstQuestionImageHandle, { timeout: 30000 });
    await firstQuestionImage.evaluate(img => img.decode());
    const questionImageState = await firstQuestionImage.evaluate(img => ({
      src: img.dataset.snippetRetrySource || img.getAttribute("src"),
      complete: img.complete,
      width: img.naturalWidth,
      height: img.naturalHeight
    }));
    assert.match(questionImageState.src, /selected-question-01-.*\.png$/);
    assert.ok(questionImageState.complete && questionImageState.width > 0 && questionImageState.height > 0,
      JSON.stringify(questionImageState));
    const questionImageLayout = await firstQuestionImage.evaluate(img => ({
      naturalWidth: img.naturalWidth,
      renderedWidth: img.getBoundingClientRect().width
    }));
    assert.ok(questionImageLayout.renderedWidth <= questionImageLayout.naturalWidth + 1,
      "Vraagfragmenten mogen op desktop niet groter dan hun bronresolutie worden uitgerekt: " + JSON.stringify(questionImageLayout));

    // Every snippet frame is white, including the space beside narrower source images.
    const snippetFrameBackgrounds = await firstGroup.locator(".context-fragment, .question-fragment, .snippet-image-viewport").evaluateAll(items =>
      items.map(item => getComputedStyle(item).backgroundColor)
    );
    assert.ok(snippetFrameBackgrounds.length > 0 && snippetFrameBackgrounds.every(color => color === "rgb(255, 255, 255)"),
      "De volledige snippetvlakken en afbeeldingskaders moeten wit zijn: " + JSON.stringify(snippetFrameBackgrounds));

    // The zoom control is shared by all snippets, including fragments in later contexts.
    const snippetZoomInputs = firstGroup.locator("[data-snippet-zoom]");
    assert.ok(await snippetZoomInputs.count() >= 3, "Context- en vraagfragmenten moeten elk een zoomschuif hebben");
    assert.ok((await snippetZoomInputs.evaluateAll(inputs => inputs.map(input => input.value))).every(value => value === "100"),
      "De standaardzoom moet het oorspronkelijke formaat behouden");
    await snippetZoomInputs.first().evaluate(input => {
      input.value = "200";
      input.dispatchEvent(new Event("input", { bubbles: true }));
    });
    assert.ok((await snippetZoomInputs.evaluateAll(inputs => inputs.map(input => input.value))).every(value => value === "200"),
      "Een wijziging van één zoomschuif moet direct alle schuiven in de context synchroniseren");
    assert.ok(await firstGroup.locator(".snippet-caption [data-snippet-zoom]").count() > 0,
      "De compacte zoombediening moet naast de link in het onderschrift staan");
    assert.ok(await firstGroup.locator("[data-snippet-zoom-reset]").count() > 0,
      "Bij iedere zoombediening moet een tekstuele resetactie beschikbaar zijn");
    const maxZoomLayouts = await firstGroup.locator("img[data-snippet-image]").evaluateAll(images =>
      images.map(image => ({
        frameWidth: image.closest("[data-snippet-viewport]")?.clientWidth || 0,
        imageWidth: image.getBoundingClientRect().width,
        styleWidth: image.style.width,
        styleMaxWidth: image.style.maxWidth,
        linkWidth: image.closest(".fragment-image-link")?.getBoundingClientRect().width || null,
        linkStyleWidth: image.closest(".fragment-image-link")?.style.width || "",
        sessionZoom: sessionStorage.getItem("bioscopeExamSnippetZoomV1"),
        loaded: image.complete && image.naturalWidth > 0
      })).filter(item => item.loaded && item.frameWidth > 0)
    );
    assert.ok(maxZoomLayouts.length > 0 && maxZoomLayouts.every(item => Math.abs(item.imageWidth - item.frameWidth) <= 1),
      "De maximale zoom moet elk geladen snippet precies tot de breedte van zijn eigen kader vergroten: " + JSON.stringify(maxZoomLayouts));

    await page.locator("#groupDots .context-dot").nth(groupWithoutPageNumber).click();
    const laterContext = page.locator(".context-group");
    assert.notEqual(await laterContext.getAttribute("data-context-id"), exampleGroupId);
    const laterZoomInputs = laterContext.locator("[data-snippet-zoom]");
    assert.ok(await laterZoomInputs.count() > 0, "Ook een andere context moet zoomschuiven tonen");
    assert.ok((await laterZoomInputs.evaluateAll(inputs => inputs.map(input => input.value))).every(value => value === "200"),
      "Het zoomniveau moet behouden blijven wanneer de leerling naar een andere context gaat");
    await page.locator("#groupDots .context-dot").nth(exampleGroupIndex).click();
    const restoredZoomInputs = firstGroup.locator("[data-snippet-zoom]");
    assert.ok((await restoredZoomInputs.evaluateAll(inputs => inputs.map(input => input.value))).every(value => value === "200"),
      "Hetzelfde zoomniveau moet terugkomen bij terugkeer naar de eerdere context");
    const resetZoomButton = firstGroup.locator(".snippet-caption [data-snippet-zoom-reset]").first();
    assert.ok(await resetZoomButton.count() > 0, "De zoominstelling moet bij de afbeeldinglink een duidelijke resetactie tonen");
    await resetZoomButton.click();
    assert.ok((await firstGroup.locator("[data-snippet-zoom]").evaluateAll(inputs => inputs.map(input => input.value))).every(value => value === "100"),
      "Zoom resetten moet alle schuiven terugzetten op Origineel");
    assert.equal(await firstGroup.locator("[data-snippet-zoom]").first().evaluate(input => sessionStorage.getItem("bioscopeExamSnippetZoomV1")), "100",
      "De reset moet ook de opgeslagen zoominstelling terugzetten");

    assert.equal(await firstQuestionImage.locator("xpath=..").getAttribute("href"), questionImageState.src);
    assert.equal(await firstGroup.locator(".question-fragment").first().locator("figcaption a").getAttribute("href"), questionImageState.src);
    await firstGroup.locator(".context-fragment img, .question-fragment img").evaluateAll(images => Promise.all(images.map(img => new Promise(resolve => {
      img.loading = "eager";
      if (img.complete) return resolve();
      const finish = () => resolve();
      img.addEventListener("load", finish, { once: true });
      img.addEventListener("error", finish, { once: true });
    }))));
    await page.screenshot({ path: "artifacts/examenoefenen-desktop.png", fullPage: true });
    // Capture the untouched initial state on a narrow phone viewport before interaction tests.
    await page.setViewportSize({ width: 390, height: 844 });
    await page.screenshot({ path: "artifacts/examenoefenen-mobiel.png", fullPage: true });
    await page.setViewportSize({ width: 1440, height: 1000 });
    progress("Eerste contextgroep en desktop-/mobielscreenshots gereed.");

    // Review the context group with the most context fragments, not only the first sample.
    const allGroups = await page.evaluate(() => window.BioScopeExam.getFilteredGroups());
    const complexCandidates = allGroups.map((group, index) => ({ ...group, index }))
      .filter(group => group.contextFragmentCount >= 3)
      .sort((a, b) => b.contextFragmentCount - a.contextFragmentCount || b.questionIds.length - a.questionIds.length);
    assert.ok(complexCandidates.length > 0, "De dataset moet contextgroepen met minimaal drie contextfragmenten bevatten");
    const complexGroupMeta = complexCandidates[0];
    await page.locator("#groupDots .context-dot").nth(complexGroupMeta.index).click();
    const complexGroup = page.locator(".context-group");
    assert.equal(await complexGroup.locator(".context-fragment").count(), complexGroupMeta.contextFragmentCount);
    assert.equal(await complexGroup.locator(".question-item").count(), complexGroupMeta.questionIds.length);
    await complexGroup.locator(".context-fragment img, .question-fragment img").evaluateAll(images => Promise.all(images.map(img => new Promise(resolve => {
      img.loading = "eager";
      if (img.complete) return resolve();
      const finish = () => resolve();
      img.addEventListener("load", finish, { once: true });
      img.addEventListener("error", finish, { once: true });
    }))));
    const complexImageAudit = await complexGroup.locator(".context-fragment img, .question-fragment img").evaluateAll(images => images.map(img => ({
      src: img.currentSrc || img.src, alt: img.alt || "",
      naturalWidth: img.naturalWidth, renderedWidth: img.getBoundingClientRect().width,
      loaded: img.complete && img.naturalWidth > 0
    })));
    assert.ok(complexImageAudit.length >= complexGroupMeta.contextFragmentCount);
    assert.ok(complexImageAudit.every(img => img.loaded && img.renderedWidth <= img.naturalWidth + 1),
      "Alle fragmenten in de complexe contextgroep moeten geladen zijn en hun bronresolutie behouden: " + JSON.stringify(complexImageAudit));
    await page.screenshot({ path: "artifacts/examenoefenen-meerfragmenten.png", fullPage: true });
    await page.setViewportSize({ width: 390, height: 844 });
    const complexMobileWidth = await page.evaluate(() => ({
      viewport: window.innerWidth, document: document.documentElement.scrollWidth
    }));
    assert.ok(complexMobileWidth.document <= complexMobileWidth.viewport + 1,
      "Complexe contextgroep veroorzaakt geen horizontale overflow op mobiel: " + JSON.stringify(complexMobileWidth));
    await page.screenshot({ path: "artifacts/examenoefenen-meerfragmenten-mobiel.png", fullPage: true });
    await page.setViewportSize({ width: 1440, height: 1000 });
    progress("Complexe contextgroep en mobiele overflow gecontroleerd.");

    // Also inspect a contrasting group: the fewest available context fragments with a large question set.
    const compactCandidates = allGroups.map((group, index) => ({ ...group, index }))
      .filter(group => group.contextFragmentCount === 2 && group.questionIds.length >= 8)
      .sort((a, b) => b.questionIds.length - a.questionIds.length);
    assert.ok(compactCandidates.length > 0, "De dataset moet ook een contextgroep met het kleinste aanwezige aantal fragmenten en meerdere vragen bevatten");
    const compactGroupMeta = compactCandidates[0];
    await page.locator("#groupDots .context-dot").nth(compactGroupMeta.index).click();
    const compactGroup = page.locator(".context-group");
    assert.equal(await compactGroup.locator(".context-fragment").count(), 2);
    assert.equal(await compactGroup.locator(".question-item").count(), compactGroupMeta.questionIds.length);
    await compactGroup.locator(".context-fragment img, .question-fragment img").evaluateAll(images => Promise.all(images.map(img => new Promise(resolve => {
      img.loading = "eager";
      if (img.complete) return resolve();
      const finish = () => resolve();
      img.addEventListener("load", finish, { once: true });
      img.addEventListener("error", finish, { once: true });
    }))));
    const compactImageAudit = await compactGroup.locator(".context-fragment img, .question-fragment img").evaluateAll(images => images.map(img => ({
      naturalWidth: img.naturalWidth, renderedWidth: img.getBoundingClientRect().width,
      loaded: img.complete && img.naturalWidth > 0
    })));
    assert.ok(compactImageAudit.every(img => img.loaded && img.renderedWidth <= img.naturalWidth + 1),
      "Afbeeldingen in de compacte contextgroep moeten geladen zijn en hun bronresolutie behouden: " + JSON.stringify(compactImageAudit));
    await page.screenshot({ path: "artifacts/examenoefenen-twee-fragmenten.png", fullPage: true });
    await page.setViewportSize({ width: 390, height: 844 });
    const compactMobileWidth = await page.evaluate(() => ({
      viewport: window.innerWidth, document: document.documentElement.scrollWidth
    }));
    assert.ok(compactMobileWidth.document <= compactMobileWidth.viewport + 1,
      "Compacte contextgroep veroorzaakt geen horizontale overflow op mobiel: " + JSON.stringify(compactMobileWidth));
    await page.screenshot({ path: "artifacts/examenoefenen-twee-fragmenten-mobiel.png", fullPage: true });
    await page.setViewportSize({ width: 1440, height: 1000 });
    await page.locator("#groupDots .context-dot").nth(exampleGroupIndex).click();
    progress("Compacte contextgroep en mobiele overflow gecontroleerd.");

    // Check every original PDF reference in all currently published exam records.
    // Audit every selected image in every context group and every question.
    // Keep this inventory audit in the practical browser job so source-link regressions block integration.
    // This verifies the complete source inventory, not only the visual samples below.
    const contextImageUrls = sourceDataset.contextGroups.flatMap(group =>
      group.fragments.map(fragment => fragment.imageUrl));
    const questionImageUrls = sourceDataset.questions.flatMap(question =>
      (question.questionImages || []).map(image => image.url));
    const allImageUrls = [...contextImageUrls, ...questionImageUrls];
    assert.equal(contextImageUrls.length, sourceTotals.contextFragmentCount,
      "Alle contextfragmenten moeten een geselecteerde afbeelding hebben");
    assert.equal(questionImageUrls.length, sourceTotals.questionImageCount,
      "Alle vragen moeten een geselecteerde afbeelding hebben");
    assert.equal(new Set(allImageUrls).size, allImageUrls.length,
      "Elke context- en vraagafbeelding moet een unieke bron-URL hebben");
    assert.ok(allImageUrls.every(url => url.includes(sourceCommitPath)),
      "Alle afbeeldingen moeten uit de vastgelegde Examenverwerker-broncommit komen");
    for (const url of allImageUrls) {
      const verified = verifyPinnedSourceUrl(url);
      assert.ok(verified, "Elke context- en vraagafbeelding moet naar een lokaal verifieerbaar bronbestand verwijzen: " + url);
    }
    progress("Alle " + allImageUrls.length + " context- en vraagafbeeldingen zijn byte-voor-byte tegen de SHA-256 van de exacte broncommit gecontroleerd.");

    const allDocuments = sourceDataset.exams.flatMap(exam => exam.sourceDocuments || []);
    const documentTypes = allDocuments.reduce((counts, doc) => {
      counts[doc.type] = (counts[doc.type] || 0) + 1;
      return counts;
    }, {});
    assert.equal(documentTypes.opgaven, sourceTotals.examCount,
      "Voor ieder gepubliceerd examen moet het originele opgavenboekje beschikbaar zijn");
    assert.equal(documentTypes.correctievoorschrift, sourceTotals.examCount,
      "Voor ieder gepubliceerd examen moet het correctievoorschrift beschikbaar zijn");
    assert.ok(allDocuments.every(doc => {
      if (doc.external === true) {
        return doc.reviewed === true && doc.publisher === "Examenblad.nl" &&
          typeof doc.url === "string" && doc.url.startsWith("https://www.examenblad.nl/");
      }
      if (typeof doc.url === "string" && doc.url) return doc.url.includes(sourceCommitPath);
      return Boolean(
        doc.sha256 &&
        Number.isInteger(Number(doc.sizeBytes)) &&
        Number(doc.sizeBytes) > 0 &&
        Array.isArray(doc.chunks) &&
        doc.chunks.length > 0 &&
        doc.chunks.every(chunk =>
          typeof chunk.url === "string" &&
          chunk.url.includes(sourceCommitPath) &&
          /^[a-f0-9]{64}$/i.test(chunk.sha256 || "") &&
          Number.isInteger(Number(chunk.sizeBytes)) &&
          Number(chunk.sizeBytes) > 0
        )
      );
    }), "Alle PDF's moeten als directe bron of als volledig gehashte chunks aan de vastgelegde broncommit zijn gekoppeld");
    const documentReferences = allDocuments.flatMap(doc =>
      typeof doc.url === "string" && doc.url
        ? [{ filename: doc.filename, type: doc.type, url: doc.url, part: null, external: doc.external === true }]
        : (doc.chunks || []).map((chunk, index) => ({
            filename: doc.filename, type: doc.type, url: chunk.url, part: index + 1, external: false,
            sha256: chunk.sha256, sizeBytes: chunk.sizeBytes
          }))
    );
    assert.ok(documentReferences.length >= allDocuments.length,
      "Elk origineel PDF-document moet ten minste één bereikbare bronverwijzing hebben");

    const externalReferences = documentReferences.filter(reference => reference.external);
    const externalChecks = await Promise.all(externalReferences.map(async reference => {
      const response = await page.request.head(reference.url, { timeout: 15000 });
      return { filename: reference.filename, type: reference.type, status: response.status() };
    }));
    assert.deepEqual(externalChecks.filter(reference => reference.status !== 200), [],
      "Alle handmatig gecontroleerde externe Examenblad-fallbacks moeten bereikbaar zijn");

    for (const doc of allDocuments) {
      if (doc.external === true) continue;
      if (typeof doc.url === "string" && doc.url) {
        const verified = verifyPinnedSourceUrl(doc.url);
        assert.ok(verified, "Directe PDF-bron moet uit de exacte lokale broncommit komen: " + doc.filename);
      } else {
        const chunks = (doc.chunks || []).map(chunk => verifyPinnedSourceUrl(chunk.url));
        assert.ok(chunks.length > 0 && chunks.every(Boolean),
          "Alle PDF-bronchunks moeten uit de exacte lokale broncommit komen: " + doc.filename);
        const digest = createHash("sha256");
        let combinedSize = 0;
        for (let index = 0; index < chunks.length; index++) {
          const chunk = chunks[index];
          const bytes = fs.readFileSync(chunk.localPath);
          assert.equal(chunk.sha256, doc.chunks[index].sha256,
            "Chunkhash wijkt af van documentmetadata: " + doc.filename + " deel " + (index + 1));
          assert.equal(chunk.sizeBytes, Number(doc.chunks[index].sizeBytes),
            "Chunksize wijkt af van documentmetadata: " + doc.filename + " deel " + (index + 1));
          digest.update(bytes);
          combinedSize += bytes.length;
        }
        assert.equal(combinedSize, Number(doc.sizeBytes),
          "Samengestelde PDF-grootte wijkt af van documentmetadata: " + doc.filename);
        assert.equal(digest.digest("hex"), doc.sha256,
          "Samengestelde PDF-hash wijkt af van documentmetadata: " + doc.filename);
      }
    }
    const documentChecks = [
      ...documentReferences.filter(reference => !reference.external).map(reference => ({
        filename: reference.filename,
        type: reference.type,
        part: reference.part,
        status: 200,
        verifiedLocally: true
      })),
      ...externalChecks
    ];
    assert.equal(documentChecks.length, documentReferences.length,
      "Iedere PDF-bronverwijzing moet precies één lokale integriteitscontrole of externe bereikbaarheidscontrole hebben");
    assert.deepEqual(documentChecks.filter(document => document.status !== 200), [],
      "Alle PDF-bronnen moeten lokaal correct zijn of extern bereikbaar blijven");
    progress("Alle " + documentReferences.length + " PDF-bronbestanden en chunks zijn lokaal op omvang en SHA-256 tegen de exacte broncommit gecontroleerd.");

    // The theme filter is applied to questions within context groups.
    const availableThemes = await page.locator("#theme option").evaluateAll(options => options.map(option => option.value));
    assert.ok(availableThemes.includes("Ecologie en ecosystemen"),
      "Het ecologiethema moet in de filteropties staan; gevonden opties: " + JSON.stringify(availableThemes));
    await page.locator("#theme").selectOption("Ecologie en ecosystemen");
    let filtered = await page.evaluate(() => window.BioScopeExam.snapshot());
    assert.ok(filtered.filteredGroups > 0 && filtered.filteredGroups < sourceTotals.contextGroupCount);
    assert.ok(filtered.filteredQuestions > 0 && filtered.filteredQuestions < sourceTotals.questionCount);
    let groups = await page.evaluate(() => window.BioScopeExam.getFilteredGroups());
    assert.ok(groups.every(group => group.themes.every(theme => theme === "Ecologie en ecosystemen")));
    assert.equal(await page.locator(".question-item").evaluateAll(items =>
      items.every(item => item.dataset.theme === "Ecologie en ecosystemen")), true);

    const conceptValues = await page.locator("#concept option").evaluateAll(options =>
      options.map(option => option.value).filter(Boolean));
    assert.ok(conceptValues.length > 0, "De themakeuze moet passende concepten beschikbaar maken");
    await page.locator("#concept").selectOption(conceptValues[0]);
    filtered = await page.evaluate(() => window.BioScopeExam.snapshot());
    groups = await page.evaluate(() => window.BioScopeExam.getFilteredGroups());
    assert.ok(filtered.filteredGroups > 0 && filtered.filteredQuestions > 0);
    assert.ok(groups.every(group => group.concepts.every(concept => concept === conceptValues[0])));
    assert.equal(await page.locator(".question-item").evaluateAll((items, selectedConcept) =>
      items.every(item => item.dataset.concept === selectedConcept), conceptValues[0]), true);

    // All questions, including the 2023 exams, now have a reviewed rubric classification.
    await page.locator("#resetFilters").click();
    const unclassifiedOption = await page.locator("#theme option").evaluateAll(options =>
      options.some(option => option.value === "__unclassified__"));
    assert.equal(unclassifiedOption, false, "Er zijn geen ongeclassificeerde vragen meer; de filteroptie mag daarom ontbreken");
    const classificationTotals = await page.evaluate(async () => {
      const response = await fetch("exam-data/bioscope-examenoefenen.json");
      return (await response.json()).totals;
    });
    assert.equal(classificationTotals.unclassifiedQuestionCount, 0);
    assert.equal(classificationTotals.classifiedQuestionCount + (classificationTotals.noDirectMatchQuestionCount || 0),
      sourceTotals.questionCount, "Iedere vraag moet een directe rubricering of expliciete gemotiveerde niet-match hebben");
    assert.equal(await page.locator(".question-tag.unclassified").count(), 0);
    const noDirectMatchIds = sourceDataset.questions
      .filter(question => question.classification.status === "no_direct_match")
      .map(question => question.id);
    assert.equal(noDirectMatchIds.length, classificationTotals.noDirectMatchQuestionCount || 0);
    for (const questionId of noDirectMatchIds) {
      const groupIndex = sourceDataset.contextGroups.findIndex(group => group.questionIds.includes(questionId));
      assert.ok(groupIndex >= 0, "Een expliciete niet-match moet aan een contextgroep zijn gekoppeld: " + questionId);
      await page.locator("#groupDots .context-dot").nth(groupIndex).click();
      const card = page.locator('.question-item[data-question-id="' + questionId + '"]');
      assert.equal(await card.count(), 1, "De vraag met een expliciete niet-match moet vindbaar zijn: " + questionId);
      assert.equal(await card.locator(".question-tag").filter({hasText:"Geen directe CvTE-koppeling"}).count(), 1,
        "Een expliciete niet-match moet als zodanig herkenbaar blijven voor de leerling: " + questionId);
    }
    await page.locator("#resetFilters").click();

    // Context navigation moves between groups and returns the new context heading to the viewport top.
    await page.locator("#resetFilters").click();
    const firstId = await page.locator(".context-group").getAttribute("data-context-id");
    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
    await page.locator("#nextContext").click();
    const secondId = await page.locator(".context-group").getAttribute("data-context-id");
    assert.notEqual(secondId, firstId);
    assert.match(await page.locator("#contextNavLabel").innerText(), /^Context 2 \//);
    await page.waitForFunction(() => Math.abs(document.querySelector("#contextStage").getBoundingClientRect().top - 18) < 70);
    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
    await page.locator("#previousContext").click();
    assert.equal(await page.locator(".context-group").getAttribute("data-context-id"), firstId);
    await page.waitForFunction(() => Math.abs(document.querySelector("#contextStage").getBoundingClientRect().top - 18) < 70);

    // Context fragments are inserted immediately before the first question they accompany.
    await page.locator("#resetFilters").click();
    await page.locator("#level").selectOption("havo");
    await page.locator("#year").selectOption("2023");
    await page.locator("#period").selectOption("1");
    const orderedGroupIndex = await page.evaluate(() =>
      window.BioScopeExam.getFilteredGroups().findIndex(group => group.id === "02bc2c7b77e88f1a4a02-context-01"));
    assert.ok(orderedGroupIndex >= 0, "De bekende HAVO 2023-I-contextgroep moet beschikbaar zijn");
    await page.locator("#groupDots .context-dot").nth(orderedGroupIndex).click();
    const fragmentSequence = await page.locator(".group-content-sequence [data-sequence-kind]").evaluateAll(items =>
      items.map(item => item.dataset.sequenceKind + (item.dataset.sequenceKind === "question" ? ":" + item.querySelector(".question-heading h3").textContent : "")));
    assert.deepEqual(fragmentSequence, ["context", "question:Vraag 1", "question:Vraag 2", "context", "question:Vraag 3", "question:Vraag 4"],
      "Contextfragment van een volgende examenpagina hoort tussen de voorafgaande en bijbehorende vraagfragmenten");

    // Closed questions are a separate interaction type and retain their answer form.
    await page.locator("#questionType").selectOption("gesloten");
    filtered = await page.evaluate(() => window.BioScopeExam.snapshot());
    assert.ok(filtered.filteredQuestions > 0);
    const closedCard = page.locator('.question-item[data-type="gesloten"]').first();
    assert.ok(await closedCard.count() === 1);
    assert.ok((await closedCard.locator("textarea[data-response]").count()) + (await closedCard.locator("[data-closed-response]").count()) > 0);
    const closedId = await closedCard.getAttribute("data-question-id");
    const closedReveal = closedCard.locator(".show-model");
    const closedCheck = closedCard.locator("[data-check-answer]");
    assert.equal(await closedReveal.isDisabled(), true);
    if (await closedCard.locator("[data-closed-response]").count()) {
      for (const row of await closedCard.locator("[data-closed-response]").all()) await row.locator("[data-closed-choice]").first().check();
      assert.equal(await closedCheck.isDisabled(), false, "Kijk na wordt actief zodra alle onderdelen ingevuld zijn");
      assert.equal(await closedCard.locator("[data-feedback]").isVisible(), false, "Gesloten vragen geven geen directe feedback");
      await closedCheck.click();
      assert.equal(await closedCard.locator("[data-feedback]").isVisible(), true, "Gesloten vraag wordt na Kijk na beoordeeld");
    } else {
      await closedCard.locator("textarea[data-response]").fill("Mijn gesloten antwoord.");
    }
    assert.equal(await closedReveal.isDisabled(), false);
    await closedReveal.click();
    assert.equal(await closedCard.locator(".answer-model").isVisible(), true);
    assert.equal(await closedCard.locator(".answer-model-snippet").count(), 1,
      "Ook een gesloten vraag toont het oorspronkelijke CV-fragment als afbeelding.");
    assert.equal(await closedCard.locator(".answer-model").locator("pre, h5, ul, li").count(), 0,
      "Bij gesloten vragen wordt geen OCR-antwoordtekst getoond.");

    // Partial credit follows the official four-part CV table: three correct items earn one point.
    const partialClosedQuestion = await openQuestionById("havo-2025-t1-q21", "havo", 2025, 1);
    const partialQuestionData = sourceDataset.questions.find(question => question.id === "havo-2025-t1-q21");
    assert.ok(partialQuestionData && Array.isArray(partialQuestionData.closedAnswerCorrectOptions));
    const partialOptions = partialQuestionData.closedAnswerForm.split(/\s+\/\s+/);
    const partialRows = await partialClosedQuestion.locator("[data-closed-response]").all();
    assert.equal(partialRows.length, 4);
    for (let index = 0; index < partialRows.length; index++) {
      const correct = partialQuestionData.closedAnswerCorrectOptions[index];
      const chosen = index === 0 ? partialOptions.find(option => option !== correct) : correct;
      await partialRows[index].locator('[data-closed-choice][value="' + chosen + '"]').check();
    }
    assert.equal(await partialClosedQuestion.locator("[data-feedback]").isVisible(), false);
    await partialClosedQuestion.locator("[data-check-answer]").click();
    assert.match(await partialClosedQuestion.locator("[data-feedback]").innerText(), /3 van 4 onderdelen correct · 1 van 2 punten/);
    assert.equal(await partialRows[0].locator("[data-row-feedback]").innerText(), "Niet correct");
    const partialModelButton = partialClosedQuestion.locator("[data-show-model]");
    assert.equal(await partialModelButton.isDisabled(), false);
    await partialModelButton.click();
    assert.equal(await partialClosedQuestion.locator(".answer-model").isVisible(), true);
    assert.equal(await partialClosedQuestion.locator(".answer-model-snippet").count(), 1,
      "Het antwoordmodel van een meeronderdelenvraag is de officiële CV-snippet.");
    assert.equal(await partialClosedQuestion.locator(".answer-model").locator("pre, h5, ul, li").count(), 0,
      "De OCR-tekst mag niet naast of in plaats van de snippet verschijnen.");
    await partialRows[0].locator('[data-closed-choice][value="' + partialQuestionData.closedAnswerCorrectOptions[0] + '"]').check();
    assert.equal(await partialClosedQuestion.locator("[data-feedback]").isVisible(), false, "Een wijziging heft de vorige beoordeling op");
    assert.equal(await partialModelButton.isDisabled(), true, "Het antwoordmodel wordt weer vergrendeld na een antwoordwijziging");
    assert.equal(await partialClosedQuestion.locator(".answer-model").isVisible(), false, "Een eerder geopend antwoordmodel blijft verborgen tot de volgende controle");
    assert.match(await partialModelButton.innerText(), /Toon antwoordmodel/);
    await partialClosedQuestion.locator("[data-check-answer]").click();
    assert.match(await partialClosedQuestion.locator("[data-feedback]").innerText(), /4 van 4 onderdelen correct · 2 van 2 punten/);
    assert.equal(await partialClosedQuestion.locator(".answer-model").isVisible(), false, "Na opnieuw nakijken verschijnt het antwoordmodel niet vanzelf opnieuw");

    // A reveal flag saved by the previous version must not bypass the new explicit check.
    const staleRevealId = "havo-2024-t1-q08";
    await page.evaluate(questionId => {
      const revealed = JSON.parse(localStorage.getItem("bioScopeExamRevealedV3") || "{}");
      revealed[questionId] = true;
      localStorage.setItem("bioScopeExamRevealedV3", JSON.stringify(revealed));
      const answers = JSON.parse(localStorage.getItem("bioScopeExamAnswersV3") || "{}");
      delete answers[questionId];
      localStorage.setItem("bioScopeExamAnswersV3", JSON.stringify(answers));
    }, staleRevealId);
    await page.reload({waitUntil:"domcontentloaded"});
    await waitForDataset();
    const staleRevealCard = await openQuestionById(staleRevealId, "havo", 2024, 1);
    const staleRevealButton = staleRevealCard.locator("[data-show-model]");
    assert.equal(await staleRevealButton.isDisabled(), true, "Een oude antwoordmodelstatus mag zonder nieuwe beoordeling niet openstaan");
    assert.match(await staleRevealButton.innerText(), /Toon antwoordmodel/);
    assert.equal(await staleRevealCard.locator(".answer-model").isVisible(), false);
    assert.equal(await page.evaluate(id => JSON.parse(localStorage.getItem("bioScopeExamRevealedV3") || "{}")[id] || false, staleRevealId), false,
      "Een oude opgeslagen reveal-status wordt bij het openen van de vraag opgeschoond");
    const staleRevealData = sourceDataset.questions.find(question => question.id === staleRevealId);
    const staleRevealRows = await staleRevealCard.locator("[data-closed-response]").all();
    assert.equal(staleRevealRows.length, staleRevealData.closedAnswerCorrectOptions.length);
    for (let index = 0; index < staleRevealRows.length; index++) {
      await staleRevealRows[index].locator('[data-closed-choice][value="' + staleRevealData.closedAnswerCorrectOptions[index] + '"]').check();
    }
    await staleRevealCard.locator("[data-check-answer]").click();
    assert.equal(await staleRevealCard.locator("[data-feedback]").isVisible(), true);
    assert.equal(await staleRevealCard.locator(".answer-model").isVisible(), false,
      "Een oude opgeslagen status mag het antwoordmodel niet automatisch openen na de nieuwe beoordeling");
    await staleRevealButton.click();
    assert.equal(await staleRevealCard.locator(".answer-model").isVisible(), true,
      "Het antwoordmodel blijft na de beoordeling afzonderlijk te openen");

    // The three VWO 2023 t1 closed-answer forms are preserved from the original question images.
    await page.locator("#resetFilters").click();
    await page.locator("#level").selectOption("vwo");
    await page.locator("#year").selectOption("2023");
    await page.locator("#period").selectOption("1");
    activeExamFilter = "vwo-2023-1";
    const vwo23Groups = await page.evaluate(() => window.BioScopeExam.getFilteredGroups());
    const closedFormGroupIndex = vwo23Groups.findIndex(group =>
      group.questionIds.includes("vwo-2023-t1-q17") &&
      group.questionIds.includes("vwo-2023-t1-q18") &&
      group.questionIds.includes("vwo-2023-t1-q20"));
    assert.ok(closedFormGroupIndex >= 0, "De contextgroep met gesloten vragen 17, 18 en 20 moet beschikbaar zijn");
    await page.locator("#groupDots .context-dot").nth(closedFormGroupIndex).click();
    const expectedForms = {
      "vwo-2023-t1-q17": "periode a / periode b",
      "vwo-2023-t1-q18": "aangeboren / verworven",
      "vwo-2023-t1-q20": "stimulering (+) / remming (−)"
    };
    for (const [questionId, expectedForm] of Object.entries(expectedForms)) {
      const card = page.locator('.question-item[data-question-id="' + questionId + '"]');
      assert.equal(await card.count(), 1);
      assert.equal(await card.locator("[data-closed-response]").count(), questionId.endsWith("q18") || questionId.endsWith("q20") ? 4 : 3,
        questionId + ": aantal invoervelden moet overeenkomen met de bronopgave");
      const optionTexts = await card.locator(".closed-matrix-heading span").evaluateAll(items => items.slice(1).map(item => item.textContent.trim()));
      assert.ok(optionTexts.join(" / ").includes(expectedForm.split(" / ")[0]),
        questionId + ": antwoordopties uit de originele vraag ontbreken");
    }

    // Additional closed answer forms visually verified against the definitive question fragments.
    progress("Filtercontroles gereed; start audit van gesloten antwoordvormen.");
    const additionalClosedForms = [
      ["havo-2024-t1-q08", "havo", 2024, 1, "juist / onjuist", 3],
      ["havo-2024-t1-q11", "havo", 2024, 1, "juist / onjuist", 3],
      ["havo-2024-t1-q25", "havo", 2024, 1, "juist / onjuist", 3],
      ["havo-2024-t1-q44", "havo", 2024, 1, "juist / onjuist", 3],
      ["havo-2024-t2-q08", "havo", 2024, 2, "juist / onjuist", 3],
      ["havo-2024-t2-q14", "havo", 2024, 2, "juist / onjuist", 3],
      ["havo-2024-t2-q17", "havo", 2024, 2, "juist / onjuist", 3],
      ["havo-2024-t2-q28", "havo", 2024, 2, "juist / onjuist", 3],
      ["havo-2026-t1-q02", "havo", 2026, 1, "juist / onjuist", 3],
      ["havo-2026-t1-q12", "havo", 2026, 1, "juist / onjuist", 3],
      ["havo-2026-t1-q36", "havo", 2026, 1, "juist / onjuist", 3],
      ["havo-2026-t2-q06", "havo", 2026, 2, "juist / onjuist", 3],
      ["havo-2026-t2-q19", "havo", 2026, 2, "juist / onjuist", 3],
      ["havo-2026-t2-q22", "havo", 2026, 2, "juist / onjuist", 3],
      ["havo-2026-t2-q24", "havo", 2026, 2, "juist / onjuist", 3],
      ["havo-2026-t2-q38", "havo", 2026, 2, "juist / onjuist", 3],
      ["havo-2026-t2-q40", "havo", 2026, 2, "juist / onjuist", 3],
      ["havo-2026-t2-q45", "havo", 2026, 2, "juist / onjuist", 3],
      ["havo-2026-t2-q15", "havo", 2026, 2, "wel een conclusie / geen conclusie", 3],
      ["havo-2026-t2-q30", "havo", 2026, 2, "juist / onjuist", 3],
      ["vwo-2023-t2-q06", "vwo", 2023, 2, "wel / niet", 4],
      ["vwo-2023-t1-q05", "vwo", 2023, 1, "juist / onjuist", 3],
      ["vwo-2023-t1-q09", "vwo", 2023, 1, "juist / onjuist", 3],
      ["vwo-2023-t1-q10", "vwo", 2023, 1, "juist / onjuist", 3],
      ["vwo-2023-t1-q16", "vwo", 2023, 1, "juist / onjuist", 3],
      ["vwo-2023-t1-q29", "vwo", 2023, 1, "juist / onjuist", 3],
      ["vwo-2023-t1-q33", "vwo", 2023, 1, "juist / onjuist", 3],
      ["vwo-2023-t2-q03", "vwo", 2023, 2, "juist / onjuist", 3],
      ["vwo-2023-t2-q07", "vwo", 2023, 2, "juist / onjuist", 3],
      ["vwo-2023-t2-q25", "vwo", 2023, 2, "juist / onjuist", 3],
      ["vwo-2023-t2-q29", "vwo", 2023, 2, "juist / onjuist", 3],
      ["vwo-2023-t2-q35", "vwo", 2023, 2, "wel / niet", 3],
      ["vwo-2024-t1-q01", "vwo", 2024, 1, "juist / onjuist", 3],
      ["vwo-2024-t1-q07", "vwo", 2024, 1, "juist / onjuist", 3],
      ["vwo-2024-t1-q12", "vwo", 2024, 1, "wel / niet", 3],
      ["vwo-2024-t1-q14", "vwo", 2024, 1, "juist / onjuist", 3],
      ["vwo-2024-t1-q16", "vwo", 2024, 1, "juist / onjuist", 3],
      ["vwo-2024-t1-q21", "vwo", 2024, 1, "juist / onjuist", 3],
      ["vwo-2024-t1-q31", "vwo", 2024, 1, "juist / onjuist", 3],
      ["vwo-2024-t2-q02", "vwo", 2024, 2, "wel / niet", 3],
      ["vwo-2024-t2-q04", "vwo", 2024, 2, "juist / onjuist", 3],
      ["vwo-2024-t2-q12", "vwo", 2024, 2, "juist / onjuist", 3],
      ["vwo-2024-t2-q15", "vwo", 2024, 2, "juist / onjuist", 3],
      ["vwo-2024-t2-q21", "vwo", 2024, 2, "juist / onjuist", 3],
      ["vwo-2024-t2-q26", "vwo", 2024, 2, "wel / niet", 4],
      ["vwo-2024-t2-q30", "vwo", 2024, 2, "juist / onjuist", 3],
      ["vwo-2025-t1-q01", "vwo", 2025, 1, "juist / onjuist", 3],
      ["vwo-2025-t1-q07", "vwo", 2025, 1, "juist / onjuist", 3],
      ["vwo-2025-t1-q12", "vwo", 2025, 1, "wel / niet", 3],
      ["vwo-2025-t1-q14", "vwo", 2025, 1, "juist / onjuist", 3],
      ["vwo-2025-t1-q23", "vwo", 2025, 1, "wel / niet", 4],
      ["vwo-2025-t1-q25", "vwo", 2025, 1, "wel / niet", 3],
      ["vwo-2025-t1-q36", "vwo", 2025, 1, "wel / niet", 4],
      ["vwo-2025-t2-q08", "vwo", 2025, 2, "juist / onjuist", 3],
      ["vwo-2025-t2-q18", "vwo", 2025, 2, "juist / onjuist", 3],
      ["vwo-2025-t2-q26", "vwo", 2025, 2, "juist / onjuist", 3],
      ["vwo-2025-t2-q30", "vwo", 2025, 2, "juist / onjuist", 3],
      ["vwo-2025-t2-q31", "vwo", 2025, 2, "juist / onjuist", 3],
      ["vwo-2025-t2-q32", "vwo", 2025, 2, "juist / onjuist", 3],
      ["vwo-2025-t2-q38", "vwo", 2025, 2, "juist / onjuist", 3],
      ["vwo-2026-t1-q06", "vwo", 2026, 1, "juist / onjuist", 3],
      ["vwo-2026-t1-q38", "vwo", 2026, 1, "juist / onjuist", 3],
      ["vwo-2026-t1-q39", "vwo", 2026, 1, "juist / onjuist", 3],
      ["vwo-2026-t1-q41", "vwo", 2026, 1, "juist / onjuist", 3],
      ["vwo-2026-t2-q09", "vwo", 2026, 2, "juist / onjuist", 3],
      ["vwo-2026-t2-q12", "vwo", 2026, 2, "juist / onjuist", 3],
      ["vwo-2026-t2-q18", "vwo", 2026, 2, "juist / onjuist", 3],
      ["vwo-2026-t2-q26", "vwo", 2026, 2, "juist / onjuist", 3],
      ["vwo-2026-t2-q32", "vwo", 2026, 2, "juist / onjuist", 3],
      ["vwo-2026-t2-q36", "vwo", 2026, 2, "juist / onjuist", 3]
    ];
    let auditedClosedForms = 0;
    for (const [questionId, level, year, period, expectedForm, expectedCount] of additionalClosedForms) {
      progress(`Start antwoordvormcontrole: ${questionId}.`);
      const card = await openQuestionById(questionId, level, year, period);
      progress(`Kaart gevonden voor ${questionId}; controleer vraagtype.`);
      const actualType = await card.getAttribute("data-type");
      progress(`Vraagtype gelezen voor ${questionId}: ${actualType}.`);
      assert.equal(actualType, "gesloten", questionId + " moet als gesloten vraag worden getoond");
      const responseCount = await card.locator("[data-closed-response]").count();
      progress(`Antwoordvelden geteld voor ${questionId}: ${responseCount}.`);
      assert.equal(responseCount, expectedCount,
        questionId + ": ieder genummerd onderdeel krijgt een eigen matrixrij");
      const optionTexts = await card.locator(".closed-matrix-heading span").evaluateAll(items => items.slice(1).map(item => item.textContent.trim()));
      progress(`Antwoordopties gelezen voor ${questionId}: ${optionTexts.join(" / ")}.`);
      for (const part of expectedForm.split(" / ")) {
        assert.ok(optionTexts.includes(part), questionId + ": brongecontroleerde matrixkolom ontbreekt: " + part);
      }
      auditedClosedForms++;
      if (auditedClosedForms % 10 === 0 || auditedClosedForms === additionalClosedForms.length) progress(`Gesloten antwoordvormen gecontroleerd: ${auditedClosedForms}/${additionalClosedForms.length}.`);
      if (questionId === "vwo-2026-t2-q32") {
        const image = card.locator(".question-fragment img").first();
        assert.match(await image.getAttribute("data-snippet-retry-source") || await image.getAttribute("src"), /selected-question-32-f9ffffbe536a\.png$/,
          "VWO 2026-II vraag 32 moet de visueel gecontroleerde volledige selectie gebruiken");
        progress("VWO 2026-II vraag 32: vraagafbeelding expliciet eager laden.");
        await image.evaluate(img => { img.loading = "eager"; });
        await image.scrollIntoViewIfNeeded({ timeout: 15000 });
        progress("VWO 2026-II vraag 32: afbeelding in beeld; start decodering.");
        const specialImageHandle = await image.elementHandle();
        await page.waitForFunction(img => img.complete && img.naturalWidth > 0,
          specialImageHandle, { timeout: 30000 });
        await image.evaluate(async img => {
          let timer;
          try {
            await Promise.race([
              img.decode(),
              new Promise((_, reject) => {
                timer = setTimeout(() => reject(new Error(
                  "Afbeeldingdecode timeout: " + JSON.stringify({
                    src: img.currentSrc || img.src,
                    complete: img.complete,
                    naturalWidth: img.naturalWidth,
                    naturalHeight: img.naturalHeight
                  })
                )), 15000);
              })
            ]);
          } finally {
            clearTimeout(timer);
          }
        });
        progress("VWO 2026-II vraag 32: afbeelding gedecodeerd.");
        const dimensions = await image.evaluate(img => ({ width: img.naturalWidth, height: img.naturalHeight }));
        progress("VWO 2026-II vraag 32: afmetingen gelezen " + JSON.stringify(dimensions) + ".");
        assert.ok(dimensions.width > 500 && dimensions.height > 70,
          "VWO 2026-II vraag 32 moet de drie uitspraken tonen, niet alleen de instructieregel: " + JSON.stringify(dimensions));
      }
    }

    // Source-verified edge cases: three closed VWO 2026 questions, one open VWO response, and image-based HAVO MCQ.
    // Keep the selected exam filters while checking several questions from the same exam.
    // Resetting all filters for every question caused the CI browser run to spend most of
    // its time rebuilding the current published context-group view repeatedly.
    async function openQuestionById(questionId, level, year, period) {
      const nextExamFilter = [level, year, period].join("-");
      if (activeExamFilter !== nextExamFilter) {
        await page.locator("#level").selectOption(level);
        await page.locator("#year").selectOption(String(year));
        await page.locator("#period").selectOption(String(period));
        activeExamFilter = nextExamFilter;
        progress(`Examfilters ingesteld voor ${questionId} (${nextExamFilter}).`);
      }
      const groupIndex = await page.evaluate(id =>
        window.BioScopeExam.getFilteredGroups().findIndex(group => group.questionIds.includes(id)), questionId);
      assert.ok(groupIndex >= 0, "De contextgroep van " + questionId + " moet beschikbaar zijn");
      const currentGroupIndex = await page.evaluate(() => window.BioScopeExam.snapshot().currentIndex);
      progress(`Contextgroep voor ${questionId}: index ${groupIndex}; huidige index ${currentGroupIndex}.`);
      if (currentGroupIndex !== groupIndex) {
        await page.locator("#groupDots .context-dot").nth(groupIndex).click({ timeout: 8000 });
        progress(`Contextgroep geopend voor ${questionId}.`);
      }
      const card = page.locator('.question-item[data-question-id="' + questionId + '"]');
      assert.equal(await card.count(), 1, questionId + " moet precies eenmaal worden getoond");
      return card;
    }

    progress("Gesloten antwoordvormen volledig; start randgevallen en opslagcontroles.");
    for (const [questionId, year, period] of [
      ["vwo-2026-t1-q27", 2026, 1],
      ["vwo-2026-t2-q19", 2026, 2],
      ["vwo-2026-t2-q23", 2026, 2]
    ]) {
      const card = await openQuestionById(questionId, "vwo", year, period);
      assert.equal(await card.getAttribute("data-type"), "gesloten", questionId + " moet als gesloten interactie worden getoond");
      const expectedCount = questionId === "vwo-2026-t1-q27" ? 4 : 3;
      assert.equal(await card.locator("[data-closed-response]").count(), expectedCount,
        questionId + ": ieder genummerd onderdeel moet een eigen antwoordkeuze hebben");
      const optionTexts = await card.locator(".closed-matrix-heading span").evaluateAll(items => items.slice(1).map(item => item.textContent.trim()));
      assert.ok(optionTexts.includes("wel") && optionTexts.includes("geen"),
        questionId + ": de brongecontroleerde antwoordvorm wel / geen ontbreekt");
    }

    const structuredPersistenceCard = await openQuestionById("vwo-2026-t1-q27", "vwo", 2026, 1);
    const structuredFields = structuredPersistenceCard.locator("[data-closed-response]");
    assert.equal(await structuredFields.count(), 4);
    const structuredReveal = structuredPersistenceCard.locator(".show-model");
    const structuredCheck = structuredPersistenceCard.locator("[data-check-answer]");
    assert.equal(await structuredReveal.isDisabled(), true, "Het antwoordmodel blijft vergrendeld voordat de leerling nakijkt");
    for (let i = 0; i < await structuredFields.count(); i++) {
      await structuredFields.nth(i).locator('[data-closed-choice][value="'+(i % 2 === 0 ? "wel" : "geen")+'"]').check();
    }
    assert.equal(await structuredReveal.isDisabled(), true, "Alleen invullen ontgrendelt het antwoordmodel nog niet");
    assert.equal(await structuredCheck.isDisabled(), false, "Kijk na wordt actief zodra alle onderdelen zijn ingevuld");
    await structuredCheck.click();
    assert.equal(await structuredReveal.isDisabled(), false, "Na nakijken wordt het antwoordmodel afzonderlijk beschikbaar");
    assert.equal(await structuredPersistenceCard.locator("[data-feedback]").isVisible(), true);
    await page.reload({ waitUntil: "domcontentloaded" });
    await waitForDataset();
    const restoredStructured = await openQuestionById("vwo-2026-t1-q27", "vwo", 2026, 1);
    assert.deepEqual(await restoredStructured.locator("[data-closed-response]").evaluateAll(rows => rows.map(row => row.querySelector("[data-closed-choice]:checked")?.value || "")),
      ["wel", "geen", "wel", "geen"], "De afzonderlijke antwoorden moeten na verversen behouden blijven");
    assert.equal(await restoredStructured.locator("[data-check-answer]").isDisabled(), false, "De nakijkstatus blijft na verversen bewaard");
    assert.equal(await restoredStructured.locator("[data-feedback]").isVisible(), true, "De beoordeling blijft na verversen zichtbaar");

    await page.setViewportSize({ width: 390, height: 844 });
    const havoThreePart = await openQuestionById("havo-2023-t2-q07", "havo", 2023, 2);
    assert.equal(await havoThreePart.locator("[data-closed-response]").count(), 3,
      "De drie genummerde HAVO-onderdelen krijgen elk een eigen invoerveld");
    assert.equal(await havoThreePart.locator(".closed-matrix-heading span").count(), 4,
      "De drie antwoordcategorieën plus de lege startoptie worden getoond");
    const threePartBounds = await havoThreePart.locator(".closed-response-list").boundingBox();
    assert.ok(threePartBounds && threePartBounds.x >= 0 && threePartBounds.x + threePartBounds.width <= 390,
      "De drieledige invoer blijft binnen de mobiele viewport");
    const mobileDocumentWidth = await page.evaluate(() => document.documentElement.scrollWidth);
    assert.ok(mobileDocumentWidth <= 391, "Gestructureerde invoer veroorzaakt geen horizontale overflow op mobiel");
    await page.screenshot({ path: "artifacts/examenoefenen-gesloten-drie-onderdelen-mobiel.png", fullPage: true });
    const vwoFourPartMobile = await openQuestionById("vwo-2026-t1-q27", "vwo", 2026, 1);
    assert.equal(await vwoFourPartMobile.locator("[data-closed-response]").count(), 4,
      "Ook de vierledige VWO-invoer blijft beschikbaar op mobiel");
    const fourPartBounds = await vwoFourPartMobile.locator(".closed-response-list").boundingBox();
    assert.ok(fourPartBounds && fourPartBounds.x >= 0 && fourPartBounds.x + fourPartBounds.width <= 390,
      "De vierledige invoer blijft binnen de mobiele viewport");
    await page.screenshot({ path: "artifacts/examenoefenen-gesloten-vier-onderdelen-mobiel.png", fullPage: true });
    await page.setViewportSize({ width: 1440, height: 1000 });
    await page.screenshot({ path: "artifacts/examenoefenen-gesloten-vier-onderdelen-desktop.png", fullPage: true });

    const vwo2025t2q24 = await openQuestionById("vwo-2025-t2-q24", "vwo", 2025, 2);
    assert.equal(await vwo2025t2q24.getAttribute("data-type"), "open",
      "VWO 2025-II vraag 24 vereist een inhoudelijke toelichting en moet open worden aangeboden");
    assert.equal(await vwo2025t2q24.locator("textarea[data-response]").count(), 1);
    assert.match(await vwo2025t2q24.locator(".answer-panel h4").innerText(), /^Jouw antwoord$/);

    // Een onvoorwaardelijke CV-aanvullingscorrectie geldt onafhankelijk van
    // een gegeven, goed of fout antwoord. Controleer de scoreberekening zelf.
    const unconditionalScores = await page.evaluate(() => {
      const question = {
        id: "synthetic-score-override",
        interactionType: "meerkeuze",
        maxPoints: 1,
        correctAnswerLetter: "A",
        scoreOverride: {award: "always", scorePoints: 2}
      };
      return [
        window.BioScopeExam.calculateQuestionPoints(question, undefined, undefined),
        window.BioScopeExam.calculateQuestionPoints(question, {choice: "B", checked: true}, 0),
        window.BioScopeExam.calculateQuestionPoints(question, {choice: "A", checked: true}, 1)
      ];
    });
    assert.deepEqual(unconditionalScores, [2, 2, 2],
      "Een bevestigde scorecorrectie levert altijd het vastgestelde aantal punten op, ongeacht het antwoord.");

    const unconditionalMarkup = await page.evaluate(() => window.BioScopeExam.renderQuestion({
      id: "synthetic-score-override-ui",
      number: 5,
      level: "havo",
      year: 2019,
      period: 1,
      interactionType: "meerkeuze",
      options: [{letter: "A"}, {letter: "B"}, {letter: "C"}, {letter: "D"}],
      correctAnswerLetter: "B",
      answerText: "B",
      maxPoints: 2,
      cvMaxPoints: 2,
      scoreOverride: {award: "always", scorePoints: 2},
      questionImages: [],
      sourcePages: [],
      sourceDocuments: [],
      classification: {}
    }, 0));
    assert.match(unconditionalMarkup, /De officiële CV-aanvulling schrijft voor dat altijd 2 scorepunten worden toegekend/);
    assert.doesNotMatch(unconditionalMarkup, /<h5>Officieel antwoordmodel<\/h5><pre>B<\/pre>/,
      "De oude antwoordletter mag niet als juist antwoord worden gepresenteerd bij een onvoorwaardelijke scorecorrectie.");
    assert.match(unconditionalMarkup, /data-show-model(?![^>]*disabled)/,
      "Het scorecorrectie-antwoordmodel moet zonder ingevulde antwoordkeuze kunnen worden geopend.");

    const unconditionalInteraction = await page.evaluate(() => {
      const question = {
        id: "synthetic-cv-a2-always-two",
        number: 5,
        level: "havo",
        year: 2019,
        period: 1,
        interactionType: "meerkeuze",
        options: [{letter: "A"}, {letter: "B"}, {letter: "C"}, {letter: "D"}],
        correctAnswerLetter: "B",
        answerText: "B",
        maxPoints: 2,
        cvMaxPoints: 2,
        scoreOverride: {award: "always", scorePoints: 2},
        questionImages: [],
        sourcePages: [],
        sourceDocuments: [],
        classification: {}
      };
      const stage = document.querySelector("#contextStage");
      const originalHtml = stage.innerHTML;
      stage.innerHTML = window.BioScopeExam.renderQuestion(question, 0);
      window.BioScopeExam.bindQuestionControls({questions: [question]});
      const card = stage.querySelector('[data-question-id="' + question.id + '"]');
      const button = card.querySelector("[data-show-model]");
      const before = {
        answered: window.BioScopeExam.isQuestionAnswered(question),
        buttonDisabled: button.disabled
      };
      button.click();
      const model = card.querySelector(".answer-model");
      const after = {
        visible: !model.hidden,
        text: model.textContent,
        hasOldAnswerLetter: model.textContent.includes("Officieel antwoordmodel") && model.textContent.includes("B")
      };
      stage.innerHTML = originalHtml;
      return {before, after};
    });
    assert.deepEqual(unconditionalInteraction.before, {answered: true, buttonDisabled: false},
      "Een onvoorwaardelijke scorecorrectie geldt ook zonder antwoord als afgehandeld.");
    assert.equal(unconditionalInteraction.after.visible, true,
      "De leerling moet het officiële correctiebericht zonder eerst een antwoord te kiezen kunnen openen.");
    assert.match(unconditionalInteraction.after.text, /altijd 2 scorepunten/);
    assert.equal(unconditionalInteraction.after.hasOldAnswerLetter, false,
      "De oude antwoordletter mag niet alsnog als juist antwoord worden gepresenteerd.");

    const multiAnswerPoints = await page.evaluate(() => {
      const question = {
        id: "synthetic-multiple-correct-mcq",
        interactionType: "meerkeuze",
        correctAnswerLetter: "D",
        correctAnswerLetters: ["D", "B"],
        maxPoints: 2
      };
      return ["B", "D", "A"].map(choice =>
        window.BioScopeExam.calculateQuestionPoints(question, {choice, checked: true}, 0));
    });
    assert.deepEqual(multiAnswerPoints, [2, 2, 0],
      "Bij meerkeuzevragen met twee officiële antwoordletters leveren beide correct de volledige score op");

    const imageMcq = await openQuestionById("havo-2026-t1-q41", "havo", 2026, 1);
    assert.equal(await imageMcq.getAttribute("data-type"), "meerkeuze",
      "HAVO 2026-I vraag 41 bevat beeldopties A-D en moet meerkeuze blijven");
    assert.equal(await imageMcq.locator("[data-choice-radio]").count(), 4,
      "Beeld-meerkeuze zonder tekstopties moet vier letterknoppen A-D tonen");
    assert.equal(await imageMcq.locator(".answer-option-letter").allTextContents().then(values => values.join("")), "ABCD",
      "De beeld-meerkeuze toont uitsluitend de antwoordletters");
    assert.equal(await imageMcq.locator("[data-feedback]").count(), 0);
    const imageMcqB = imageMcq.locator('.answer-option:has(input[data-choice-radio][value="B"])');
    await imageMcq.locator('input[data-choice-radio][value="B"]').check();
    assert.equal(await imageMcqB.evaluate(option => option.classList.contains("is-correct")), false,
      "Ook een beeld-meerkeuze blijft neutraal tot Kijk na");
    await imageMcq.locator("[data-check-answer]").click();
    assert.equal(await imageMcqB.evaluate(option => option.classList.contains("is-correct")), true,
      "Het juiste beeldantwoord wordt na Kijk na groen");

    progress("Gesloten/open vraagtypen en mobiele invoer gecontroleerd.");

    // Multiple-choice answer selection is saved and feedback is shown.
    await page.locator("#resetFilters").click();
    await page.locator("#questionType").selectOption("meerkeuze");
    const mcqGroupIndex = await page.evaluate(() =>
      window.BioScopeExam.getFilteredGroups().findIndex(group => group.types.includes("meerkeuze")));
    assert.ok(mcqGroupIndex >= 0);
    await page.locator("#groupDots .context-dot").nth(mcqGroupIndex).click();
    const mcqCard = page.locator('.question-item[data-type="meerkeuze"]').first();
    const mcqId = await mcqCard.getAttribute("data-question-id");
    assert.equal(await mcqCard.locator(".answer-option-text").count(), 0,
      "Meerkeuzeopties tonen geen antwoordteksten naast de examenafbeelding");
    assert.ok(await mcqCard.locator('input[type="radio"][data-choice-radio]').count() >= 3,
      "Meerkeuzevragen bieden uitsluitend letterknoppen als antwoordbediening");
    const visibleChoiceLabels = await mcqCard.locator(".answer-option").allTextContents();
    assert.ok(visibleChoiceLabels.every(label => /^[A-F]$/.test(label.trim())),
      "De antwoordknoppen bevatten uitsluitend letters A–F");
    assert.equal(await mcqCard.locator("[data-feedback]").count(), 0);
    const mcqData = sourceDataset.questions.find(question => question.id === mcqId);
    const mcqCorrectLetters = Array.isArray(mcqData.correctAnswerLetters) && mcqData.correctAnswerLetters.length
      ? mcqData.correctAnswerLetters : [mcqData.correctAnswerLetter].filter(Boolean);
    assert.ok(mcqCorrectLetters.length, "De automatische MCQ-controle heeft een officiële antwoordsleutel");
    const mcqSelectedInput = mcqCard.locator('input[type="radio"][data-choice-radio]').first();
    const mcqSelectedLetter = await mcqSelectedInput.getAttribute("value");
    const mcqSelectedOption = mcqSelectedInput.locator("xpath=..");
    await mcqSelectedInput.check();
    assert.equal(await mcqSelectedOption.evaluate(option => option.classList.contains("is-correct") || option.classList.contains("is-incorrect")), false,
      "De gekozen optie blijft neutraal tot controle");
    assert.equal(await mcqCard.locator("[data-check-answer]").isDisabled(), false);
    await mcqCard.locator("[data-check-answer]").click();
    const selectedIsCorrect = mcqCorrectLetters.includes(mcqSelectedLetter);
    assert.equal(await mcqSelectedOption.evaluate(option => option.classList.contains("is-correct")), selectedIsCorrect,
      "Na controle krijgt de gekozen optie de kleur die bij het nakijkresultaat hoort");
    assert.equal(await mcqSelectedOption.evaluate(option => option.classList.contains("is-incorrect")), !selectedIsCorrect);
    assert.equal(await mcqCard.locator(".answer-option.is-correct").count(), mcqCorrectLetters.length,
      "Alle goede antwoorden worden groen gemarkeerd");
    await page.reload({ waitUntil: "domcontentloaded" });
    await waitForDataset();
    await page.locator("#groupDots .context-dot").nth(mcqGroupIndex).click();
    const restoredMcq = page.locator('.question-item[data-type="meerkeuze"][data-question-id="' + mcqId + '"]');
    assert.equal(await restoredMcq.count(), 1);
    const restoredChoiceInput = restoredMcq.locator('input[data-choice-radio]:checked');
    const restoredChoice = await restoredChoiceInput.getAttribute("value");
    assert.ok(restoredChoice, "De gekozen meerkeuzeletter moet bewaard blijven na verversen");
    const restoredChoiceOption = restoredChoiceInput.locator("xpath=..");
    assert.equal(await restoredChoiceOption.evaluate(option => option.classList.contains("is-correct")), mcqCorrectLetters.includes(restoredChoice),
      "De beoordeelde kleurfeedback blijft na verversen behouden");
    assert.equal(await restoredMcq.locator(".answer-option.is-correct").count(), mcqCorrectLetters.length);

    const mcqWithoutExtractedOptions = await openQuestionById("havo-2026-t1-q41", "havo", 2026, 1);
    assert.equal(await mcqWithoutExtractedOptions.locator('input[data-choice-radio]').count(), 4,
      "Een meerkeuzevraag zonder uitgelezen opties toont vier letterknoppen en geen tekstveld");

    // A multiple-choice correction key is also shown as the original CV image, never as OCR text.
    const keyedMcqQuestion = sourceDataset.questions.find(question =>
      question.interactionType === "meerkeuze" &&
      Array.isArray(question.correctAnswerLetters) && question.correctAnswerLetters.length > 0 &&
      Array.isArray(question.options) && question.options.length > 0);
    assert.ok(keyedMcqQuestion, "Er is een meerkeuzevraag met een gecontroleerde antwoordsleutel beschikbaar.");
    const keyedMcqCard = await openQuestionById(
      keyedMcqQuestion.id, keyedMcqQuestion.level, keyedMcqQuestion.year, keyedMcqQuestion.period);
    const keyedMcqAnswer = keyedMcqQuestion.correctAnswerLetters[0];
    await keyedMcqCard.locator('input[data-choice-radio][value="' + keyedMcqAnswer + '"]').check();
    await keyedMcqCard.locator("[data-check-answer]").click();
    const keyedMcqReveal = keyedMcqCard.locator("[data-show-model]");
    assert.equal(await keyedMcqReveal.isDisabled(), false, "Na nakijken is het MCQ-antwoordmodel beschikbaar.");
    await keyedMcqReveal.click();
    const keyedMcqSnippet = keyedMcqCard.locator(".answer-model-snippet");
    assert.equal(await keyedMcqSnippet.count(), 1, "Een MCQ toont de officiële correctievoorschrift-snippet als afbeelding.");
    const keyedMcqSnippetUrl = new URL(await keyedMcqSnippet.getAttribute("src"), "http://127.0.0.1:8000");
    const keyedMcqLevel = keyedMcqQuestion.level === "havo" ? "ha" : "vw";
    const keyedMcqYear = String(keyedMcqQuestion.year).slice(-2);
    assert.match(keyedMcqSnippetUrl.pathname,
      new RegExp("cv-" + keyedMcqLevel + keyedMcqYear + "t" + keyedMcqQuestion.period + "-mcq-" + keyedMcqQuestion.number + "\\.jpg$"));
    await page.waitForFunction(questionId => {
      const image=document.querySelector('.question-item[data-question-id="' + questionId + '"] .answer-model-snippet');
      return Boolean(image && image.complete && image.naturalWidth > 0);
    }, keyedMcqQuestion.id);
    assert.equal(await keyedMcqCard.locator(".answer-model").locator("pre, h5, ul, li").count(), 0,
      "Bij MCQ mag de OCR-antwoordletter niet worden getoond.");

    // Open questions show only the generated CV image, and only after an explicit click.
    await page.locator("#resetFilters").click();
    activeExamFilter = null;
    const openCard = await openQuestionById("havo-2024-t2-q03", "havo", 2024, 2);
    assert.equal(await openCard.getAttribute("data-type"), "open");
    const reveal = openCard.locator(".show-model");
    const responseField = openCard.locator("textarea[data-response]");
    const model = openCard.locator(".answer-model");
    assert.equal(await reveal.count(), 1, "Een open vraag zonder uitwerkbijlage krijgt een antwoordmodelknop");
    assert.equal(await reveal.isDisabled(), true, "Een leeg antwoordvak houdt de knop vergrendeld");
    assert.equal(await model.isVisible(), false, "Het antwoordmodel blijft verborgen voordat de leerling klikt");
    await responseField.fill("   ");
    assert.equal(await reveal.isDisabled(), true, "Alleen witruimte geldt niet als ingevuld antwoord");
    await responseField.fill("Mijn uitgewerkte antwoord.");
    assert.equal(await reveal.isDisabled(), false, "Een inhoudelijk ingevuld antwoordvak activeert de knop");
    assert.equal(await model.isVisible(), false, "Het invullen van het antwoordvak toont het model nog niet automatisch");
    await reveal.click();
    assert.equal(await model.isVisible(), true, "Het antwoordmodel verschijnt pas na de klik");
    const answerSnippet = model.locator("img.answer-model-snippet");
    assert.equal(await answerSnippet.count(), 1, "Het antwoordmodel bestaat uitsluitend uit de gegenereerde snippet-afbeelding");
    const answerSnippetUrl = new URL(await answerSnippet.getAttribute("src"), "http://127.0.0.1:8000");
    assert.match(answerSnippetUrl.pathname, /cv-ha24t2-open-3\.jpg$/);
    assert.equal(answerSnippetUrl.searchParams.get("v"), sourceDataset.dataVersion + "-2026-12-20-2",
      "CV-snippets moeten bij een nieuwe dataset- of renderer-versie een nieuwe cache-URL krijgen.");
    await page.waitForFunction(() => {
      const image=document.querySelector('.question-item[data-question-id="havo-2024-t2-q03"] .answer-model-snippet');
      return Boolean(image && image.complete && image.naturalWidth>0);
    });
    assert.equal(await model.locator("pre, h5, ul, li").count(), 0, "OCR-antwoordtekst wordt niet getoond");
    assert.equal(await model.locator(".self-score").count(), 1, "De bestaande zelfscorefunctie blijft behouden");
    assert.deepEqual(await model.locator("[data-score-value]").allTextContents(), ["0", "1"],
      "Bij een vraag van één punt zijn de knoppen 0 en 1 beschikbaar");
    assert.equal(await model.locator("[data-score-value][aria-pressed='true']").count(), 0,
      "Zonder opgeslagen beoordeling is nog geen scoreknop geselecteerd");
    assert.match(await model.innerText(), /Maximumscore:/, "De maximale score blijft beschikbaar naast het snippet");

    // Handmatige scores krijgen een knop per heel punt tot en met de maximumscore.
    const manualScoreCard=await openQuestionById("havo-2024-t1-q13", "havo", 2024, 1);
    const manualScoreData=sourceDataset.questions.find(question=>question.id==="havo-2024-t1-q13");
    assert.equal(manualScoreData.maxPoints, 3);
    await manualScoreCard.locator("textarea[data-response]").fill("Mijn antwoord voor de scoreknoppentest.");
    await manualScoreCard.locator("[data-show-model]").click();
    const manualScoreModel=manualScoreCard.locator(".answer-model");
    const scoreButtons=manualScoreModel.locator("[data-score-value]");
    assert.deepEqual(await scoreButtons.allTextContents(), ["0","1","2","3"],
      "De scorekeuzes lopen van nul tot de maximumscore");
    assert.equal(await manualScoreModel.locator("[data-score-clear]").isVisible(), false,
      "Wissen is verborgen zolang er nog geen score is vastgelegd");
    await scoreButtons.nth(2).click();
    assert.equal(await scoreButtons.nth(2).getAttribute("aria-pressed"), "true");
    assert.equal(await manualScoreModel.locator("[data-score-value][aria-pressed='true']").count(), 1,
      "Er kan precies één score tegelijk geselecteerd zijn");
    assert.equal(await page.evaluate(id=>JSON.parse(localStorage.getItem("bioScopeExamScoresV3")||"{}")[id],manualScoreData.id),2,
      "De gekozen score wordt direct opgeslagen");
    assert.equal(await manualScoreModel.locator("[data-score-clear]").isVisible(), true);
    assert.equal(await manualScoreModel.locator("[data-score-clear]").innerText(), "Wissen");
    await manualScoreModel.locator("[data-score-clear]").click();
    assert.equal(await manualScoreModel.locator("[data-score-value][aria-pressed='true']").count(), 0,
      "Wissen verwijdert de selectie");
    assert.equal(await manualScoreModel.locator("[data-score-clear]").isVisible(), false);
    await scoreButtons.nth(3).click();
    assert.equal(await scoreButtons.nth(3).getAttribute("aria-pressed"), "true");

    await page.reload({ waitUntil: "domcontentloaded" });
    await waitForDataset();
    activeExamFilter=null;
    const restoredManualScore=await openQuestionById("havo-2024-t1-q13","havo",2024,1);
    assert.equal(await restoredManualScore.locator(".answer-model").isVisible(), true);
    assert.equal(await restoredManualScore.locator("[data-score-value][aria-pressed='true']").innerText(),"3",
      "De handmatig gekozen score blijft na verversen geselecteerd");
    assert.equal(await page.evaluate(id=>JSON.parse(localStorage.getItem("bioScopeExamScoresV3")||"{}")[id],manualScoreData.id),3);

    await page.reload({ waitUntil: "domcontentloaded" });
    await waitForDataset();
    activeExamFilter = null;
    const restoredOpen = await openQuestionById("havo-2024-t2-q03", "havo", 2024, 2);
    assert.equal(await restoredOpen.locator("textarea[data-response]").inputValue(), "Mijn uitgewerkte antwoord.");
    assert.equal(await restoredOpen.locator(".answer-model").isVisible(), true,
      "Een eerder door de leerling geopend antwoordmodel blijft na verversen hersteld");
    const restoredSnippetUrl = new URL(await restoredOpen.locator(".answer-model-snippet").getAttribute("src"), "http://127.0.0.1:8000");
    assert.match(restoredSnippetUrl.pathname, /cv-ha24t2-open-3\.jpg$/);
    assert.equal(restoredSnippetUrl.searchParams.get("v"), sourceDataset.dataVersion + "-2026-12-20-2");

    // A one-line answer at the bottom of its source-page layout must not inherit
    // a large blank area from the remaining PDF page.
    await page.locator("#resetFilters").click();
    activeExamFilter = null;
    const compactSnippetCard = await openQuestionById("vwo-2023-t2-q05", "vwo", 2023, 2);
    await compactSnippetCard.locator("textarea[data-response]").fill("crossing-over");
    await compactSnippetCard.locator(".show-model").click();
    const compactSnippet = compactSnippetCard.locator(".answer-model-snippet");
    await page.waitForFunction(() => {
      const image=document.querySelector('.question-item[data-question-id="vwo-2023-t2-q05"] .answer-model-snippet');
      return Boolean(image && image.complete && image.naturalWidth>0);
    });
    const compactSnippetDimensions = await compactSnippet.evaluate(image => ({
      width:image.naturalWidth, height:image.naturalHeight
    }));
    assert.ok(compactSnippetDimensions.width / compactSnippetDimensions.height > 8,
      "Een kort antwoordmodel moet strak worden uitgesneden zonder grote witte onderruimte: " +
      JSON.stringify(compactSnippetDimensions));

    // Relevant official correction-scheme amendments are rendered as a second image snippet.
    const amendedOpenQuestions=sourceDataset.questions.filter(question =>
      question.interactionType==="open" &&
      /\baanvulling(?:\s*\([^)]*\))?\s*:/i.test(question.answerText||"") &&
      sourceDataset.exams.find(exam=>exam.examId===question.examId)?.sourceDocuments
        .some(document=>document.type==="aanvulling_correctievoorschrift"));
    for (const requiredId of ["havo-2026-t1-q16", "vwo-2024-t1-q32"]) {
      assert.ok(amendedOpenQuestions.some(question => question.id===requiredId),
        requiredId+": de toepasselijke CV-aanvulling moet als afbeelding worden getoond");
    }
    for (const amendedQuestion of amendedOpenQuestions) {
      const amendedCard=await openQuestionById(
        amendedQuestion.id, amendedQuestion.level, amendedQuestion.year, amendedQuestion.period);
      const amendedResponse=amendedCard.locator("textarea[data-response]");
      const amendedReveal=amendedCard.locator(".show-model");
      assert.equal(await amendedReveal.isDisabled(), true);
      await amendedResponse.fill("Mijn antwoord op de aangevulde vraag.");
      assert.equal(await amendedReveal.isDisabled(), false);
      await amendedReveal.click();
      const amendmentImages=amendedCard.locator(".answer-model-snippet");
      assert.equal(await amendmentImages.count(), 2,
        amendedQuestion.id+": hoofdantwoord en relevante CV-aanvulling moeten als afbeeldingen verschijnen");
      const amendmentSnippetUrl = new URL(await amendmentImages.nth(1).getAttribute("src"), "http://127.0.0.1:8000");
      assert.match(amendmentSnippetUrl.pathname, /-amendment\.jpg$/);
      assert.equal(amendmentSnippetUrl.searchParams.get("v"), sourceDataset.dataVersion + "-2026-12-20-2",
        amendedQuestion.id + ": aanvullingssnippets moeten dezelfde cacheversie gebruiken.");
      await page.waitForFunction(questionId => {
        const card=document.querySelector('.question-item[data-question-id="'+questionId+'"]');
        const images=card?[...card.querySelectorAll(".answer-model-snippet")]:[];
        return images.length===2&&images.every(image=>image.complete&&image.naturalWidth>0);
      }, amendedQuestion.id);
      assert.equal(await amendedCard.locator(".answer-model").locator("pre, h5, ul, li").count(), 0,
        amendedQuestion.id+": ook bij een CV-aanvulling mag geen OCR-antwoordtekst worden getoond");
      assert.equal(await amendedCard.locator(".answer-model .self-score").count(), 1,
        amendedQuestion.id+": de zelfscore blijft beschikbaar naast de snippet-afbeeldingen");
    }

    // Een open vraag met een volledige uitwerkbijlage krijgt ook de eigen CV-snippet.
    const worksheetQuestion=sourceDataset.questions.find(question =>
      question.examId==="havo-2025-t1" && question.interactionType==="open");
    assert.ok(worksheetQuestion, "HAVO 2025-I bevat een open vraag voor de uitwerkbijlage-regressietest");
    const worksheetCard=await openQuestionById(worksheetQuestion.id, "havo", 2025, 1);
    const worksheetReveal=worksheetCard.locator(".show-model");
    assert.equal(await worksheetReveal.count(), 1,
      "Ook bij een examen met uitwerkbijlage moet iedere vraag een antwoordmodelknop krijgen.");
    assert.equal(await worksheetReveal.isDisabled(), true,
      "De antwoordmodelknop voor een open vraag blijft uitgeschakeld zolang het antwoord leeg is.");
    await worksheetCard.locator("textarea[data-response]").fill("Mijn antwoord staat in de uitwerkbijlage.");
    assert.equal(await worksheetReveal.isDisabled(), false,
      "Een ingevuld antwoord activeert de CV-snippet, ook wanneer er een uitwerkbijlage is.");
    await worksheetReveal.click();
    assert.equal(await worksheetCard.locator(".answer-model").isVisible(), true);
    const worksheetSnippet=worksheetCard.locator(".answer-model-snippet");
    assert.equal(await worksheetSnippet.count(), 1,
      "Ook de open vraag met uitwerkbijlage toont het oorspronkelijke CV-fragment.");
    await page.waitForFunction(questionId => {
      const image=document.querySelector('.question-item[data-question-id="' + questionId + '"] .answer-model-snippet');
      return Boolean(image && image.complete && image.naturalWidth > 0);
    }, worksheetQuestion.id);
    assert.equal(await worksheetCard.locator(".answer-model").locator("pre, h5, ul, li").count(), 0,
      "Ook bij een uitwerkbijlage wordt geen OCR-antwoordtekst getoond.");
    await openQuestionById("havo-2024-t2-q03", "havo", 2024, 2);

    progress("Opslag en feedback voor meerkeuze/open vragen gecontroleerd.");

    // Original examination documents, correction models, supplements and appendices remain available.
    const examLink = restoredOpen.locator('.question-source a[href*=".pdf"]').first();
    const examHref = await examLink.getAttribute("href");
    assert.match(examHref, /^https:\/\/raw\.githubusercontent\.com\//);
    const examResponse = await page.request.get(examHref.split("#")[0]);
    assert.equal(examResponse.status(), 200, "Het officiële examenmateriaal moet bereikbaar zijn");
    const examPdfBytes = await examResponse.body();
    assert.equal(examPdfBytes.subarray(0, 5).toString("ascii"), "%PDF-", "De gekoppelde bron moet daadwerkelijk een PDF-bestand zijn");

    await page.locator("#resetFilters").click();
    await page.locator("#level").selectOption("havo");
    await page.locator("#year").selectOption("2025");
    await page.locator("#period").selectOption("1");
    assert.ok(await page.locator('a:has-text("Volledige uitwerkbijlage (PDF)")').count() > 0,
      "De uitwerkbijlage van havo 2025-I moet beschikbaar blijven");
    await page.locator("#resetFilters").click();
    await page.locator("#level").selectOption("havo");
    await page.locator("#year").selectOption("2026");
    await page.locator("#period").selectOption("1");
    const havo2026Supplement = sourceDataset.exams
      .find(exam => exam.examId === "havo-2026-t1")
      ?.sourceDocuments?.find(document => document.type === "aanvulling_correctievoorschrift");
    assert.ok(havo2026Supplement?.url || havo2026Supplement?.chunks?.length,
      "De officiële CV-aanvulling van havo 2026-I moet als gecontroleerde interne bron beschikbaar blijven");
    assert.equal(await page.locator('.question-source a:has-text("Aanvulling correctievoorschrift")').count(), 0,
      "De volledige CV-aanvulling wordt niet als losse PDF-link aan leerlingen getoond; de relevante afbeelding verschijnt bij het antwoordmodel.");

    // A learner session stored by Supabase must be restored after the module is
    // reopened. This uses a separate isolated browser context and mocked Auth /
    // REST endpoints so the test cannot change any real learner account.
    const sessionContext = await browser.newContext({ viewport: { width: 1440, height: 1000 } });
    const sessionPageErrors = [];
    const sessionUserId = "d9f4e3b2-7a61-4c80-9b21-4fdcbe9a0182";
    const sessionUser = {
      id: sessionUserId,
      aud: "authenticated",
      role: "authenticated",
      email: "test-learner@learners.bioscope.invalid",
      app_metadata: { provider: "email", providers: ["email"], bioscope_account_type: "learner" },
      user_metadata: {},
      created_at: "2026-01-01T00:00:00.000Z",
      updated_at: "2026-01-01T00:00:00.000Z"
    };
    const storedSession = {
      access_token: "bioscope-browser-test-access-token",
      refresh_token: "bioscope-browser-test-refresh-token",
      token_type: "bearer",
      expires_in: 3600,
      expires_at: Math.floor(Date.now() / 1000) + 3600,
      user: sessionUser
    };
    const sessionCorsHeaders = {
      "Access-Control-Allow-Origin": "*",
      "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
      "Access-Control-Allow-Headers": "apikey,authorization,content-type,x-client-info,prefer"
    };
    const mockSessionEndpoint = async (route, body, contentType = "application/json") => {
      if (route.request().method() === "OPTIONS") {
        await route.fulfill({ status: 204, headers: sessionCorsHeaders });
        return;
      }
      await route.fulfill({
        status: 200,
        headers: { ...sessionCorsHeaders, "Content-Type": contentType },
        body: JSON.stringify(body)
      });
    };
    await sessionContext.route("https://xhlkjruauimxrjyvqiac.supabase.co/auth/v1/user**",
      route => mockSessionEndpoint(route, sessionUser));
    await sessionContext.route("https://xhlkjruauimxrjyvqiac.supabase.co/rest/v1/bioscope_learner_profiles**",
      route => mockSessionEndpoint(route, { user_id: sessionUserId }, "application/vnd.pgrst.object+json"));
    await sessionContext.route("https://xhlkjruauimxrjyvqiac.supabase.co/rest/v1/bioscope_learner_progress**",
      route => mockSessionEndpoint(route, []));
    const sessionPage = await sessionContext.newPage();
    sessionPage.on("pageerror", error => sessionPageErrors.push(error.message));
    await sessionPage.goto("http://127.0.0.1:8000/examenoefenen.html", { waitUntil: "domcontentloaded" });
    await sessionPage.waitForFunction(expected =>
      window.BioScopeExam?.snapshot().totalQuestions === expected, sourceTotals.questionCount);
    // Seed storage once after the page is loaded. Later reloads/new tabs must
    // recover the same stored value without re-seeding it.
    await sessionPage.evaluate(({ key, value }) => {
      localStorage.setItem(key, JSON.stringify(value));
    }, { key: "bioscope-learner-auth", value: storedSession });
    await sessionPage.reload({ waitUntil: "domcontentloaded" });
    const waitForRestoredLearnerSession = async targetPage => {
      await targetPage.waitForFunction(() => {
        const signedIn=document.querySelector("#learnerSignedIn");
        const actions=document.querySelector("#learnerAccountActions");
        return signedIn && !signedIn.hidden && actions && actions.hidden;
      });
      await targetPage.waitForFunction(expected =>
        window.BioScopeExam?.snapshot().totalQuestions === expected, sourceTotals.questionCount);
    };
    await waitForRestoredLearnerSession(sessionPage);
    assert.match(await sessionPage.locator("#learnerAccountStatus").innerText(), /voortgang is gesynchroniseerd/i);
    assert.ok(await sessionPage.evaluate(() => localStorage.getItem("bioscope-learner-auth")),
      "De Supabase-sessie blijft persistent opgeslagen in localStorage");
    await sessionPage.close();
    const reopenedSessionPage = await sessionContext.newPage();
    reopenedSessionPage.on("pageerror", error => sessionPageErrors.push(error.message));
    await reopenedSessionPage.goto("http://127.0.0.1:8000/examenoefenen.html", { waitUntil: "domcontentloaded" });
    await waitForRestoredLearnerSession(reopenedSessionPage);
    assert.equal(sessionPageErrors.length, 0,
      "Het herstellen van een bestaande leerlinglogin mag geen browserfouten opleveren: " +
      sessionPageErrors.join(" | "));
    await sessionContext.close();

    // Responsive layout must not introduce horizontal page overflow.
    await page.locator("#resetFilters").click();
    await page.locator("#groupDots .context-dot").first().click();
    await page.setViewportSize({ width: 390, height: 844 });
    const overflow = await page.evaluate(() => ({
      viewport: window.innerWidth,
      document: document.documentElement.scrollWidth
    }));
    assert.ok(overflow.document <= overflow.viewport + 1, JSON.stringify(overflow));

    progress("Bron-PDF, uitwerkbijlage, aanvulling en responsive layout gecontroleerd.");
    assert.deepEqual(pageErrors, [], "Browserconsole bevat fouten: " + pageErrors.join(" | "));
    console.log(JSON.stringify({
      result: "PASS",
      totalExams: sourceTotals.examCount,
      totalQuestions: sourceTotals.questionCount,
      totalContextGroups: sourceTotals.contextGroupCount,
      contextFragments: sourceTotals.contextFragmentCount,
      classifiedQuestions: sourceTotals.classifiedQuestionCount,
      unclassified2023Questions: 0,
      contextImage: contextImageState,
      questionImage: questionImageState,
      imageLayout: { context: contextImageLayout, question: questionImageLayout },
      complexGroup: {
        id: complexGroupMeta.id, examId: complexGroupMeta.examId, title: complexGroupMeta.title,
        contextFragments: complexGroupMeta.contextFragmentCount, questions: complexGroupMeta.questionIds.length,
        questionNumbers: complexGroupMeta.questionNumbers, imageCount: complexImageAudit.length,
        mobileWidth: complexMobileWidth
      },
      compactGroup: {
        id: compactGroupMeta.id, examId: compactGroupMeta.examId, title: compactGroupMeta.title,
        contextFragments: compactGroupMeta.contextFragmentCount, questions: compactGroupMeta.questionIds.length,
        questionNumbers: compactGroupMeta.questionNumbers, imageCount: compactImageAudit.length,
        mobileWidth: compactMobileWidth
      },
      checkedSourcePdfs: documentChecks.length,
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
