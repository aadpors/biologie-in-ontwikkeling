const { chromium } = require("playwright");
const assert = require("node:assert/strict");

(async () => {
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({ acceptDownloads: true });
  const page = await context.newPage();
  const pageErrors = [];
  const consoleErrors = [];
  const failedRequests = [];
  const httpErrors = [];
  const nonReadRequests = [];
  page.on("pageerror", error => pageErrors.push(error.message));
  page.on("console", message => {
    if (message.type() === "error") consoleErrors.push(message.text());
  });
  page.on("requestfailed", request => failedRequests.push({
    url: request.url(),
    error: request.failure()?.errorText || "unknown"
  }));
  page.on("response", response => {
    if (response.status() >= 400) httpErrors.push({
      url: response.url(),
      status: response.status()
    });
  });
  page.on("request", request => {
    if (!["GET", "OPTIONS"].includes(request.method())) {
      nonReadRequests.push(request.method() + " " + request.url());
    }
  });

  try {
    await page.goto("http://127.0.0.1:8000/ai-exam-bundles/review.html", { waitUntil: "domcontentloaded" });
    try {
      await page.waitForFunction(() =>
        ["Acht bronbundels gecontroleerd", "Bronreview geblokkeerd"].includes(
          document.querySelector("#loadState")?.textContent
        ),
        null,
        { timeout: 60000 }
      );
    } catch (error) {
      const diagnostics = await page.locator("#loadState, #loadDetail, #globalState")
        .evaluateAll(nodes => nodes.map(node => ({ id: node.id, text: node.textContent })));
      throw new Error("Bronreviewpagina gaf binnen 60 seconden geen laadstatus. " + JSON.stringify({
        diagnostics,
        pageErrors,
        consoleErrors,
        failedRequests,
        httpErrors
      }) + " · " + error.message);
    }
    const loadState = await page.locator("#loadState").innerText();
    const loadDetail = await page.locator("#loadDetail").innerText();
    assert.equal(loadState, "Acht bronbundels gecontroleerd",
      "De reviewpagina moet alle acht kandidaten met geldige bronhashes laden. " + JSON.stringify({
        loadState, loadDetail, pageErrors, consoleErrors, failedRequests, httpErrors
      }));
    assert.equal(await page.locator("#candidateList .candidate").count(), 8);
    assert.equal(await page.locator("#globalState").innerText(), "Bronintegriteit akkoord");
    assert.equal(await page.locator("#export").isEnabled(), true);
    assert.deepEqual(
      await page.locator("#main .rubric h3").allTextContents(),
      ["Huidig examenprogramma CE 2028"],
      "De AI-bronreview mag uitsluitend de actuele CvTE-basis CE 2028 tonen."
    );
    assert.equal(
      await page.getByText("Nieuw examenprogramma", { exact: true }).count(),
      0,
      "Het uitgestelde examenprogramma vanaf 2029 mag niet in de actieve bronreview verschijnen."
    );

    const candidates = await page.locator("#candidateList .candidate-title").allTextContents();
    assert.equal(candidates.length, 8);
    assert.ok(candidates.some(value => value.includes("havo-2021-t1") && value.includes("vraag 01")),
      "De eerste havo-kandidaat moet als niveau/jaar/tijdvak en vraagnummer zichtbaar zijn.");

    const candidateButtons = page.locator("#candidateList .candidate");
    for (let index = 0; index < 8; index++) {
      await candidateButtons.nth(index).click();
      try {
        await page.waitForFunction(() => {
          const results = [...document.querySelectorAll("#main .image-check")];
          return results.length > 0 && results.every(node => node.classList.contains("ok"));
        }, null, { timeout: 60000 });
      } catch (error) {
        const diagnostic = await page.locator("#main .image-check").evaluateAll(nodes => nodes.map(node => ({
          status: node.textContent,
          className: node.className,
          imageAlt: node.closest("figure")?.querySelector("img")?.alt || "",
          imageUrl: node.closest("figure")?.querySelector("img")?.src || ""
        })));
        const candidate = candidates[index] || ("kandidaat " + (index + 1));
        throw new Error("Bronafbeeldingen niet volledig geverifieerd bij " + candidate + ": " + JSON.stringify(diagnostic) + " · " + error.message);
      }
      assert.ok(await page.locator("#main figure").count() >= 3,
        "Iedere kandidaat moet context-, vraag- en officieel CV-beeld tonen.");
    }

    const first = page.locator("#candidateList .candidate").nth(0);
    await first.click();
    await page.waitForFunction(() => {
      const results = [...document.querySelectorAll("#main .image-check")];
      return results.length > 0 && results.every(node => node.classList.contains("ok"));
    }, null, { timeout: 60000 });
    const firstImageCount = await page.locator("#main figure").count();
    assert.ok(firstImageCount >= 3, "De context-, vraag- en CV-beelden moeten worden getoond.");
    assert.ok(await page.locator('.doc a[href^="https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/"]').count() >= 2,
      "Opgaven en correctievoorschrift moeten als oorspronkelijke PDF bereikbaar zijn.");
    assert.equal(await page.locator(".check input[type=checkbox]:checked").count(), 0);
    assert.equal(await page.locator(".decision-row .approve").isDisabled(), true,
      "Goedkeuren blijft uitgeschakeld voordat de reviewer de inhoudelijke controles bevestigt.");

    await page.locator('input[autocomplete="name"]').fill("Browser-test (geen menselijke goedkeuring)");
    await page.locator('input[type="date"]').fill("2026-12-22");
    await page.locator(".check input[type=checkbox]").first().check();
    await page.locator(".check input[type=checkbox]").nth(1).check();
    await page.locator(".check input[type=checkbox]").nth(2).check();
    await page.locator(".check input[type=checkbox]").nth(3).check();
    await page.locator(".check input[type=checkbox]").nth(4).check();
    assert.equal(await page.locator(".decision-row .approve").isDisabled(), true,
      "Alle vijf checks zijn onvoldoende wanneer een inhoudelijke reviewnotitie ontbreekt.");
    await page.locator("textarea").fill("CI-regressietest: alle opgave-, context-, CV- en rubriceringsbronnen vergeleken.");
    assert.equal(await page.locator(".decision-row .approve").isEnabled(), true,
      "De lokale goedkeuringsactie wordt pas beschikbaar na alle checks en hashcontrole.");
    await page.locator(".decision-row .approve").click();
    assert.match(await page.locator("#reviewMessage").innerText(), /Lokaal als goedgekeurd vastgelegd/);
    assert.match(await page.locator("#candidateList .candidate").nth(0).innerText(), /Lokaal: goedgekeurd/);

    await page.locator("#candidateList .candidate").nth(1).click();
    await page.waitForFunction(() => {
      const results = [...document.querySelectorAll("#main .image-check")];
      return results.length > 0 && results.every(node => node.classList.contains("ok"));
    }, null, { timeout: 60000 });
    await page.locator('input[autocomplete="name"]').fill("Browser-test (geen menselijke goedkeuring)");
    await page.locator('input[type="date"]').fill("2026-12-22");
    await page.locator("textarea").fill("CI-regressietest: voorbeeldcorrectie, niet bedoeld als inhoudelijke review.");
    await page.locator(".decision-row .reject").click();
    assert.match(await page.locator("#reviewMessage").innerText(), /Controle nodig geregistreerd/);
    assert.match(await page.locator("#candidateList .candidate").nth(1).innerText(), /Lokaal: controle nodig/);
    assert.equal(await page.locator(".decision-row .approve").isDisabled(), true,
      "Een controleverzoek blijft pending zolang niet expliciet is goedgekeurd.");
    assert.equal(await page.locator(".check input[type=checkbox]").first().isDisabled(), false,
      "De checklist blijft bewerkbaar na een controleverzoek.");
    await page.locator(".check input[type=checkbox]").first().check();
    await page.locator(".decision-row .reject").click();
    assert.match(await page.locator("#reviewMessage").innerText(), /Controle nodig geregistreerd/);

    await page.reload({ waitUntil: "domcontentloaded" });
    await page.waitForFunction(() =>
      document.querySelector("#loadState")?.textContent === "Acht bronbundels gecontroleerd"
    );
    await page.waitForFunction(() => {
      const results = [...document.querySelectorAll("#main .image-check")];
      return results.length > 0 && results.every(node => node.classList.contains("ok"));
    }, null, { timeout: 60000 });
    await page.locator("#candidateList .candidate").nth(1).click();
    await page.waitForFunction(() => {
      const results = [...document.querySelectorAll("#main .image-check")];
      return results.length > 0 && results.every(node => node.classList.contains("ok"));
    }, null, { timeout: 60000 });
    assert.equal(await page.locator(".decision-row .approve").isDisabled(), true,
      "Een controleverzoek blijft na herladen pending zolang niet expliciet is goedgekeurd.");
    assert.equal(await page.locator(".check input[type=checkbox]").first().isDisabled(), false,
      "Ook na herladen blijft de controlechecklist bewerkbaar.");

    const downloadPromise = page.waitForEvent("download");
    await page.locator("#export").click();
    const download = await downloadPromise;
    const stream = await download.createReadStream();
    const chunks = [];
    for await (const chunk of stream) chunks.push(chunk);
    const exported = JSON.parse(Buffer.concat(chunks).toString("utf8"));
    assert.equal(exported.purpose, "human_source_review_export_not_a_deployment");
    const publishedManifestResponse = await page.request.get("http://127.0.0.1:8000/ai-exam-bundles/manifest.json");
    assert.equal(publishedManifestResponse.status(), 200);
    const publishedManifest = await publishedManifestResponse.json();
    assert.equal(exported.bundleVersion, publishedManifest.bundleVersion);
    assert.equal(
      exported.approvalPatch.questions["havo-2021-t1-q01"].sourceFingerprint,
      publishedManifest.questions["havo-2021-t1-q01"].sourceFingerprint,
      "Een nieuwe goedkeuring moet worden vastgelegd tegen de actuele manifestfingerprint."
    );
    const patchIds = Object.keys(exported.approvalPatch.questions);
    assert.deepEqual(patchIds, ["havo-2021-t1-q01"],
      "Alleen de expliciet goedgekeurde kandidaat mag in de approval patch komen.");
    assert.equal(exported.approvalPatch.questions["havo-2021-t1-q01"].reviewedBy,
      "Browser-test (geen menselijke goedkeuring)");
    assert.equal(exported.decisions.length, 2);
    assert.equal(exported.decisions.find(item => item.questionId === "havo-2021-t1-q03").decision, "changes_required");
    assert.equal(nonReadRequests.length, 0,
      "De reviewpagina mag geen goedkeuringsbeslissing naar een server versturen: " + nonReadRequests.join(" | "));
    assert.deepEqual(pageErrors, [], "De reviewpagina mag geen JavaScript-fouten opleveren: " + pageErrors.join(" | "));

    console.log(JSON.stringify({
      result: "PASS",
      candidateCount: candidates.length,
      verifiedImagesOnFirstCandidate: firstImageCount,
      approvedPatchCount: patchIds.length,
      correctionCount: 1,
      nonReadRequests,
      pageErrors
    }, null, 2));
  } finally {
    await context.close();
    await browser.close();
  }
})().catch(error => {
  console.error(error);
  process.exit(1);
});
