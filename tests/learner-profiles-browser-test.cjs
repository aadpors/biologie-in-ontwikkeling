const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs");

const appHtml = fs.readFileSync("examenoefenen.html", "utf8");
assert.match(appHtml, /let learnerSession=false,learnerUserId=null,learnerSyncTimers=new Map\(\),learnerActivationToken=0,learnerAuthFlowBusy=false;/, "Session-generation and login-lock variables must be declared in module scope");

const mockModule = `
const readStored = (key, fallback) => {
  try { return JSON.parse(localStorage.getItem(key) || "null") ?? fallback; }
  catch { return fallback; }
};
const profiles = new Map(readStored("__bioscopeMockProfiles", []));
const progress = new Map(readStored("__bioscopeMockProgress", []).map(([id, rows]) => [id, new Map(rows)]));
const firstAttempts = new Map(readStored("__bioscopeMockFirstAttempts", []).map(([id, rows]) => [id, new Map(rows)]));
const aiAssistedQuestions = new Set(readStored("__bioscopeMockAiAssistedQuestions", []));
globalThis.__bioscopeMockAiAssistedQuestions = aiAssistedQuestions;
globalThis.__bioscopeMockOffline = localStorage.getItem("__bioscopeMockOffline") === "true";
globalThis.__bioscopeMockProgress = progress;
globalThis.__bioscopeMockFirstAttempts = firstAttempts;
globalThis.__bioscopeMockProfiles = profiles;
let currentUser = profiles.get(localStorage.getItem("__bioscopeMockCurrentUserId")) || null;
let authChangeCallback = null;
const persistMockState = () => {
  localStorage.setItem("__bioscopeMockProfiles", JSON.stringify([...profiles.entries()]));
  localStorage.setItem("__bioscopeMockProgress", JSON.stringify([...progress.entries()].map(([id, rows]) => [id, [...rows.entries()]])));
  localStorage.setItem("__bioscopeMockFirstAttempts", JSON.stringify([...firstAttempts.entries()].map(([id, rows]) => [id, [...rows.entries()]])));
  localStorage.setItem("__bioscopeMockAiAssistedQuestions", JSON.stringify([...aiAssistedQuestions]));
  if (currentUser) localStorage.setItem("__bioscopeMockCurrentUserId", currentUser.id);
  else localStorage.removeItem("__bioscopeMockCurrentUserId");
};
globalThis.__bioscopeMockForceSignOut = () => {
  currentUser = null;
  persistMockState();
  authChangeCallback?.("SIGNED_OUT", null);
};
let nextId = profiles.size;
const userForEmail = email => [...profiles.values()].find(user => user.email === email) || null;
const result = data => ({ data, error: null });
export function createClient() {
  return {
    auth: {
      onAuthStateChange: callback => {
        authChangeCallback = callback;
        return { data: { subscription: { unsubscribe() {} } } };
      },
      getSession: async () => result({ session: currentUser ? {
        user: currentUser,
        access_token: "mock-access:" + currentUser.id,
        refresh_token: "mock-refresh:" + currentUser.id
      } : null }),
      getUser: async () => result({ user: currentUser }),
      setSession: async ({ access_token, refresh_token }) => {
        const userId = String(access_token || "").replace(/^mock-access:/, "");
        const user = [...profiles.values()].find(candidate => candidate.id === userId) || null;
        if (!user || !refresh_token) return { data: { session: null, user: null }, error: { message: "Invalid session" } };
        currentUser = user;
        persistMockState();
        authChangeCallback?.("SIGNED_IN", { user });
        return result({ session: { access_token, refresh_token, user }, user });
      },
      signInWithPassword: async ({ email, password }) => {
        const user = userForEmail(email);
        if (!user || user.pin !== password) return { data: { user: null }, error: { message: "Invalid login" } };
        currentUser = user;
        persistMockState();
        authChangeCallback?.("SIGNED_IN", { user });
        return result({ user });
      },
      signOut: async () => { currentUser = null; persistMockState(); authChangeCallback?.("SIGNED_OUT", null); return result(null); }
    },
    rpc: async (name) => {
      if (name !== "get_bioscope_learner_stats" || !currentUser) return { data: null, error: { message: "Invalid RPC" } };
      const mine = [...(firstAttempts.get(currentUser.id) || new Map()).values()];
      const independentMine = mine.filter(row => row.independent !== false);
      const assistedCount = mine.length - independentMine.length;
      const earned = independentMine.reduce((sum, row) => sum + Number(row.earned_points), 0);
      const possible = independentMine.reduce((sum, row) => sum + Number(row.max_points), 0);
      const myProgress = [...(progress.get(currentUser.id) || new Map()).values()];
      const questionsMade = myProgress.filter(row => {
        const answer = row.answer || {};
        if (String(answer.choice || "").trim()) return true;
        if (typeof answer.response === "string") return Boolean(answer.response.trim());
        if (Array.isArray(answer.response)) return answer.response.length > 0 && answer.response.every(value => String(value ?? "").trim());
        return false;
      }).length;
      const peers = [...firstAttempts.entries()]
        .filter(([id, rows]) => id !== currentUser.id && profiles.has(id))
        .map(([, rows]) => [...rows.values()].filter(row => row.independent !== false))
        .filter(rows => rows.length >= 10)
        .map(values => values.reduce((sum, row) => sum + Number(row.earned_points), 0) /
          values.reduce((sum, row) => sum + Number(row.max_points), 0) * 100);
      const minePercentage = possible ? earned / possible * 100 : null;
      const below = minePercentage === null ? 0 : peers.filter(value => value < minePercentage).length;
      const equal = minePercentage === null ? 0 : peers.filter(value => value === minePercentage).length;
      const percentile = independentMine.length >= 10 && peers.length >= 10 ? Math.round((below + equal * 0.5) / peers.length * 1000) / 10 : null;
      return result([{ questions_made: questionsMade, scored_questions: mine.length,
        independent_questions: independentMine.length, assisted_questions: assistedCount,
        earned_points: earned, possible_points: possible, score_percentage: minePercentage,
        percentile, comparison_count: peers.length }]);
    },
    functions: {
      invoke: async (name, { body } = {}) => {
        if (name === "bioscope-learner-accounts") {
          const userId = ++nextId;
          const code = ["ABCD234567", "ABCD234568"][userId - 1] || "ABCD234569";
          const user = { id: "learner-" + userId, email: code.toLowerCase() + "@learners.bioscope.invalid", pin: body.pin, app_metadata: { bioscope_account_type: "learner" }, is_anonymous: false };
          profiles.set(user.id, user);
          currentUser = user;
          persistMockState();
          return result({ learner_code: code });
        }
        if (name === "bioscope-learner-login") {
          const code = String(body?.code || "").trim().toUpperCase().replace(/\s/g, "");
          const user = userForEmail(code.toLowerCase() + "@learners.bioscope.invalid");
          if (!user || user.pin !== body?.pin) {
            return { data: null, error: { message: "Invalid login", context: { status: 401 } } };
          }
          return result({ access_token: "mock-access:" + user.id, refresh_token: "mock-refresh:" + user.id });
        }
        if (name === "bioscope-delete-learner-account") {
          if (!currentUser) return { data: null, error: { message: "No session" } };
          profiles.delete(currentUser.id);
          progress.delete(currentUser.id);
          firstAttempts.delete(currentUser.id);
          currentUser = null;
          persistMockState();
          return result({ deleted: true });
        }
        return { data: null, error: { message: "Unknown function " + name } };
      }
    },
    from(table) {
      let userId = null;
      const query = {
        select() { return query; },
        eq(column, value) { if (column === "user_id") userId = value; return query; },
        maybeSingle() { return Promise.resolve(result(profiles.has(userId) ? { user_id: userId } : null)); },
        insert(row) {
          if (table !== "bioscope_learner_first_attempts") return Promise.resolve(result(null));
          if (globalThis.__bioscopeMockOffline) return Promise.resolve({ data: null, error: { message: "Network unavailable" } });
          const rows = firstAttempts.get(row.user_id) || new Map();
          if (rows.has(row.question_id)) return Promise.resolve({ data: null, error: { code: "23505", message: "Duplicate first attempt" } });
          const savedRow = { ...row, independent: !aiAssistedQuestions.has(row.question_id) };
          rows.set(row.question_id, savedRow);
          firstAttempts.set(row.user_id, rows);
          persistMockState();
          return Promise.resolve(result(null));
        },
        upsert(row) {
          if (globalThis.__bioscopeMockOffline) {
            return Promise.resolve({ data: null, error: { message: "Network unavailable" } });
          }
          const rows = progress.get(row.user_id) || new Map();
          rows.set(row.question_id, row);
          progress.set(row.user_id, rows);
          persistMockState();
          return Promise.resolve(result(null));
        },
        then(resolve, reject) {
          if (table === "bioscope_learner_progress" && globalThis.__bioscopeMockOffline) {
            return Promise.resolve({ data: null, error: { message: "Network unavailable" } }).then(resolve, reject);
          }
          const data = table === "bioscope_learner_progress" ? [...(progress.get(userId) || new Map()).values()] : [];
          return Promise.resolve(result(data)).then(resolve, reject);
        }
      };
      return query;
    }
  };
}
`;

