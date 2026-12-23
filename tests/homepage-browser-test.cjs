const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs");

(async () => {
  fs.mkdirSync("artifacts", { recursive: true });
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({ viewport: { width: 1440, height: 1000 } });
  await context.addInitScript(() => localStorage.setItem("bioAudience", "Beide"));
  const page = await context.newPage();
  const pageErrors = [];
  page.on("pageerror", error => pageErrors.push(error.message));

  try {
    const base = "http://127.0.0.1:8000";
    await page.goto(base + "/", { waitUntil: "networkidle" });
    assert.match(await page.title(), /BioScope/);
    assert.ok(await page.locator("#home").isVisible(), "De BioScope-startpagina moet zichtbaar zijn");
    assert.ok(await page.locator(".pillar").count() === 3, "De startpagina moet de drie pijlers tonen");
    await page.screenshot({ path: "artifacts/bioscope-home-desktop.png", fullPage: true });

    const desktopHome = await page.evaluate(() => ({
      viewport: window.innerWidth,
      documentWidth: document.documentElement.scrollWidth,
      heroColumns: getComputedStyle(document.querySelector(".hero-layout")).gridTemplateColumns.split(" ").length
    }));
    assert.ok(desktopHome.documentWidth <= desktopHome.viewport, "Desktop: horizontale overflow op de BioScope-startpagina");
    assert.equal(desktopHome.heroColumns, 2, "Desktop: introductie en logo moeten naast elkaar staan");

    const studentCard = page.locator(".choice").filter({ hasText: "Ik ben leerling" });
    assert.equal(await studentCard.getAttribute("href"), "./examenoefenen.html",
      "De leerlingkaart moet rechtstreeks naar de bestaande examentrainer verwijzen");

    const teacherCard = page.locator(".choice").filter({ hasText: "Ik ben docent" });
    assert.equal(await teacherCard.getAttribute("href"), "./docentomgeving.html",
      "De docentkaart moet eerst naar de centrale docentlandingspagina verwijzen");

    // Test the central portal separately with a mocked Auth client; never create a real test account.
    const portalContext = await browser.newContext({ viewport: { width: 1365, height: 900 } });
    const portalPage = await portalContext.newPage();
    const authMock = [
      "export function createClient(url, key, options) {",
      "  window.__supabaseAuthOptions = options.auth;",
      "  const currentSession = () => { const raw = localStorage.getItem('mockTeacherSession'); return raw ? JSON.parse(raw) : null; };",
      "  return { auth: {",
      "    getSession: async () => ({ data: { session: currentSession() }, error: null }),",
      "    getUser: async () => ({ data: { user: currentSession()?.user || null }, error: null }),",
      "    signInWithOtp: async args => { window.__lastOtpRequest = { email: args.email, options: args.options }; return { data: {}, error: window.__otpError || null }; },",
      "    signOut: async () => { localStorage.removeItem('mockTeacherSession'); return { error: null }; }",
      "  } };",
      "}"
    ].join("\n");
    await portalPage.route("https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.120.0/+esm", route => route.fulfill({
      status: 200, contentType: "application/javascript",
      headers: { "Access-Control-Allow-Origin": "*" }, body: authMock
    }));
    const authErrors = [];
    portalPage.on("pageerror", error => authErrors.push(error.message));
    await portalPage.goto(base + "/docentomgeving.html", { waitUntil: "networkidle" });
    await portalPage.locator("#visitor-panel").waitFor({ state: "visible" });
    assert.ok(await portalPage.locator("#create-account").isVisible(), "Nieuwe docent moet account kunnen aanmaken");
    assert.ok(await portalPage.locator("#send-link").isVisible(), "Bestaande docent moet kunnen inloggen");
    await portalPage.locator("#teacher-email").fill("docent@example.test");
    await portalPage.locator("#create-account").click();
    await portalPage.waitForFunction(() => window.__lastOtpRequest?.options?.shouldCreateUser === true);
    const signupRequest = await portalPage.evaluate(() => window.__lastOtpRequest);
    assert.equal(signupRequest.email, "docent@example.test");
    assert.equal(signupRequest.options.emailRedirectTo, base + "/docentomgeving.html");
    assert.equal(await portalPage.evaluate(() => window.__supabaseAuthOptions.persistSession), true,
      "Docentsessie moet in de browser worden onthouden");
    assert.match(await portalPage.locator("#login-status").innerText(), /Controleer je e-mail/);

    await portalPage.locator("#send-link").click();
    await portalPage.waitForFunction(() => window.__lastOtpRequest?.options?.shouldCreateUser === false);
    assert.equal((await portalPage.evaluate(() => window.__lastOtpRequest)).options.shouldCreateUser, false,
      "Inloggen mag geen nieuw account aanmaken");

    // Auth error responses must not reveal whether the requested email has an account.
    await portalPage.evaluate(() => { window.__otpError = { message: "User not found" }; });
    await portalPage.locator("#send-link").click();
    await portalPage.waitForFunction(() =>
      document.querySelector("#login-status")?.textContent.includes("De aanvraag is niet gelukt.")
    );
    const genericLoginError = await portalPage.locator("#login-status").innerText();
    assert.doesNotMatch(genericLoginError, /bestaat nog geen account|account aanmaken/i,
      "Een loginfout mag niet verraden of het e-mailadres geregistreerd is");

    await portalPage.evaluate(() => { window.__otpError = { message: "over_email_send_rate_limit" }; });
    await portalPage.locator("#send-link").click();
    await portalPage.waitForFunction(() =>
      document.querySelector("#login-status")?.textContent.includes("De aanvraag is niet gelukt.")
    );
    assert.equal(await portalPage.locator("#login-status").innerText(), genericLoginError,
      "Een rate-limitfout moet dezelfde algemene melding gebruiken als een onbekend e-mailadres");
    await portalPage.evaluate(() => { window.__otpError = null; });

    await portalPage.evaluate(() => localStorage.setItem("mockTeacherSession", JSON.stringify({
      access_token: "mock-access-token",
      refresh_token: "mock-refresh-token",
      user: { id: "mock-teacher", email: "docent@example.test", app_metadata: { role: "teacher" } }
    })));
    await portalPage.reload({ waitUntil: "networkidle" });
    await portalPage.locator("#member-panel").waitFor({ state: "visible" });
    assert.match(await portalPage.locator("#welcome-heading").innerText(), /Welkom terug/);
    assert.equal(await portalPage.locator("#member-email").innerText(), "docent@example.test");
    assert.equal(await portalPage.locator('a[href="./toetsen.html?docent=1"]').count(), 1,
      "Ingelogde docent moet naar de bestaande oefensetbouwer kunnen");
    await portalPage.screenshot({ path: "artifacts/bioscope-teacher-portal-signed-in.png", fullPage: true });

    await portalPage.locator("#logout").click();
    await portalPage.locator("#visitor-panel").waitFor({ state: "visible" });
    assert.deepEqual(authErrors, [], "JavaScript-fouten in de centrale docentomgeving: " + authErrors.join(" | "));
    await portalContext.close();

    // Older versions created anonymous library sessions in this same storage key.
    const legacyAnonContext = await browser.newContext({ viewport: { width: 1365, height: 900 } });
    await legacyAnonContext.addInitScript(() => localStorage.setItem("mockTeacherSession", JSON.stringify({
      access_token: "legacy-anonymous-token",
      refresh_token: "legacy-anonymous-refresh",
      user: { id: "legacy-anonymous", is_anonymous: true, app_metadata: {} }
    })));
    const legacyAnonPage = await legacyAnonContext.newPage();
    await legacyAnonPage.route("https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.120.0/+esm", route => route.fulfill({
      status: 200, contentType: "application/javascript",
      headers: { "Access-Control-Allow-Origin": "*" }, body: authMock
    }));
    await legacyAnonPage.goto(base + "/docentomgeving.html", { waitUntil: "networkidle" });
    await legacyAnonPage.locator("#visitor-panel").waitFor({ state: "visible" });
    assert.equal(await legacyAnonPage.locator("#access-denied").isVisible(), false,
      "Een oude anonieme bibliotheeksessie mag de centrale docentregistratie niet blokkeren");
    assert.equal(await legacyAnonPage.evaluate(() => localStorage.getItem("mockTeacherSession")), null,
      "De oude anonieme sessie moet automatisch worden beëindigd");
    await legacyAnonContext.close();

    // The publication library stays public. Only account-linked voting requires a teacher.
    const libraryMock = `
      window.__libraryFeedback = {
        votes: [],
        totals: [{ publication_id: "mock-publication", audience: "Beide", interesting_count: 3, not_interesting_count: 1 }],
        writes: [],
        deletes: []
      };
      window.supabase = {
        createClient(url, key, options) {
          window.__libraryClientOptions = options;
          const session = (() => {
            const raw = localStorage.getItem("mockLibrarySession");
            return raw ? JSON.parse(raw) : null;
          })();
          return {
            auth: {
              getSession: async () => ({ data: { session }, error: null }),
              getUser: async () => ({ data: { user: session?.user || null }, error: null }),
              signOut: async () => { localStorage.removeItem("mockLibrarySession"); return { error: null }; }
            },
            rpc: async name => name === "publication_feedback_totals"
              ? ({ data: window.__libraryFeedback.totals, error: null })
              : ({ data: null, error: { message: "Unexpected RPC " + name } }),
            from(table) {
              if (table !== "publication_feedback") throw new Error("Unexpected table " + table);
              const filters = {};
              let operation = "select";
              const query = {
                select() { operation = "select"; return query; },
                eq(column, value) { filters[column] = value; return query; },
                upsert: async payload => {
                  window.__libraryFeedback.writes.push(payload);
                  const index = window.__libraryFeedback.votes.findIndex(row =>
                    row.user_id === payload.user_id &&
                    row.publication_id === payload.publication_id &&
                    row.audience === payload.audience
                  );
                  if (index >= 0) window.__libraryFeedback.votes[index] = payload;
                  else window.__libraryFeedback.votes.push(payload);
                  return { data: payload, error: null };
                },
                delete() { operation = "delete"; return query; },
                then(resolve, reject) {
                  if (operation === "delete") {
                    window.__libraryFeedback.deletes.push({ ...filters });
                    window.__libraryFeedback.votes = window.__libraryFeedback.votes.filter(row =>
                      !Object.entries(filters).every(([key, value]) => row[key] === value)
                    );
                    return Promise.resolve({ data: null, error: null }).then(resolve, reject);
                  }
                  const rows = window.__libraryFeedback.votes.filter(row =>
                    Object.entries(filters).every(([key, value]) => row[key] === value)
                  );
                  return Promise.resolve({ data: rows, error: null }).then(resolve, reject);
                }
              };
              return query;
            },
            channel() {
              const channel = {
                on() { return channel; },
                subscribe(callback) { callback("SUBSCRIBED"); return channel; },
                track: async () => ({ error: null }),
                presenceState: () => ({})
              };
              return channel;
            }
          };
        }
      };
    `;
    const analyticsMock = `export function createClient() {
      return { from() { return { insert: async () => ({ error: null }) }; } };
    }`;
    await page.route("https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.120.0", route => route.fulfill({
      status: 200, contentType: "application/javascript", body: libraryMock
    }));
    await page.route("https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.120.0/+esm", route => route.fulfill({
      status: 200, contentType: "application/javascript", body: analyticsMock
    }));
    await page.goto(base + "/bibliotheek.html", { waitUntil: "networkidle" });
    assert.ok(await page.locator(".bs-topbar").isVisible(), "De docentbibliotheek moet dezelfde BioScope-navigatie tonen");
    assert.equal(await page.locator("iframe").count(), 0, "De docentbibliotheek mag niet in een iframe zijn ingebed");
    await page.waitForFunction(() => document.querySelector("#count")?.textContent.includes("36"));
    assert.ok(await page.locator("#feedback-login-link").isVisible(),
      "Een openbare bezoeker moet de bibliotheek kunnen gebruiken en een duidelijke route naar docentlogin zien");
    assert.ok(await page.locator("#cards button[data-value=interesting]:disabled").count() > 0,
      "Een openbare bezoeker mag geen publicatiestemmen uitbrengen");
    assert.deepEqual(await page.evaluate(() => window.__libraryFeedback.writes), [],
      "De openbare bibliotheek mag geen stem registreren zonder docentaccount");

    const libraryLegacyContext = await browser.newContext({ viewport: { width: 1365, height: 900 } });
    await libraryLegacyContext.addInitScript(() => {
      localStorage.setItem("bioAudience", "Beide");
      localStorage.setItem("mockLibrarySession", JSON.stringify({
        access_token: "legacy-anonymous-token",
        refresh_token: "legacy-anonymous-refresh",
        user: { id: "legacy-anonymous-library", is_anonymous: true, app_metadata: {} }
      }));
    });
    const libraryLegacy = await libraryLegacyContext.newPage();
    await libraryLegacy.route("https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.120.0", route => route.fulfill({
      status: 200, contentType: "application/javascript", body: libraryMock
    }));
    await libraryLegacy.route("https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.120.0/+esm", route => route.fulfill({
      status: 200, contentType: "application/javascript", body: analyticsMock
    }));
    await libraryLegacy.goto(base + "/bibliotheek.html", { waitUntil: "networkidle" });
    await libraryLegacy.waitForFunction(() => document.querySelector("#count")?.textContent.includes("36"));
    assert.equal(await libraryLegacy.evaluate(() => localStorage.getItem("mockLibrarySession")), null,
      "De openbare bibliotheek moet de oude anonieme stem-sessie beëindigen");
    assert.ok(await libraryLegacy.locator("#feedback-login-link").isVisible());
    await libraryLegacyContext.close();

    assert.ok(await page.locator("#tab-education").isVisible(), "De pedagogisch-didactische bibliotheek moet bereikbaar zijn");
    await page.locator("#tab-education").click();
    await page.waitForFunction(() => Number(document.querySelector("#count")?.textContent.match(/\d+/)?.[0] || 0) > 0);
    const educationCount = Number((await page.locator("#count").innerText()).match(/\d+/)[0]);
    assert.ok(educationCount > 0, "De pedagogisch-didactische publicaties moeten geladen worden");
    await page.locator("#tab-science").click();
    await page.waitForFunction(() => document.querySelector("#count")?.textContent.includes("36"));
    const initialCount = await page.locator("#count").innerText();
    assert.match(initialCount, /36 publicatie/);
    assert.match(await page.locator("#library-view-note").innerText(), /37 verdiepingen/);
    assert.match(await page.locator("#library-view-note").innerText(), /4 docentachtergrondkaarten/);
    await page.screenshot({ path: "artifacts/bioscope-library-desktop.png", fullPage: true });

    const desktopLayout = await page.evaluate(() => ({
      viewport: window.innerWidth,
      documentWidth: document.documentElement.scrollWidth,
      groupColumns: getComputedStyle(document.querySelector("#science-filter-groups")).gridTemplateColumns.split(" ").length,
      fieldsPerGroup: getComputedStyle(document.querySelector("#science-filters")).gridTemplateColumns.split(" ").length,
      searchColumns: getComputedStyle(document.querySelector(".search-row")).gridTemplateColumns.split(" ").length,
      duplicateIds: [...document.querySelectorAll("[id]")].map(el => el.id).filter((id, i, ids) => ids.indexOf(id) !== i)
    }));
    assert.equal(desktopLayout.groupColumns, 2, "Desktop: de twee filtergroepen moeten naast elkaar staan");
    assert.equal(desktopLayout.fieldsPerGroup, 3, "Desktop: de drie filters per groep moeten in één rij staan");
    assert.equal(desktopLayout.searchColumns, 3, "Desktop: zoekterm, waardering en wissen moeten één bedieningsrij vormen");
    assert.ok(desktopLayout.documentWidth <= desktopLayout.viewport, "Desktop: horizontale overflow in de pagina");
    assert.deepEqual(desktopLayout.duplicateIds, [], "De pagina bevat dubbele element-ID's");
    await page.locator(".filter-shell").screenshot({ path: "artifacts/science-filters-desktop.png" });

    // Search must include curriculum codes and biological classification, not just titles.
    await page.locator("#lesson-role-filter").selectOption("all");
    await page.waitForFunction(() => document.querySelector("#count")?.textContent.includes("77"));
    await page.locator("#search").fill("M5 DNA-replicatie");
    await page.waitForFunction(() => Number(document.querySelector("#count")?.textContent.match(/\d+/)?.[0] || 0) > 0);
    const curriculumSearchCount = Number((await page.locator("#count").innerText()).match(/\d+/)[0]);
    assert.ok(curriculumSearchCount > 0 && curriculumSearchCount < 77, "Zoeken op syllabuscode moet een gerichte selectie opleveren");

    await page.locator("#search").fill("DNA replicatie");
    await page.waitForFunction(() => Number(document.querySelector("#count")?.textContent.match(/\d+/)?.[0] || 0) > 0);
    const multiWordSearchCount = Number((await page.locator("#count").innerText()).match(/\d+/)[0]);
    assert.ok(multiWordSearchCount > 0 && multiWordSearchCount < 77, "Combinatie van losse zoektermen moet een gerichte selectie opleveren");
    await page.locator("#search").fill("");
    await page.locator("#lesson-role-filter").selectOption("all");
    await page.waitForFunction(() => document.querySelector("#count")?.textContent.includes("77"));
    assert.match(await page.locator("#library-view-note").innerText(), /alle 77 kaarten/);
    await page.locator("#lesson-role-filter").selectOption("Kernleskaart");
    await page.waitForFunction(() => document.querySelector("#count")?.textContent.includes("36"));

    await page.locator("#search").fill("");
    await page.locator("#study-type").selectOption({ label: "Review / synthese" });
    await page.waitForTimeout(100);
    const reviewCount = Number((await page.locator("#count").innerText()).match(/\d+/)[0]);
    assert.equal(reviewCount, 6, "Het onderzoekstypefilter moet de zes kernleskaarten met review/synthese tonen");
    await page.locator("#study-type").selectOption("all");
    await page.locator("#concept").selectOption({ label: "Biodiversiteit en ecosystemen" });
    await page.waitForTimeout(100);
    const themeCount = Number((await page.locator("#count").innerText()).match(/\d+/)[0]);
    assert.ok(themeCount >= 5 && themeCount < 77, "Hoofdthemafilter moet meerdere, maar niet alle publicaties tonen");

    await page.locator("#level-filter").selectOption("Vwo");
    await page.locator("#evidence-filter").selectOption("Ondersteunend bewijs");
    await page.locator("#clear").click();
    await page.waitForFunction(() => document.querySelector("#count")?.textContent.includes("36"));
    assert.equal(await page.locator("#search").inputValue(), "");
    assert.equal(await page.locator("#concept").inputValue(), "all");
    assert.equal(await page.locator("#study-type").inputValue(), "all");
    assert.equal(await page.locator("#level-filter").inputValue(), "all");
    assert.equal(await page.locator("#evidence-filter").inputValue(), "all");
    assert.equal(await page.locator("#lesson-role-filter").inputValue(), "Kernleskaart");
    assert.equal(await page.locator("#rating-filter").inputValue(), "all");

    // Mobile layout must stack the groups and controls without horizontal scrolling.
    await page.setViewportSize({ width: 390, height: 844 });
    await page.waitForTimeout(100);
    const mobileLayout = await page.evaluate(() => ({
      viewport: window.innerWidth,
      documentWidth: document.documentElement.scrollWidth,
      groupColumns: getComputedStyle(document.querySelector("#science-filter-groups")).gridTemplateColumns.split(" ").length,
      fieldsPerGroup: getComputedStyle(document.querySelector("#science-filters")).gridTemplateColumns.split(" ").length,
      searchColumns: getComputedStyle(document.querySelector(".search-row")).gridTemplateColumns.split(" ").length
    }));
    assert.equal(mobileLayout.groupColumns, 1, "Mobiel: filtergroepen moeten onder elkaar staan");
    assert.equal(mobileLayout.fieldsPerGroup, 1, "Mobiel: filtervelden moeten onder elkaar staan");
    assert.equal(mobileLayout.searchColumns, 1, "Mobiel: zoekbediening moet één kolom gebruiken");
    assert.ok(mobileLayout.documentWidth <= mobileLayout.viewport, "Mobiel: horizontale overflow in de pagina");
    await page.locator(".filter-shell").screenshot({ path: "artifacts/science-filters-mobile.png" });
    await page.screenshot({ path: "artifacts/bioscope-library-mobile.png", fullPage: true });

    // A verified teacher session can vote; the vote is tied to that permanent account.
    const libraryTeacherContext = await browser.newContext({ viewport: { width: 1365, height: 900 } });
    await libraryTeacherContext.addInitScript(() => {
      localStorage.setItem("bioAudience", "Beide");
      localStorage.setItem("mockLibrarySession", JSON.stringify({
        access_token: "mock-access-token",
        refresh_token: "mock-refresh-token",
        user: { id: "mock-teacher", email: "docent@example.test", app_metadata: { role: "teacher" }, is_anonymous: false }
      }));
    });
    const libraryTeacher = await libraryTeacherContext.newPage();
    const libraryTeacherErrors = [];
    libraryTeacher.on("pageerror", error => libraryTeacherErrors.push(error.message));
    await libraryTeacher.route("https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.120.0", route => route.fulfill({
      status: 200, contentType: "application/javascript", body: libraryMock
    }));
    await libraryTeacher.route("https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.120.0/+esm", route => route.fulfill({
      status: 200, contentType: "application/javascript", body: analyticsMock
    }));
    await libraryTeacher.goto(base + "/bibliotheek.html", { waitUntil: "networkidle" });
    await libraryTeacher.waitForFunction(() => document.querySelector("#count")?.textContent.includes("36"));
    assert.equal(await libraryTeacher.locator("#feedback-login-link").isVisible(), false,
      "Een ingelogde docent heeft geen aanvullende aanmeldlink nodig");
    assert.equal(await libraryTeacher.evaluate(() => window.__libraryClientOptions.auth.persistSession), true,
      "De bibliotheek moet dezelfde persistente Auth-sessie gebruiken als de centrale docentomgeving");
    const teacherVote = libraryTeacher.locator("#cards button[data-value=interesting]").first();
    await teacherVote.click();
    await libraryTeacher.waitForFunction(() => window.__libraryFeedback.writes.length === 1);
    const savedVote = await libraryTeacher.evaluate(() => window.__libraryFeedback.writes[0]);
    assert.equal(savedVote.user_id, "mock-teacher");
    assert.equal(savedVote.audience, "Beide");
    assert.equal(savedVote.rating, "interesting");
    assert.equal(await libraryTeacher.evaluate(() => window.__libraryFeedback.votes.length), 1);
    assert.deepEqual(libraryTeacherErrors, [],
      "JavaScript-fouten bij docentstemmen: " + libraryTeacherErrors.join(" | "));
    await libraryTeacherContext.close();

    assert.deepEqual(pageErrors, [], "JavaScript-fouten in de homepage: " + pageErrors.join(" | "));
    console.log(JSON.stringify({
      result: "PASS",
      initialCount,
      curriculumSearchCount,
      themeCount,
      desktopLayout,
      mobileLayout,
      screenshots: ["artifacts/science-filters-desktop.png", "artifacts/science-filters-mobile.png"],
      pageErrors
    }, null, 2));
  } finally {
    await browser.close();
  }
})().catch(error => {
  console.error(error);
  process.exit(1);
});
