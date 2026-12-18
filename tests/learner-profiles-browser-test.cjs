const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs");

const appHtml = fs.readFileSync("examenoefenen.html", "utf8");
assert.match(appHtml, /let learnerSession=false,learnerUserId=null,learnerSyncTimers=new Map\(\),learnerActivationToken=0,learnerAuthFlowBusy=false;/, "Session-generation and login-lock variables must be declared in module scope");

const mockModule = `
const profiles = new Map();
const progress = new Map();
globalThis.__bioscopeMockProgress = progress;
let currentUser = null;
let nextId = 0;
const userForEmail = email => [...profiles.values()].find(user => user.email === email) || null;
const result = data => ({ data, error: null });
export function createClient() {
  return {
    auth: {
      getSession: async () => result({ session: currentUser ? { user: currentUser } : null }),
      getUser: async () => result({ user: currentUser }),
      signInWithPassword: async ({ email, password }) => {
        const user = userForEmail(email);
        if (!user || user.pin !== password) return { data: { user: null }, error: { message: "Invalid login" } };
        currentUser = user;
        return result({ user });
      },
      signOut: async () => { currentUser = null; return result(null); }
    },
    functions: {
      invoke: async (name, { body } = {}) => {
        if (name === "bioscope-learner-accounts") {
          const code = "ABCD234567";
          const user = { id: "learner-" + (++nextId), email: code.toLowerCase() + "@learners.bioscope.invalid", pin: body.pin, app_metadata: { bioscope_account_type: "learner" }, is_anonymous: false };
          profiles.set(user.id, user);
          currentUser = user;
          return result({ learner_code: code });
        }
        if (name === "bioscope-delete-learner-account") {
          if (!currentUser) return { data: null, error: { message: "No session" } };
          profiles.delete(currentUser.id);
          progress.delete(currentUser.id);
          currentUser = null;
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
        insert() { return Promise.resolve(result(null)); },
        upsert(row) {
          const rows = progress.get(row.user_id) || new Map();
          rows.set(row.question_id, row);
          progress.set(row.user_id, rows);
          return Promise.resolve(result(null));
        },
        then(resolve, reject) {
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
    await page.goto("http://127.0.0.1:8000/examenoefenen.html", { waitUntil: "networkidle" });

    await page.locator("#showCreateLearner").click();
    await page.locator("#createLearnerPin").fill("49381726");
    await page.locator("#confirmLearnerPin").fill("49381726");
    await page.locator("#createLearnerSubmit").click();
    await page.locator("#learnerSignedIn").waitFor({ state: "visible" });
    await page.waitForFunction(() => /Voortgang is gesynchroniseerd/i.test(document.querySelector("#learnerAccountStatus")?.innerText || ""));
    assert.equal(await page.locator("#createdLearnerCode").innerText(), "ABCD234567");
    assert.equal(await page.locator("#learnerCodeNotice").isVisible(), true, "Creation must display the one-time learner code");
    await page.locator("#questionType").selectOption("open");
    const answerText = "Antwoord opgeslagen in het leerlingprofiel.";
    const answerInput = page.locator("#contextStage [data-response]").first();
    await answerInput.waitFor({ state: "visible" });
    const questionId = await answerInput.evaluate(el => el.closest("[data-question-id]")?.getAttribute("data-question-id"));
    assert.ok(questionId, "The selected open question must expose its question identifier");
    await answerInput.fill(answerText);
    await page.waitForTimeout(900);
    const answerWasSynced = await page.evaluate(({ questionId, answerText }) =>
      [...globalThis.__bioscopeMockProgress.values()].some(rows => rows.get(questionId)?.answer?.response === answerText),
      { questionId, answerText }
    );
    assert.equal(answerWasSynced, true, "An answer must be written to the learner's cloud-progress mock");

    await page.locator("#signOutLearner").click();
    await answerInput.evaluate(el => { el.value = ""; });
    await page.locator("#showLoginLearner").click();
    await page.locator("#loginLearnerCode").fill("abcd234567");
    await page.locator("#loginLearnerPin").fill("49381726");
    await page.locator("#loginLearnerSubmit").click();
    await page.locator("#learnerSignedIn").waitFor({ state: "visible" });
    await page.waitForFunction(() => /Voortgang is gesynchroniseerd/i.test(document.querySelector("#learnerAccountStatus")?.innerText || ""));
    assert.equal(await page.locator("#loginLearnerForm").isVisible(), false, "Successful login must close the login form");
    const restoredAnswer = page.locator("#contextStage [data-question-id=\"" + questionId + "\"] [data-response]");
    await restoredAnswer.waitFor({ state: "visible" });
    assert.equal(await restoredAnswer.inputValue(), answerText, "Cloud progress must be restored after signing back in");

    page.on("dialog", dialog => dialog.accept());
    await page.locator("#deleteLearnerAccount").click();
    await page.locator("#showLoginLearner").waitFor({ state: "visible" });
    assert.match(await page.locator("#learnerAccountStatus").innerText(), /definitief verwijderd/i);
    assert.equal(await page.locator("#learnerSignedIn").isVisible(), false, "Deleted account must no longer appear active");
    assert.deepEqual(errors, [], "Learner account lifecycle must not throw browser errors");
  } finally {
    await browser.close();
  }
  console.log("Learner profiles browser smoke test: signup, logout, login and deletion passed.");
})();
