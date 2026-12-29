const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs");

const mockModule = [
  "export function createClient() {",
  "  const user = { id: 'context-library-teacher', email: 'docent@example.test', app_metadata: { role: 'teacher' } };",
  "  return {",
  "    auth: {",
  "      getSession: async () => ({ data: { session: { user } }, error: null }),",
  "      signInWithOtp: async () => ({ data: {}, error: null }),",
  "      signOut: async () => ({ error: null })",
  "    }",
  "  };",
  "}"
].join("\n");

(async () => {
  fs.mkdirSync("artifacts", { recursive: true });
  const contextData = fs.readFileSync("assets/data/contextenbibliotheek.json", "utf8");
  const contextTotal = JSON.parse(contextData).contexts.length;
  const browser = await chromium.launch({ headless: true });
  const errors = [];
  let examDatasetRequested = false;

  try {
    const context = await browser.newContext({ viewport: { width: 1440, height: 1000 } });
    const page = await context.newPage();
    const waitForCount = expected => page.waitForFunction(
      ({ expected, total }) => document.querySelector("#cb-library-count")?.textContent === `${expected} van ${total} contexten`,
      { expected, total: contextTotal }
    );
    page.on("pageerror", error => errors.push(error.message));
    page.on("request", request => {
      if (request.url().includes("/exam-data/bioscope-examenoefenen.json")) examDatasetRequested = true;
    });

    await page.route("https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.120.0/+esm", route => route.fulfill({
      status: 200,
      contentType: "application/javascript",
      headers: { "Access-Control-Allow-Origin": "*" },
      body: mockModule
    }));
    await page.route("**/assets/data/contextenbibliotheek.json", route => route.fulfill({
      status: 200,
      contentType: "application/json",
      body: contextData
    }));

    await page.goto("http://127.0.0.1:8000/contextenbibliotheek.html", { waitUntil: "networkidle" });
    await page.locator("#teacher-view").waitFor({ state: "visible" });
    await page.locator("#context-library-root").waitFor({ state: "visible" });

    const mainTabs = page.locator(".bs-section-tabs .bs-section-tab");
    assert.equal(await mainTabs.count(), 4, "De docentomgeving moet vier gedeelde hoofdonderdelen tonen.");
    assert.equal(await mainTabs.nth(0).innerText(), "Biologie & actualiteit");
    assert.equal(await mainTabs.nth(1).innerText(), "Contexten");
    assert.equal(await mainTabs.nth(2).innerText(), "Pedagogiek & didactiek");
    assert.equal(await mainTabs.nth(3).innerText(), "Oefensets examenopgaven");
    assert.equal(await mainTabs.nth(1).getAttribute("aria-current"), "page");

    await waitForCount(contextTotal);
    assert.equal(await page.locator("#cb-context-results .cb-context-card").count(), contextTotal);
    const goalLabel = page.locator('label[for="cb-filter-goal"]');
    assert.equal((await goalLabel.innerText()).trim(), "SLO-kerndoel (concept 2026)");
    assert.match(await goalLabel.getAttribute("data-tip"), /nog formeel moeten worden vastgelegd/i);
    assert.match(await page.locator(".cb-note").innerText(), /definitieve conceptkerndoelen.*formele vastlegging/i);
    assert.match(await page.locator('#cb-filter-goal option[value="29D"]').innerText(), /Deelkerndoel 29D .*concept 2026/i);
    assert.equal(examDatasetRequested, false, "De Contextenbibliotheek mag de examendataset niet ophalen.");
    assert.equal(await page.locator("#cb-filter-origin option").count(), 3);
    assert.equal(await page.locator("#cb-filter-purpose option").count(), 4);
    assert.equal(await page.locator("#cb-filter-context-area option").count(), 9);
    assert.equal(await page.locator("#cb-filter-syllabus-part option").count(), 3);

    await page.locator("#cb-filter-context-area").selectOption("Sport");
    await waitForCount(9);
    await page.locator("#cb-filter-syllabus-part").selectOption("CE");
    const sportCeCount = JSON.parse(contextData).contexts.filter(context =>
      (context.contextAreas || []).includes("Sport") &&
      (context.syllabusLinks || []).some(link => link.assessmentPart === "CE")
    ).length;
    await waitForCount(sportCeCount);
    assert.equal(sportCeCount, 6);
    const sportCeCards = await page.locator("#cb-context-results").innerText();
    assert.match(sportCeCards, /Adrenaline|cel krijgt een bericht|Energie tijdens inspanning|Sporten op hoogte|zenuwprikkel/i);
    assert.match(sportCeCards, /Bruin vet/i, "Bruin vet moet ook bij Sport + CE zichtbaar zijn.");
    await page.locator("#cb-filter-context-area").selectOption("Energie");
    await page.locator("#cb-filter-search").fill("");
    await waitForCount(5);
    const energyCards = await page.locator("#cb-context-results").innerText();
    assert.match(energyCards, /De optimale kas|Energie tijdens inspanning|mitochondriale overerving|spierkracht/i);
    assert.match(energyCards, /Bruin vet/i, "De thermogenesecasus moet in het contextgebied Energie worden gevonden.");
    await page.locator("#cb-filter-context-area").selectOption("");
    await page.locator("#cb-filter-syllabus-part").selectOption("");
    await page.locator("#cb-filter-search").fill("Bruin vet");
    await waitForCount(1);
    await page.locator("#cb-context-results .cb-context-card").first().click();
    const brownFatDetail = await page.locator("#cb-context-detail").innerText();
    assert.match(brownFatDetail, /Bruin vet/);
    for (const expected of [
      "HAVO · CE · M2 (B2)", "HAVO · CE · O2 (B4)", "HAVO · SE · M4 (D1)",
      "VWO · CE · M2 (B2)", "VWO · CE · O2 (B4)", "VWO · CE · M4 (D1/D2)"
    ]) {
      assert.ok(brownFatDetail.includes(expected), "Ontbrekende niveaugebonden koppeling: " + expected);
    }
    assert.match(brownFatDetail, /Contextgebieden uit het examenprogramma/);
    assert.match(brownFatDetail, /Energie/);
    await page.locator("#cb-filter-cohort").selectOption("vwo-6");
    assert.equal(await page.locator("#cb-context-detail .cb-cohort-card").count(), 1);
    assert.match(await page.locator("#cb-context-detail").innerText(), /UCP1/);
    await page.locator("#cb-filter-cohort").selectOption("");
    await page.locator("#cb-filter-search").fill("");
    await waitForCount(contextTotal);

    // CE/SE status must be matched to the selected track, not merely to
    // any upper-secondary mapping on the same context.
    await page.locator("#cb-filter-search").fill("Van ei tot kuiken");
    await page.locator("#cb-filter-level").selectOption("havo");
    await page.locator("#cb-filter-syllabus-part").selectOption("CE");
    await waitForCount(0);
    await page.locator("#cb-filter-level").selectOption("vwo");
    await waitForCount(1);
    assert.match(await page.locator("#cb-context-results").innerText(), /Van ei tot kuiken/);
    await page.locator("#cb-filter-syllabus-part").selectOption("SE");
    const vwoSeCount = JSON.parse(contextData).contexts.filter(context =>
      context.title.includes("Van ei tot kuiken") &&
      context.syllabusLinks.some(link => link.track === "vwo" && link.assessmentPart === "SE")
    ).length;
    await waitForCount(vwoSeCount);
    await page.locator("#cb-filter-search").fill("");
    await page.locator("#cb-filter-level").selectOption("");
    await page.locator("#cb-filter-syllabus-part").selectOption("");
    await waitForCount(contextTotal);

    await page.locator("#cb-filter-search").fill("Teken in het groen");
    const tickCard = page.locator("#cb-context-results .cb-context-card").first();
    await tickCard.waitFor({ state: "visible" });
    assert.equal(await page.locator("#cb-context-results .cb-context-card").count(), 1);
    await tickCard.click();
    assert.match(await page.locator("#cb-context-detail h3").innerText(), /Teken in het groen/);
    assert.match(await page.locator("#cb-context-detail").innerText(), /SLO-conceptkerndoel 29E/);
    assert.match(await page.locator("#cb-context-detail").innerText(), /Mogelijke leerlingopdracht/);
    assert.match(await page.locator("#cb-context-detail").innerText(), /Aanknopingspunt voor een toetsvraag/);
    assert.equal(await page.locator("#cb-use-questions").count(), 0, "Een context mag geen examenvragen naar Oefensets overzetten.");

    await page.locator("#cb-filter-search").fill("");
    await page.locator("#cb-filter-goal").selectOption("32D");
    await waitForCount(4);
    const sexualHealthResults = await page.locator("#cb-context-results").innerText();
    assert.match(sexualHealthResults, /HPV/);
    assert.match(sexualHealthResults, /Puberteit/);
    assert.match(sexualHealthResults, /menstruatiecyclus/i);
    assert.match(sexualHealthResults, /Soa/);

    await page.locator("#cb-filter-goal").selectOption("");
    await page.locator("#cb-filter-purpose").selectOption("opdracht");
    await waitForCount(contextTotal);
    await page.locator("#cb-filter-origin").selectOption("source");
    assert.ok(await page.locator("#cb-context-results .cb-context-card").count() > 0);

    await page.locator("#cb-filter-search").fill("Ademen na het hardlopen");
    await waitForCount(1);
    await page.locator("#cb-filter-cohort").selectOption("havo-1");
    assert.equal(await page.locator("#cb-context-detail .cb-cohort-card").count(), 1);
    const havo1LowerDetail = await page.locator("#cb-context-detail").innerText();
    assert.match(havo1LowerDetail, /HAVO 1/);
    assert.match(havo1LowerDetail, /formele voorkennis.*niet nodig/i);
    assert.match(havo1LowerDetail, /De docent modelleert/i);
    assert.match(havo1LowerDetail, /ademhaling na lichte inspanning/i);
    assert.match(havo1LowerDetail, /woordbank|afbeelding|schema/i);

    const lowerProfileTexts = [];
    for (const cohort of ["havo-1", "havo-2", "havo-3", "vwo-1", "vwo-2", "vwo-3"]) {
      await page.locator("#cb-filter-cohort").selectOption(cohort);
      lowerProfileTexts.push(await page.locator("#cb-context-detail .cb-cohort-card").innerText());
    }
    assert.equal(new Set(lowerProfileTexts).size, 6,
      "De zes onderbouwprofielen moeten inhoudelijk verschillen.");
    await page.locator("#cb-filter-cohort").selectOption("havo-1");

    await page.locator("#cb-filter-cohort").selectOption("vwo-3");
    assert.equal(await page.locator("#cb-context-detail .cb-cohort-card").count(), 1);
    const vwo3LowerDetail = await page.locator("#cb-context-detail").innerText();
    assert.match(vwo3LowerDetail, /VWO 3/);
    assert.match(vwo3LowerDetail, /meerstapsmodel/i);
    assert.match(vwo3LowerDetail, /alternatieven formuleren/i);

    await page.locator("#cb-filter-cohort").selectOption("");
    assert.equal(await page.locator("#cb-context-detail .cb-cohort-card").count(), 6,
      "Een onderbouwcontext toont zonder klasfilter alle zes onderbouwuitwerkingen.");

    await page.locator("#cb-filter-origin").selectOption("");
    await page.locator("#cb-filter-purpose").selectOption("");
    await page.locator("#cb-filter-search").fill("DNA-sporen");
    await waitForCount(1);
    assert.match(await page.locator("#cb-context-detail h3").innerText(), /DNA-sporen/);
    const dnaDetail = await page.locator("#cb-context-detail").innerText();
    assert.match(dnaDetail, /Aansluiting op examenprogramma en syllabus/);
    assert.match(dnaDetail, /HAVO · CE · M7 \(E4\)/);
    assert.match(dnaDetail, /VWO · CE · M7 \(E3\.2\)/);
    assert.match(dnaDetail, /Contextgebieden uit het examenprogramma/);
    assert.match(dnaDetail, /VWO · A16 · beroepscontext waarvoor een wetenschappelijke opleiding is vereist/i);
    assert.match(dnaDetail, /Je bent forensisch geneticus/i);

    await page.locator("#cb-filter-cohort").selectOption("havo-4");
    assert.equal(await page.locator("#cb-context-detail .cb-cohort-card").count(), 1);
    assert.match(await page.locator("#cb-context-detail").innerText(), /HAVO 4/);
    assert.match(await page.locator("#cb-context-detail").innerText(), /start bovenbouw/i);

    await page.locator("#cb-filter-cohort").selectOption("vwo-6");
    assert.equal(await page.locator("#cb-context-detail .cb-cohort-card").count(), 1);
    assert.match(await page.locator("#cb-context-detail").innerText(), /VWO 6/);
    assert.match(await page.locator("#cb-context-detail").innerText(), /eindexamenniveau vwo/i);

    await page.locator("#cb-filter-cohort").selectOption("");
    assert.equal(await page.locator("#cb-context-detail .cb-cohort-card").count(), 5,
      "Een bovenbouwcontext toont de vijf passende havo- en vwo-profielen.");

    await page.locator("#cb-filter-search").fill("DNA kopiëren vóór de celdeling");
    await waitForCount(1);
    assert.match(await page.locator("#cb-context-detail h3").innerText(), /DNA kopiëren/i);
    const replicationDetail = await page.locator("#cb-context-detail").innerText();
    assert.match(replicationDetail, /HAVO · SE · M5 \(E1\)/);
    assert.match(replicationDetail, /VWO · SE · M5 \(E1\)/);
    await page.locator("#cb-filter-cohort").selectOption("vwo-6");
    assert.equal(await page.locator("#cb-context-detail .cb-cohort-card").count(), 1);
    assert.match(await page.locator("#cb-context-detail").innerText(), /VWO 6/);

    await page.locator("#cb-filter-cohort").selectOption("");
    await page.locator("#cb-filter-search").fill("Van slik naar schor");
    await waitForCount(1);
    const marshDetail = await page.locator("#cb-context-detail").innerText();
    assert.match(marshDetail, /HAVO · SE · P2 \(C3\)/);
    assert.match(marshDetail, /VWO · CE · P2 \(C3\)/);
    assert.match(marshDetail, /Westerschelde/i);

    await page.locator("#cb-filter-search").fill("Oeverindex");
    await waitForCount(1);
    assert.match(await page.locator("#cb-context-detail").innerText(), /HAVO · SE · P5 \(F3\)/);
    assert.match(await page.locator("#cb-context-detail").innerText(), /VWO · SE · P5 \(F3\)/);


    await page.locator("#cb-filter-search").fill("mRNA-vaccins");
    await waitForCount(1);
    const mrnaDetail = await page.locator("#cb-context-detail").innerText();
    assert.match(mrnaDetail, /HAVO · SE · M1 \(B1\)/);
    assert.match(mrnaDetail, /VWO · CE · M1 \(B1\)/);

    await page.locator("#cb-filter-search").fill("Seksualiteit en gezondheid");
    await waitForCount(1);
    const sexualityDetail = await page.locator("#cb-context-detail").innerText();
    assert.match(sexualityDetail, /HAVO · SE · O8 \(D3\)/);
    assert.match(sexualityDetail, /VWO · SE · O8 \(D4\)/);
    assert.match(sexualityDetail, /Verplicht docentgestuurd/i);
    assert.match(sexualityDetail, /persoonlijke ervaringen/i);

    await page.locator("#cb-filter-search").fill("Diabetes type 1 en 2");
    await waitForCount(1);
    const diabetesDetail = await page.locator("#cb-context-detail").innerText();
    assert.match(diabetesDetail, /VWO · A16 · leefwereldcontext/i);
    assert.match(diabetesDetail, /volledig fictieve situatie/i);
    assert.match(diabetesDetail, /geen patiëntgegevens, medische normen of diagnostische voorbeelden/i);

    await page.locator("#cb-filter-search").fill("Mosselkweek in de Oosterschelde");
    await waitForCount(1);
    const musselDetail = await page.locator("#cb-context-detail").innerText();
    assert.match(musselDetail, /HAVO · SE · P2 \(C3\)/);
    assert.match(musselDetail, /VWO · CE · P2 \(C3\)/);


    await page.locator("#cb-filter-search").fill("Horen en evenwicht");
    await waitForCount(1);
    const hearingDetail = await page.locator("#cb-context-detail").innerText();
    assert.match(hearingDetail, /HAVO · SE · O5 \(B7\)/);
    assert.match(hearingDetail, /VWO · SE · O5 \(B7\)/);
    assert.match(hearingDetail, /slakkenhuis/i);
    
    await page.locator("#cb-filter-search").fill("Oesterlarven in de Oosterschelde");
    await waitForCount(1);
    const oysterDetail = await page.locator("#cb-context-detail").innerText();
    assert.match(oysterDetail, /HAVO · SE · O9 \(E3\)/);
    assert.match(oysterDetail, /VWO · CE · O9 \(E3\.1\)/);

    await page.locator("#cb-filter-search").fill("Van gasgeur naar zenuwsignaal");
    await waitForCount(1);
    await page.locator("#cb-context-results .cb-context-card").first().click();
    const olfactionDetail = await page.locator("#cb-context-detail").innerText();
    for (const expected of [
      "HAVO · SE · O5 (B7)", "HAVO · SE · M4 (D1)",
      "VWO · SE · O5 (B7)", "VWO · CE · M4 (D1/D2)"
    ]) {
      assert.ok(olfactionDetail.includes(expected), "Ontbrekende reukcontextkoppeling: " + expected);
    }
    assert.match(olfactionDetail, /THT/);
    assert.match(olfactionDetail, /koolmonoxide is reukloos/i);
    await page.locator("#cb-filter-cohort").selectOption("vwo-6");
    assert.equal(await page.locator("#cb-context-detail .cb-cohort-card").count(), 1);
    assert.match(await page.locator("#cb-context-detail").innerText(), /Golf.*cAMP|cAMP.*Golf/);
    await page.locator("#cb-filter-cohort").selectOption("");
    
    await page.locator("#cb-filter-search").fill("Van ei tot kuiken");
    await waitForCount(1);
    const chickDetail = await page.locator("#cb-context-detail").innerText();
    assert.match(chickDetail, /HAVO · SE · O6 \(C2\)/);
    assert.match(chickDetail, /VWO · SE · O6 \(C2\)/);
    assert.match(chickDetail, /VWO · CE · O9 \(E3\.1\)/);

    await page.locator("#cb-filter-search").fill("Van stamcel naar bètacel");
    await waitForCount(1);
    const betaCellDetail = await page.locator("#cb-context-detail").innerText();
    assert.ok(betaCellDetail.includes("HAVO · CE · M3 (C1)"));
    assert.ok(betaCellDetail.includes("VWO · CE · M3 (C1)"));
    assert.ok(betaCellDetail.includes("A15 · HAVO · Contexten"));
    assert.match(betaCellDetail, /Vaardigheden uit domein A/);
    assert.match(betaCellDetail, /A1 · Informatievaardigheden/);
    assert.ok(betaCellDetail.includes("A16 · VWO · Contexten"));
    assert.ok(betaCellDetail.includes("A16 · HAVO · Kennisontwikkeling en -toepassing"));
    assert.ok(betaCellDetail.includes("A15 · VWO · Kennisontwikkeling en -toepassing"));
    assert.match(betaCellDetail, /geen bewezen algemene genezing/i);
    await page.locator("#cb-filter-cohort").selectOption("vwo-6");
    assert.equal(await page.locator("#cb-context-detail .cb-cohort-card").count(), 1);
    assert.match(await page.locator("#cb-context-detail").innerText(), /VWO 6/);

    await page.locator("#cb-filter-cohort").selectOption("");
    await page.locator("#cb-filter-search").fill("Kleur en partnerkeuze bij cichliden");
    await waitForCount(1);
    const cichlidDetail = await page.locator("#cb-context-detail").innerText();
    assert.ok(cichlidDetail.includes("HAVO · CE · P4 (F2)"));
    assert.ok(cichlidDetail.includes("VWO · CE · P4 (F2)"));
    assert.ok(!cichlidDetail.includes("Communicatie"));
    assert.ok(cichlidDetail.includes("Wereldbeeld"));
    assert.ok(cichlidDetail.includes("A15 · HAVO · Contexten"));
    assert.ok(cichlidDetail.includes("A16 · VWO · Contexten"));
    assert.match(cichlidDetail, /reproductieve isolatie/i);
    assert.match(cichlidDetail, /eenvoudige voorspelling/i);

    await page.locator("#cb-filter-cohort").selectOption("");
    await page.locator("#cb-filter-search").fill("hartslag- en glucosemetingen");
    await waitForCount(1);
    const participantDetail = await page.locator("#cb-context-detail").innerText();
    assert.match(participantDetail, /Van context naar biologische verklaring/);
    assert.match(participantDetail, /HAVO · A15 · leefwereldcontext/i);
    assert.match(participantDetail, /lid van een sportvereniging/i);
    assert.match(participantDetail, /VWO · A16 · wetenschappelijke context/i);
    assert.match(participantDetail, /Je bent inspanningsfysioloog/);
    assert.match(participantDetail, /Conceptuele lijn/);
    assert.match(participantDetail, /sympathisch zenuwstelsel.*adrenaline/i);
    assert.match(participantDetail, /Transfer naar een tweede context/);
    assert.match(participantDetail, /insuline en glucagon/);
    assert.equal(await page.locator("#cb-context-detail .cb-cohort-card p").filter({ hasText: "Deelnemersrol" }).count(), 0,
      "Zonder leerjaarfilter worden deelnemersrollen niet in elke cohortkaart herhaald.");

    const cohortTexts = [];
    for (const [cohort, label] of [
      ["havo-4", "Havo 4"], ["havo-5", "Havo 5"],
      ["vwo-4", "Vwo 4"], ["vwo-5", "Vwo 5"], ["vwo-6", "Vwo 6"]
    ]) {
      await page.locator("#cb-filter-cohort").selectOption(cohort);
      const card = page.locator("#cb-context-detail .cb-cohort-card");
      assert.equal(await card.count(), 1);
      const cardText = await card.innerText();
      assert.match(cardText, new RegExp(label, "i"));
      assert.match(cardText, /Deelnemersrol/);
      assert.match(cardText, cohort.startsWith("havo") ? /sportvereniging/i : /inspanningsfysioloog/i);
      cohortTexts.push(cardText);
    }
    assert.equal(new Set(cohortTexts).size, 5, "De vijf bovenbouwprofielen moeten inhoudelijk verschillen.");
    await page.locator("#cb-filter-cohort").selectOption("");

    await page.setViewportSize({ width: 1180, height: 900 });
    const laptopLayout = await page.evaluate(() => ({ viewport: innerWidth, width: document.documentElement.scrollWidth }));
    assert.ok(laptopLayout.width <= laptopLayout.viewport, "De contextenbibliotheek mag op laptopbreedte geen horizontale overflow veroorzaken.");

    await page.setViewportSize({ width: 390, height: 844 });
    const layout = await page.evaluate(() => ({ viewport: innerWidth, width: document.documentElement.scrollWidth }));
    assert.ok(layout.width <= layout.viewport, "De contextenbibliotheek mag op mobiel geen horizontale overflow veroorzaken.");
    await page.screenshot({ path: "artifacts/contextenbibliotheek-mobile.png", fullPage: true });

    assert.deepEqual(errors, [], "De docentomgeving mag geen JavaScript-fouten geven.");
  } finally {
    await browser.close();
  }
})();