(async () => {
  const browser = await chromium.launch({ headless: true });
  const errors = [];
  try {
    const page = await browser.newPage();
    page.on("pageerror", error => errors.push(error.message));
    await page.route("https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.120.0/+esm", route => route.fulfill({
      status: 200, contentType: "application/javascript",
      headers: { "Access-Control-Allow-Origin": "*" }, body: mockModule
    }));
    await page.route("http://127.0.0.1:8000/assets/bioscope-ai-coach-config.js", route => route.fulfill({
      status: 200,
      contentType: "application/javascript",
      body: 'window.BIOSCOPE_AI_COACH_CONFIG = Object.freeze({ enabled: true, releaseApproved: true, endpoint: "https://ai-test.example" });'
    }));
    await page.route("http://127.0.0.1:8000/ai-exam-bundles/manifest.json", route => route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        schemaVersion: 1,
        questions: {
          "havo-2021-t1-q01": { complete: true, available: true, approved: true, reviewStatus: "approved" },
          "havo-2021-t1-q03": { complete: true, available: true, approved: true, reviewStatus: "approved" },
          "havo-2021-t1-q05": { complete: true, available: false, approved: false, reviewStatus: "pending" },
          "havo-2021-t1-q06": { complete: false, available: true, approved: true, reviewStatus: "approved" }
        }
      })
    }));
    const aiRequests = [];
    let nextAiResponseHold = null;
    function holdNextAiResponse() {
      let markStarted, releaseResponse, markFinished;
      const started = new Promise(resolve => { markStarted = resolve; });
      const released = new Promise(resolve => { releaseResponse = resolve; });
      const finished = new Promise(resolve => { markFinished = resolve; });
      nextAiResponseHold = { markStarted, released, markFinished };
      return { started, release: releaseResponse, finished };
    }
    await page.route("https://ai-test.example/v1/assist", async route => {
      if (route.request().method() === "OPTIONS") {
        await route.fulfill({
          status: 204,
          headers: {
            "Access-Control-Allow-Origin": "http://127.0.0.1:8000",
            "Access-Control-Allow-Methods": "POST, OPTIONS",
            "Access-Control-Allow-Headers": "authorization, content-type"
          }
        });
        return;
      }
      const body = route.request().postDataJSON();
      aiRequests.push({
        body,
        authorization: route.request().headers().authorization || ""
      });
      await page.evaluate(questionId => {
        globalThis.__bioscopeMockAiAssistedQuestions.add(questionId);
        localStorage.setItem("__bioscopeMockAiAssistedQuestions",
          JSON.stringify([...globalThis.__bioscopeMockAiAssistedQuestions]));
      }, body.questionId);
      const responseHold = nextAiResponseHold;
      nextAiResponseHold = null;
      if (responseHold) {
        responseHold.markStarted();
        await responseHold.released;
      }
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        headers: {
          "Access-Control-Allow-Origin": "http://127.0.0.1:8000",
          "Cache-Control": "no-store"
        },
        body: JSON.stringify({
          status: "ok",
          answer: "Kijk eerst welke gegevens bij de vraag horen.",
          assistanceRecorded: true,
          affectsIndependentFirstAttempt: true
        })
      });
      responseHold?.markFinished();
    });
    await page.goto("http://127.0.0.1:8000/examenoefenen.html", { waitUntil: "networkidle" });

    await page.locator("#questionType").selectOption("open");
    const answerInput = page.locator("#contextStage [data-response]").first();
    await answerInput.waitFor({ state: "visible" });
    const questionId = await answerInput.evaluate(el => el.closest("[data-question-id]")?.getAttribute("data-question-id"));
    assert.ok(questionId, "The selected open question must expose its question identifier");
    const guestAnswerText = "Eerste poging gemaakt voordat een leerlingprofiel bestond.";
    await answerInput.fill(guestAnswerText);
    await page.locator('#contextStage [data-question-id="' + questionId + '"] [data-show-model]').click();
    const firstScoreButton = page.locator('#contextStage [data-question-id="' + questionId + '"] [data-score-value]').last();
    const chosenFirstScore = await firstScoreButton.getAttribute("data-score-value");
    await firstScoreButton.click();
    assert.equal(await page.evaluate(() => [...globalThis.__bioscopeMockFirstAttempts.values()].reduce((sum, rows) => sum + rows.size, 0)), 0,
      "Guest practice must stay local until the learner creates a profile");

    await page.locator("#showCreateLearner").click();
    await page.locator("#createLearnerPin").fill("49381726");
    await page.locator("#confirmLearnerPin").fill("49381726");
    await page.locator("#createLearnerSubmit").click();
    await page.locator("#learnerSignedIn").waitFor({ state: "visible" });
    await page.waitForFunction(() => /Voortgang is gesynchroniseerd/i.test(document.querySelector("#learnerAccountStatus")?.innerText || ""));
    assert.equal(await page.locator("#createdLearnerCode").innerText(), "ABCD234567");
    assert.equal(await page.locator("#learnerCodeNotice").isVisible(), true, "Creation must display the one-time learner code");

    await page.waitForFunction(({ questionId }) => [...globalThis.__bioscopeMockFirstAttempts.values()].some(rows => rows.has(questionId)), { questionId });
    await page.waitForFunction(() => document.querySelector("#learnerStatQuestions")?.innerText === "1");
    const firstAttemptSnapshot = await page.evaluate(({ questionId }) => {
      const firstLearner = [...globalThis.__bioscopeMockProfiles.values()].find(user => user.email === "abcd234567@learners.bioscope.invalid");
      return globalThis.__bioscopeMockFirstAttempts.get(firstLearner.id).get(questionId);
    }, { questionId });
    assert.equal(Number(firstAttemptSnapshot.earned_points), Number(chosenFirstScore), "A scored guest answer must become the learner's immutable first attempt when a profile is created");
    assert.ok((await page.locator("#learnerStatPoints").innerText()).includes(" / "), "The learner dashboard must show awarded and possible points");
    assert.equal(await page.locator("#learnerStatPercentile").innerText(), "—", "A percentile must remain hidden before the minimum comparison cohort exists");

    // Exercise the AI helper only in this browser test. The production flag remains disabled.
    const previousFilters = await page.evaluate(() =>
      ["level", "year", "period", "questionType"].map(id => [id, document.getElementById(id).value])
    );
    await page.locator("#level").selectOption("havo");
    await page.locator("#year").selectOption("2021");
    await page.locator("#period").selectOption("1");
    await page.locator("#questionType").selectOption("meerkeuze");
    const mcqCard = page.locator('#contextStage .question-item[data-type="meerkeuze"]').first();
    await mcqCard.waitFor({ state: "visible" });
    const aiQuestionId = await mcqCard.getAttribute("data-question-id");
    assert.ok(aiQuestionId && /^havo-2021-t1-q[0-9]+$/.test(aiQuestionId),
      "The AI browser test must select a known havo multiple-choice exam question");
    const aiTrigger = mcqCard.locator("[data-ai-open]");
    await aiTrigger.waitFor({ state: "visible" });
    assert.equal(await mcqCard.locator('[data-ai-help-type="formulate"]').count(), 0,
      "Formulation must be available only for open questions.");
    assert.equal(await mcqCard.locator('[data-ai-help-type="review"]').count(), 0,
      "Review must be available only for open questions.");
    const pendingSourceCard = page.locator('#contextStage .question-item[data-question-id="havo-2021-t1-q05"]');
    await pendingSourceCard.waitFor({ state: "visible" });
    assert.equal(await pendingSourceCard.locator("[data-ai-open]").count(), 0,
      "A question with a pending or unpublished source bundle must not show the AI helper.");
    await aiTrigger.click();
    assert.equal(await mcqCard.locator("[data-ai-disclaimer]").isVisible(), true,
      "The privacy warning must be shown before first AI use");
    const privacyDisclosure = await mcqCard.locator("[data-ai-disclaimer]").innerText();
    assert.match(privacyDisclosure, /contextfragmenten en afbeeldingen/i,
      "The privacy warning must disclose that context text and images are sent to the AI service.");
    assert.match(privacyDisclosure, /correctievoorschrift en een eventuele aanvulling/i,
      "The privacy warning must disclose that official assessment material may be sent.");
    assert.match(privacyDisclosure, /eerdere gesprekscontext/i,
      "The privacy warning must disclose that prior question-specific messages are included in follow-up requests.");
    assert.match(privacyDisclosure, /wordt niet in je leerlingprofiel opgeslagen/i,
      "The privacy warning must distinguish in-memory conversation from learner-profile storage.");
    assert.match(privacyDisclosure, /wordt wel vastgelegd dat je voor deze vraag AI-hulp hebt gebruikt/i,
      "The privacy warning must disclose minimal AI-use tracking for first-attempt independence.");
    assert.equal(await mcqCard.locator("[data-ai-accept]").isDisabled(), true,
      "Consent must require an explicit checkbox action");
    await mcqCard.locator("[data-ai-consent]").check();
    await mcqCard.locator("[data-ai-accept]").click();
    assert.equal(await mcqCard.locator("[data-ai-workspace]").isVisible(), true,
      "Accepting the privacy warning must unlock the question-specific AI controls");
    await mcqCard.locator('[data-ai-help-type="hint"]').click();
    await mcqCard.locator("[data-ai-answer]").waitFor({ state: "visible" });
    assert.equal(aiRequests.length, 1, "Selecting a help type must send exactly one request");
    assert.equal(aiRequests[0].body.questionId, aiQuestionId);
    assert.equal(aiRequests[0].body.helpType, "hint");
    assert.equal(aiRequests[0].body.answer, null,
      "Hints must not send a stored or model answer to the AI service");
    assert.equal(aiRequests[0].authorization, "Bearer mock-access:learner-1",
      "The AI endpoint must receive the current authenticated learner access token");
    assert.equal(await mcqCard.locator("[data-ai-answer]").innerText(),
      "Kijk eerst welke gegevens bij de vraag horen.\n\nLet op: deze AI-hulp is gegeven vóór je eerste beoordeelde poging. De latere score blijft zichtbaar, maar telt niet mee als zelfstandig behaalde punten voor je prestatie-index.");

    // Formulation is restricted to open questions and requires the learner's own draft.
    await page.locator("#questionType").selectOption("open");
    const openQuestionCard = page.locator('#contextStage .question-item[data-question-id="havo-2021-t1-q01"]');
    await openQuestionCard.waitFor({ state: "visible" });
    const incompleteOpenSourceCard = page.locator('#contextStage .question-item[data-question-id="havo-2021-t1-q06"]');
    await incompleteOpenSourceCard.waitFor({ state: "visible" });
    assert.equal(await incompleteOpenSourceCard.locator("[data-ai-open]").count(), 0,
      "An incomplete open-question bundle must not show the AI helper even if the manifest incorrectly marks it approved.");
    await openQuestionCard.locator("[data-ai-open]").click();
    assert.equal(await openQuestionCard.locator("[data-ai-workspace]").isVisible(), true,
      "Opening the AI helper for an approved open question must reveal its controls.");
    assert.equal(await openQuestionCard.locator('[data-ai-help-type="formulate"]').count(), 1);
    assert.equal(await openQuestionCard.locator('[data-ai-help-type="review"]').count(), 1);
    const requestsBeforeEmptyFormulation = aiRequests.length;
    // q01 was also used above for the guest-to-profile answer-transfer test.
    // Clear that pre-existing draft so this assertion really tests empty-input validation.
    await openQuestionCard.locator("[data-response]").fill("");
    assert.equal(await openQuestionCard.locator("[data-response]").inputValue(), "",
      "The formulation validation test must start without an existing learner draft.");
    await openQuestionCard.locator('[data-ai-help-type="formulate"]').click();
    await page.waitForFunction(() => /Schrijf eerst zelf een eerste antwoord/i.test(
      document.querySelector('#contextStage [data-question-id="havo-2021-t1-q01"] [data-ai-status]')?.innerText || ""
    ));
    assert.equal(aiRequests.length, requestsBeforeEmptyFormulation,
      "An empty formulation request must be blocked before any network request.");
    await openQuestionCard.locator("[data-response]").fill("Ik denk dat het proces leidt tot meer energie voor de cellen.");
    await openQuestionCard.locator('[data-ai-help-type="formulate"]').click();
    await openQuestionCard.locator("[data-ai-answer]").waitFor({ state: "visible" });
    assert.equal(aiRequests.at(-1).body.helpType, "formulate");
    assert.equal(aiRequests.at(-1).body.answer.response, "Ik denk dat het proces leidt tot meer energie voor de cellen.");

    await page.locator("#questionType").selectOption("meerkeuze");
    await mcqCard.waitFor({ state: "visible" });

    const attemptsBeforeAiAssistedScore = await page.evaluate(() => {
      const firstLearner = [...globalThis.__bioscopeMockProfiles.values()]
        .find(user => user.email === "abcd234567@learners.bioscope.invalid");
      return globalThis.__bioscopeMockFirstAttempts.get(firstLearner.id)?.size || 0;
    });
    assert.equal(attemptsBeforeAiAssistedScore, 1,
      "AI help before checking must not create an early first-attempt score");
    await mcqCard.locator("[data-choice-radio]").first().check();
    await mcqCard.locator("[data-check-answer]").click();
    await page.waitForFunction(({ aiQuestionId }) => {
      const firstLearner = [...globalThis.__bioscopeMockProfiles.values()]
        .find(user => user.email === "abcd234567@learners.bioscope.invalid");
      const row = globalThis.__bioscopeMockFirstAttempts.get(firstLearner.id)?.get(aiQuestionId);
      return row?.independent === false;
    }, { aiQuestionId });
    const assistedScoreSnapshot = await page.evaluate(({ aiQuestionId }) => {
      const firstLearner = [...globalThis.__bioscopeMockProfiles.values()]
        .find(user => user.email === "abcd234567@learners.bioscope.invalid");
      return globalThis.__bioscopeMockFirstAttempts.get(firstLearner.id).get(aiQuestionId);
    }, { aiQuestionId });
    assert.equal(assistedScoreSnapshot.independent, false,
      "The first score after a successful AI response must be marked as assisted");
    await page.waitForFunction(() => /1 zelfstandige eerste pogingen en 1 AI-geholpen eerste pogingen/i.test(document.querySelector("#learnerStatsNote")?.innerText || ""));
    const statsAfterAiAssistedScore = await page.evaluate(({ firstAttemptScore, firstAttemptMax }) => {
      const firstLearner = [...globalThis.__bioscopeMockProfiles.values()]
        .find(user => user.email === "abcd234567@learners.bioscope.invalid");
      const attempts = [...globalThis.__bioscopeMockFirstAttempts.get(firstLearner.id).values()];
      const independent = attempts.filter(row => row.independent !== false);
      return {
        independentQuestions: independent.length,
        assistedQuestions: attempts.length - independent.length,
        earned: independent.reduce((sum, row) => sum + Number(row.earned_points), 0),
        possible: independent.reduce((sum, row) => sum + Number(row.max_points), 0)
      };
    }, { firstAttemptScore: Number(firstAttemptSnapshot.earned_points), firstAttemptMax: Number(firstAttemptSnapshot.max_points) });
    assert.deepEqual(statsAfterAiAssistedScore, {
      independentQuestions: 1,
      assistedQuestions: 1,
      earned: Number(firstAttemptSnapshot.earned_points),
      possible: Number(firstAttemptSnapshot.max_points)
    }, "An AI-assisted first score must stay visible as assisted but must not change the independent points ratio");

    await page.evaluate(filters => {
      for (const [id, value] of filters) document.getElementById(id).value = value;
      for (const id of ["level", "year", "period", "questionType"]) {
        document.getElementById(id).dispatchEvent(new Event("change", { bubbles: true }));
      }
    }, previousFilters);
    await answerInput.waitFor({ state: "visible" });

    const answerText = "Antwoord opgeslagen in het leerlingprofiel.";
    await answerInput.fill(answerText);
    await page.waitForTimeout(900);
    const answerWasSynced = await page.evaluate(({ questionId, answerText }) =>
      [...globalThis.__bioscopeMockProgress.values()].some(rows => rows.get(questionId)?.answer?.response === answerText),
      { questionId, answerText }
    );
    assert.equal(answerWasSynced, true, "An answer must be written to the learner's cloud-progress mock");

    // Simulate an offline edit. It must remain in the account-scoped queue,
    // then upload automatically when the browser reports that it is online.
    await page.evaluate(() => {
      globalThis.__bioscopeMockOffline = true;
      localStorage.setItem("__bioscopeMockOffline", "true");
    });
    const offlineAnswer = "Antwoord ingevoerd terwijl de verbinding weg was.";
    await answerInput.fill(offlineAnswer);
    await page.waitForTimeout(900);
    const offlineSnapshot = await page.evaluate(({ questionId }) => {
      const firstLearner = [...globalThis.__bioscopeMockProfiles.values()].find(user => user.email === "abcd234567@learners.bioscope.invalid");
      const queue = JSON.parse(localStorage.getItem("bioscopeLearnerPending:" + firstLearner.id) || "{}");
      const cloud = globalThis.__bioscopeMockProgress.get(firstLearner.id).get(questionId);
      return { queued: queue[questionId]?.answer?.response || "", cloud: cloud?.answer?.response || "" };
    }, { questionId });
    assert.equal(offlineSnapshot.queued, offlineAnswer, "An offline answer must remain in the account-specific pending queue");
    assert.notEqual(offlineSnapshot.cloud, offlineAnswer, "An offline answer must not be reported as uploaded before the connection returns");

    // Reload while still offline. The locally pending answer must reappear in
    // the learner interface even though the cloud progress query fails.
    await page.reload({ waitUntil: "networkidle" });
    await page.locator("#learnerSignedIn").waitFor({ state: "visible" });
    const restoredOfflineInput = page.locator('#contextStage [data-question-id="' + questionId + '"] [data-response]');
    await restoredOfflineInput.waitFor({ state: "visible" });
    assert.equal(await restoredOfflineInput.inputValue(), offlineAnswer,
      "A page reload while offline must restore the pending answer from local storage");
    assert.match(await page.locator("#learnerAccountStatus").innerText(), /lokaal bewaarde antwoorden zijn hersteld/i,
      "The interface must explain that local progress is restored while cloud data is unavailable");
    const queueAfterReload = await page.evaluate(({ questionId }) => {
      const firstLearner = [...globalThis.__bioscopeMockProfiles.values()].find(user => user.email === "abcd234567@learners.bioscope.invalid");
      return JSON.parse(localStorage.getItem("bioscopeLearnerPending:" + firstLearner.id) || "{}")[questionId]?.answer?.response || "";
    }, { questionId });
    assert.equal(queueAfterReload, offlineAnswer, "A failed offline cloud read must not clear the pending queue");

    await page.evaluate(() => {
      globalThis.__bioscopeMockOffline = false;
      localStorage.setItem("__bioscopeMockOffline", "false");
      window.dispatchEvent(new Event("online"));
    });
    await page.waitForFunction(({ questionId, offlineAnswer }) => {
      const firstLearner = [...globalThis.__bioscopeMockProfiles.values()].find(user => user.email === "abcd234567@learners.bioscope.invalid");
      const queue = JSON.parse(localStorage.getItem("bioscopeLearnerPending:" + firstLearner.id) || "{}");
      const cloud = globalThis.__bioscopeMockProgress.get(firstLearner.id).get(questionId);
      return cloud?.answer?.response === offlineAnswer && !Object.prototype.hasOwnProperty.call(queue, questionId);
    }, { questionId, offlineAnswer });
    const retriedAnswer = await page.evaluate(({ questionId }) => {
      const firstLearner = [...globalThis.__bioscopeMockProfiles.values()].find(user => user.email === "abcd234567@learners.bioscope.invalid");
      return globalThis.__bioscopeMockProgress.get(firstLearner.id).get(questionId)?.answer?.response;
    }, { questionId });
    assert.equal(retriedAnswer, offlineAnswer, "The pending answer must upload automatically after the online event without requiring another reload");
    const immutableFirstAttemptAfterRetry = await page.evaluate(({ questionId }) => {
      const firstLearner = [...globalThis.__bioscopeMockProfiles.values()].find(user => user.email === "abcd234567@learners.bioscope.invalid");
      return globalThis.__bioscopeMockFirstAttempts.get(firstLearner.id).get(questionId);
    }, { questionId });
    assert.equal(Number(immutableFirstAttemptAfterRetry.earned_points), Number(firstAttemptSnapshot.earned_points),
      "Later edits and offline retries must never replace the first scored attempt");

    // Simulate Supabase invalidating a learner session outside the page's
    // explicit logout button (for example after refresh-token rejection).
    await page.evaluate(() => globalThis.__bioscopeMockForceSignOut());
    await page.locator("#learnerSignedIn").waitFor({ state: "hidden" });
    assert.match(await page.locator("#learnerAccountStatus").innerText(), /aanmelding is beëindigd/i,
      "A remote Auth sign-out must clear the active learner UI");
    await page.locator("#showLoginLearner").click();
    await page.locator("#loginLearnerCode").fill("abcd234567");
    await page.locator("#loginLearnerPin").fill("49381726");
    await page.locator("#loginLearnerSubmit").click();
    await page.locator("#learnerSignedIn").waitFor({ state: "visible" });
    await page.waitForFunction(() => /Voortgang is gesynchroniseerd/i.test(document.querySelector("#learnerAccountStatus")?.innerText || ""));



    await page.locator("#signOutLearner").click();
    await answerInput.evaluate(el => { el.value = ""; });

    // A second learner on the same browser must not inherit the first learner's answer.
    await page.locator("#showCreateLearner").click();
    await page.locator("#createLearnerPin").fill("58391726");
    await page.locator("#confirmLearnerPin").fill("58391726");
    await page.locator("#createLearnerSubmit").click();
    await page.locator("#learnerSignedIn").waitFor({ state: "visible" });
    await page.waitForFunction(() => /Voortgang is gesynchroniseerd/i.test(document.querySelector("#learnerAccountStatus")?.innerText || ""));
    const secondLearnerCode = await page.locator("#createdLearnerCode").innerText();
    assert.equal(secondLearnerCode, "ABCD234568");
    const secondLearnerAnswer = page.locator("#contextStage [data-question-id=\"" + questionId + "\"] [data-response]");
    await secondLearnerAnswer.waitFor({ state: "visible" });
    assert.equal(await secondLearnerAnswer.inputValue(), "", "A second learner must not inherit the first learner's local or cloud answer");

    await page.locator("#signOutLearner").click();

    const remoteAnswer = "Nieuwste antwoord vanaf een ander apparaat.";
    await page.evaluate(({ questionId, remoteAnswer }) => {
      const firstLearner = [...globalThis.__bioscopeMockProfiles.values()].find(user => user.email === "abcd234567@learners.bioscope.invalid");
      const rows = globalThis.__bioscopeMockProgress.get(firstLearner.id);
      const existing = rows.get(questionId);
      rows.set(questionId, { ...existing, answer: { response: remoteAnswer }, updated_at: new Date(Date.now() + 60000).toISOString() });
      const stale = { ...existing, answer: { response: "Oud lokaal antwoord." }, updated_at: new Date(Date.now() - 60000).toISOString() };
      localStorage.setItem("bioscopeLearnerPending:" + firstLearner.id, JSON.stringify({ [questionId]: stale }));
    }, { questionId, remoteAnswer });

    await page.locator("#showLoginLearner").click();
    await page.locator("#loginLearnerCode").fill("abcd234567");
    await page.locator("#loginLearnerPin").fill("49381726");
    await page.locator("#loginLearnerSubmit").click();
    await page.locator("#learnerSignedIn").waitFor({ state: "visible" });
    await page.waitForFunction(() => /Voortgang is gesynchroniseerd/i.test(document.querySelector("#learnerAccountStatus")?.innerText || ""));
    assert.equal(await page.locator("#loginLearnerForm").isVisible(), false, "Successful login must close the login form");
    const restoredAnswer = page.locator("#contextStage [data-question-id=\"" + questionId + "\"] [data-response]");
    await restoredAnswer.waitFor({ state: "visible" });
    assert.equal(await restoredAnswer.inputValue(), remoteAnswer, "A newer answer from another device must win over an older local pending snapshot");
    const cloudAnswerAfterRestore = await page.evaluate(({ questionId }) => {
      const firstLearner = [...globalThis.__bioscopeMockProfiles.values()].find(user => user.email === "abcd234567@learners.bioscope.invalid");
      return globalThis.__bioscopeMockProgress.get(firstLearner.id).get(questionId)?.answer?.response;
    }, { questionId });
    assert.equal(cloudAnswerAfterRestore, remoteAnswer, "Stale local data must not overwrite the newer cloud answer");

    // AI conversation history belongs to one learner session only. A response
    // that arrives after account switching must not repopulate the new session.
    const filtersBeforeAiIsolationTest = await page.evaluate(() =>
      ["level", "year", "period", "questionType"].map(id => [id, document.getElementById(id).value])
    );
    await page.locator("#level").selectOption("havo");
    await page.locator("#year").selectOption("2021");
    await page.locator("#period").selectOption("1");
    await page.locator("#questionType").selectOption("meerkeuze");
    const firstLearnerAiCard = page.locator('#contextStage .question-item[data-type="meerkeuze"]').first();
    await firstLearnerAiCard.waitFor({ state: "visible" });
    await firstLearnerAiCard.locator("[data-ai-open]").click();
    if (await firstLearnerAiCard.locator("[data-ai-disclaimer]").isVisible()) {
      await firstLearnerAiCard.locator("[data-ai-consent]").check();
      await firstLearnerAiCard.locator("[data-ai-accept]").click();
    }
    await firstLearnerAiCard.locator('[data-ai-help-type="hint"]').click();
    await firstLearnerAiCard.locator("[data-ai-answer]").waitFor({ state: "visible" });

    const heldAiResponse = holdNextAiResponse();
    await firstLearnerAiCard.locator('[data-ai-help-type="hint"]').click();
    await heldAiResponse.started;
    assert.equal(aiRequests.at(-1).body.history.length, 2,
      "A second request by the same learner should carry only that learner's conversation history");

    await page.locator("#signOutLearner").click();
    await page.locator("#learnerSignedIn").waitFor({ state: "hidden" });
    await page.locator("#showLoginLearner").click();
    await page.locator("#loginLearnerCode").fill(secondLearnerCode.toLowerCase());
    await page.locator("#loginLearnerPin").fill("58391726");
    await page.locator("#loginLearnerSubmit").click();
    await page.locator("#learnerSignedIn").waitFor({ state: "visible" });
    await page.waitForFunction(() => /Voortgang is gesynchroniseerd/i.test(document.querySelector("#learnerAccountStatus")?.innerText || ""));

    heldAiResponse.release();
    await heldAiResponse.finished;
    await page.waitForTimeout(50);

    const secondLearnerAiCard = page.locator('#contextStage .question-item[data-type="meerkeuze"]').first();
    await secondLearnerAiCard.waitFor({ state: "visible" });
    await secondLearnerAiCard.locator("[data-ai-open]").click();
    assert.equal(await secondLearnerAiCard.locator("[data-ai-disclaimer]").isVisible(), true,
      "A different learner must receive their own privacy warning");
    await secondLearnerAiCard.locator("[data-ai-consent]").check();
    await secondLearnerAiCard.locator("[data-ai-accept]").click();
    await secondLearnerAiCard.locator('[data-ai-help-type="hint"]').click();
    await secondLearnerAiCard.locator("[data-ai-answer]").waitFor({ state: "visible" });
    assert.deepEqual(aiRequests.at(-1).body.history, [],
      "A second learner must not receive conversation history or a late response from the previous learner");
    assert.equal(aiRequests.at(-1).authorization, "Bearer mock-access:learner-2",
      "The second learner's AI request must use only the second learner's session");

    await page.locator("#signOutLearner").click();
    await page.locator("#learnerSignedIn").waitFor({ state: "hidden" });
    await page.locator("#showLoginLearner").click();
    await page.locator("#loginLearnerCode").fill("abcd234567");
    await page.locator("#loginLearnerPin").fill("49381726");
    await page.locator("#loginLearnerSubmit").click();
    await page.locator("#learnerSignedIn").waitFor({ state: "visible" });
    await page.waitForFunction(() => /Voortgang is gesynchroniseerd/i.test(document.querySelector("#learnerAccountStatus")?.innerText || ""));
    await page.evaluate(filters => {
      for (const [id, value] of filters) document.getElementById(id).value = value;
      for (const id of ["level", "year", "period", "questionType"]) {
        document.getElementById(id).dispatchEvent(new Event("change", { bubbles: true }));
      }
    }, filtersBeforeAiIsolationTest);
    await page.locator("#contextStage [data-question-id='" + questionId + "'] [data-response]").waitFor({ state: "visible" });

    page.on("dialog", dialog => dialog.accept());
    await page.locator("#deleteLearnerAccount").click();
    await page.locator("#showLoginLearner").waitFor({ state: "visible" });
    assert.match(await page.locator("#learnerAccountStatus").innerText(), /definitief verwijderd/i);
    assert.equal(await page.locator("#learnerSignedIn").isVisible(), false, "Deleted account must no longer appear active");

    // Deleting learner one must not delete learner two or make its profile inaccessible.
    await page.locator("#showLoginLearner").click();
    await page.locator("#loginLearnerCode").fill(secondLearnerCode);
    await page.locator("#loginLearnerPin").fill("58391726");
    await page.locator("#loginLearnerSubmit").click();
    await page.locator("#learnerSignedIn").waitFor({ state: "visible" });
    await page.waitForFunction(() => /Voortgang is gesynchroniseerd/i.test(document.querySelector("#learnerAccountStatus")?.innerText || ""));
    const remainingLearnerAnswer = page.locator("#contextStage [data-question-id=\"" + questionId + "\"] [data-response]");
    await remainingLearnerAnswer.waitFor({ state: "visible" });
    assert.equal(await remainingLearnerAnswer.inputValue(), "", "The second learner must remain separate after the first learner is deleted");
    await page.locator("#deleteLearnerAccount").click();
    await page.locator("#showLoginLearner").waitFor({ state: "visible" });

    assert.deepEqual(errors, [], "Learner account lifecycle and same-browser account isolation must not throw browser errors");
  } finally {
    await browser.close();
  }
  console.log("Learner profiles browser smoke test: signup, logout, login and deletion passed.");
})();
