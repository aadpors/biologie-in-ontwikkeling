const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs");

(async () => {
  fs.mkdirSync("artifacts", { recursive: true });
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  const page = await context.newPage();
  const errors = [];
  let anonymousSignIn = 0;
  page.on("pageerror", e => errors.push(e.message));
  await page.route("https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.120.0/+esm", route => route.fulfill({
    status: 200,
    contentType: "application/javascript",
    headers: { "Access-Control-Allow-Origin": "*" },
    body: `
      export function createClient() {
        return {
          auth: {
            getSession: async () => ({ data: { session: null } }),
            signInAnonymously: async () => { window.__anonymousSignIn = (window.__anonymousSignIn || 0) + 1; return { data: { session: { user: { id: "practice-student", is_anonymous: true } } }, error: null }; }
          },
          rpc: async (name, args) => {
            if (name !== "get_public_teacher_practice_set" || args.p_access_code !== "ABCDEF123456") return { data: null, error: { message: "Invalid test request" } };
            return { data: {
              title: "Oefenen: celbiologie",
              instructions: "Oefen met de basisbegrippen.",
              settings: { shuffle: false },
              items: [
                { question_id: "mcq-1", question: { number: 1, level: "vwo", year: 2025, period: 1, interactionType: "meerkeuze", options: [{ key: "A", text: "Mitochondrium" }, { key: "B", text: "Ribosoom" }], contextGroupId: "ctx-1", context: { title: "Een cel", fragments: [] }, questionImages: [] }, feedback: { correctAnswerLetter: "B", answerText: "Ribosomen maken eiwitten." } },
                { question_id: "open-2", question: { number: 2, level: "vwo", year: 2025, period: 1, interactionType: "open", contextGroupId: "ctx-1", context: { title: "Een cel", fragments: [] }, questionImages: [] }, feedback: { answerText: "Het celmembraan begrenst de cel en regelt transport." } }
              ]
            }, error: null };
          }
        };
      }
    `
  }));
  try {
    await page.goto("http://127.0.0.1:8000/toetsen.html?oefenen=ABCDEF123456", { waitUntil: "networkidle" });
    await page.locator("#student-view").waitFor({ state: "visible" });
    await page.getByText("Zelfstandig oefenen").waitFor();
    assert.match(await page.locator("#student-content").innerText(), /Zelfstandig oefenen/);
    assert.match(await page.locator("#student-content").innerText(), /zonder cijfer|niet ingeleverd|niets ingeleverd|niet becijferd/i);
    assert.equal(await page.locator("#participant").count(), 0, "Leerling mag geen naam hoeven in te vullen");
    assert.equal(await page.locator("#submit-answers").count(), 0, "Er mag geen inleverknop zijn");
    assert.equal(await page.locator(".student-question").count(), 2, "Beide oefenvragen moeten worden getoond");
    assert.equal(await page.locator(".context-image").count(), 1, "Een gedeelde context moet één keer worden getoond");
    await page.locator('input[name="q_mcq-1"][value="A"]').check();
    await page.locator(".student-question").nth(0).getByRole("button", { name: "Bekijk feedback" }).click();
    assert.match(await page.locator(".student-question").nth(0).locator(".feedback").innerText(), /Nog niet goed.*Juiste antwoord: B/s);
    assert.match(await page.locator(".student-question").nth(0).locator(".feedback").innerText(), /Ribosomen maken eiwitten/);
    await page.locator(".student-question").nth(1).locator("textarea").fill("Mijn antwoord");
    await page.locator(".student-question").nth(1).getByRole("button", { name: "Bekijk feedback" }).click();
    assert.match(await page.locator(".student-question").nth(1).locator(".feedback").innerText(), /celmembraan begrenst de cel/);
    assert.equal(await page.evaluate(() => window.__anonymousSignIn), 1, "Leerlingroute moet een anonieme Supabase-sessie starten");
    await page.goto("http://127.0.0.1:8000/toetsen.html", { waitUntil: "networkidle" });
    await page.locator("#student-code").fill("ABC");
    await page.locator("#open-student-set").click();
    assert.match(await page.locator("#student-code-status").innerText(), /12 tekens/);
    await page.locator("#student-code").fill("ABCDEF123456");
    await page.locator("#open-student-set").click();
    await page.getByText("Zelfstandig oefenen").waitFor();
    assert.match(page.url(), /oefenen=ABCDEF123456/);
    assert.equal(await page.evaluate(() => window.__anonymousSignIn), 1, "Leerling moet ook via handmatige code-invoer anoniem toegang krijgen");
    const desktop = await page.evaluate(() => ({ viewport: innerWidth, width: document.documentElement.scrollWidth }));
    assert.ok(desktop.width <= desktop.viewport, "Desktop-layout heeft horizontale overflow");
    await page.screenshot({ path: "artifacts/practice-set-student-desktop.png", fullPage: true });
    await page.setViewportSize({ width: 390, height: 844 });
    const mobile = await page.evaluate(() => ({ viewport: innerWidth, width: document.documentElement.scrollWidth }));
    assert.ok(mobile.width <= mobile.viewport, "Mobiele layout heeft horizontale overflow");
    await page.screenshot({ path: "artifacts/practice-set-student-mobile.png", fullPage: true });
    await page.goto("http://127.0.0.1:8000/examenoefenen.html", { waitUntil: "domcontentloaded" });
    assert.equal(await page.locator(".practice-set-entry").getAttribute("href"), "./toetsen.html", "Leerlingomgeving moet naar de invoer van gedeelde oefencodes verwijzen");
    assert.deepEqual(errors, [], "JavaScript-fouten: " + errors.join(" | "));
    console.log(JSON.stringify({ result: "PASS", desktop, mobile, anonymousSignIn, pageErrors: errors }, null, 2));
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exit(1); });
