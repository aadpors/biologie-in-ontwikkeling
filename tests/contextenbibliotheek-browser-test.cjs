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
  "    },",
  "    from() {",
  "      const query = {",
  "        select() { return query; },",
  "        order() { return query; },",
  "        eq() { return query; },",
  "        then(resolve, reject) { return Promise.resolve({ data: [], error: null }).then(resolve, reject); }",
  "      };",
  "      return query;",
  "    }",
  "  };",
  "}"
].join("\n");

(async () => {
  fs.mkdirSync("artifacts", { recursive: true });
  const browser = await chromium.launch({ headless: true });
  const errors = [];
  try {
    const context = await browser.newContext({ viewport: { width: 1440, height: 1000 } });
    const page = await context.newPage();
    page.on("pageerror", error => errors.push(error.message));
    await page.route("https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.120.0/+esm", route => route.fulfill({
      status: 200,
      contentType: "application/javascript",
      headers: { "Access-Control-Allow-Origin": "*" },
      body: mockModule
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
    assert.ok(await mainTabs.nth(0).getAttribute("data-tip"), "De gedeelde docentnavigatie moet uitlegballonnen bevatten.");
    await page.waitForFunction(() => document.querySelector(".bs-section-tab[data-tip]")?.getAttribute("title"),
      null, { timeout: 3000 });

    const expectedContextCount = await page.evaluate(async () =>
      (await (await fetch("./exam-data/bioscope-examenoefenen.json")).json()).contextGroups.length
    );
    await page.waitForFunction(expected =>
      document.querySelector("#cb-library-count")?.textContent === expected + " van " + expected + " contexten",
      expectedContextCount
    );
    assert.equal(
      await page.locator("#cb-library-count").innerText(),
      expectedContextCount + " van " + expectedContextCount + " contexten"
    );
    assert.ok(await page.locator("#cb-context-results .cb-context-card").count() > 0);
    const kerndoelOptions = await page.locator("#cb-filter-goal option").allTextContents();
    assert.ok(kerndoelOptions.includes("Kerndoel 29") && kerndoelOptions.includes("Kerndoel 32") && kerndoelOptions.includes("Kerndoel 33"),
      "De filter moet ook op de volledige SLO-kerndoelen kunnen zoeken.");
    assert.ok(kerndoelOptions.some(option => option.startsWith("Deelkerndoel 32A")),
      "De afzonderlijke SLO-deelkerndoelen moeten ook selecteerbaar zijn.");

    await page.locator("#cb-filter-search").fill("Pas op voor tekenbeten");
    const contextCard = page.locator('#cb-context-results .cb-context-card:has-text("Pas op voor tekenbeten")').first();
    await contextCard.waitFor({ state: "visible" });
    await contextCard.click();
    await page.locator("#cb-filter-goal").selectOption("parent:32");
    await contextCard.waitFor({ state: "visible" });
    await page.locator("#cb-filter-goal").selectOption("32A");
    await contextCard.waitFor({ state: "visible" });
    await page.locator("#cb-filter-goal").selectOption("");
    assert.match(await page.locator("#cb-context-detail h3").innerText(), /Pas op voor tekenbeten/);
    assert.ok(await page.locator("#cb-context-detail .cb-fragment img").count() > 0,
      "De contextweergave moet de originele contextfragmenten tonen, geen vraagafbeeldingen.");

    await page.setViewportSize({ width: 390, height: 844 });
    const layout = await page.evaluate(() => ({ viewport: innerWidth, width: document.documentElement.scrollWidth }));
    assert.ok(layout.width <= layout.viewport, "De contextenbibliotheek mag op mobiel geen horizontale overflow veroorzaken.");
    await page.screenshot({ path: "artifacts/contextenbibliotheek-mobile.png", fullPage: true });

    await page.setViewportSize({ width: 1440, height: 1000 });
    await page.locator("#cb-use-questions").click();
    await page.waitForURL(/toetsen\.html\?docent=1/);
    await page.locator("#teacher-view").waitFor({ state: "visible" });
    await page.locator("#tab-new-set[aria-selected='true']").waitFor();
    assert.equal(await page.locator("#selected-count").innerText(), "7",
      "De vragen uit de gekozen context moeten alvast in de nieuwe oefensetselectie staan.");
    assert.match(await page.locator("#builder-status").innerText(), /7 examenvragen uit de context/);
    assert.deepEqual(errors, [], "De docentomgeving mag geen JavaScript-fouten geven.");
  } finally {
    await browser.close();
  }
})();
