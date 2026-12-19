import assert from "node:assert/strict";
import fs from "node:fs";
import { randomInt, randomUUID } from "node:crypto";
import { chromium } from "playwright";

const html = fs.readFileSync("examenoefenen.html", "utf8");
const config = html.match(/createClient\("(https:\/\/[^"]+\.supabase\.co)","(sb_publishable_[^"]+)"\s*,/);
assert.ok(config, "The learner page must expose its existing public Supabase URL and publishable key.");

const projectUrl = config[1].replace(/\/$/, "");
const publishableKey = config[2];
const origin = "https://aadpors.github.io";

function isWeakPin(pin) {
  if (/^(\d)\1+$/.test(pin) || /^(\d{1,4})\1+$/.test(pin)) return true;
  if ("0123456789".includes(pin) || "9876543210".includes(pin)) return true;
  const digits = [...pin].map(Number);
  if (digits.every((digit, index) => digit === (digits[0] + index) % 10)) return true;
  if (digits.every((digit, index) => digit === (digits[0] - index + 10) % 10)) return true;
  if ([1, 2, 3].some(step => digits.every((digit, index) =>
    index === 0 || digit === (digits[index - 1] + step) % 10))) return true;
  return false;
}

function makePin() {
  for (let attempt = 0; attempt < 100; attempt++) {
    const pin = String(randomInt(1_000_000_000, 10_000_000_000));
    if (!isWeakPin(pin)) return pin;
  }
  throw new Error("Could not generate a strong temporary test PIN.");
}

async function request(functionName, body, accessToken) {
  const headers = {
    apikey: publishableKey,
    origin,
    accept: "application/json",
    "content-type": "application/json"
  };
  if (accessToken) headers.authorization = "Bearer " + accessToken;
  const response = await fetch(projectUrl + "/functions/v1/" + functionName, {
    method: "POST",
    headers,
    body: JSON.stringify(body ?? {}),
    signal: AbortSignal.timeout(25000)
  });
  const raw = await response.text();
  let payload = null;
  try { payload = raw ? JSON.parse(raw) : null; } catch { /* retain only status in test errors */ }
  return { response, payload };
}

async function restRequest(path, accessToken, { method = "GET", body, prefer } = {}) {
  const headers = {
    apikey: publishableKey,
    authorization: "Bearer " + accessToken,
    origin,
    accept: "application/json"
  };
  if (body !== undefined) headers["content-type"] = "application/json";
  if (prefer) headers.prefer = prefer;
  const response = await fetch(projectUrl + "/rest/v1/" + path, {
    method,
    headers,
    ...(body === undefined ? {} : { body: JSON.stringify(body) }),
    signal: AbortSignal.timeout(20000)
  });
  const raw = await response.text();
  let payload = null;
  try { payload = raw ? JSON.parse(raw) : null; } catch { /* retain status without exposing response data */ }
  return { response, payload };
}

async function learnerProgress(userId, questionId, token) {
  const query = new URLSearchParams({
    select: "user_id,question_id,answer,self_score,answer_model_revealed,updated_at",
    user_id: "eq." + userId,
    question_id: "eq." + questionId
  });
  const result = await restRequest("bioscope_learner_progress?" + query, token);
  assert.equal(result.response.status, 200,
    "The authenticated learner session could not read its own progress: HTTP " + result.response.status);
  assert.ok(Array.isArray(result.payload), "Progress read must return an array.");
  return result.payload;
}

async function verifyHostedBrowserSync(learnerCode, pin, userId, accessToken) {
  const browser = await chromium.launch({ headless: true });
  const pageErrors = [];
  let contextOne;
  let contextTwo;

  async function signInInNewBrowserContext(label) {
    const context = await browser.newContext();
    const page = await context.newPage();
    page.setDefaultTimeout(25000);
    page.on("pageerror", error => pageErrors.push(label + ": " + error.message));
    await page.goto("http://localhost:3000/examenoefenen.html", {
      waitUntil: "networkidle",
      timeout: 45000
    });
    await page.locator("#showLoginLearner").click();
    await page.locator("#loginLearnerCode").fill(learnerCode);
    await page.locator("#loginLearnerPin").fill(pin);
    await page.locator("#loginLearnerSubmit").click();
    await page.locator("#learnerSignedIn").waitFor({ state: "visible", timeout: 30000 });
    await page.waitForFunction(() =>
      /Voortgang is gesynchroniseerd/i.test(
        document.querySelector("#learnerAccountStatus")?.innerText || ""
      ), null, { timeout: 30000 });
    await page.locator("#questionType").selectOption("open");
    return { context, page };
  }

  async function answerInputFor(page, questionId) {
    const input = page.locator(
      '#contextStage [data-question-id="' + questionId + '"] [data-response]'
    );
    await input.waitFor({ state: "visible", timeout: 25000 });
    return input;
  }

  async function waitForCloudAnswer(questionId, expectedAnswer) {
    for (let attempt = 0; attempt < 20; attempt++) {
      const rows = await learnerProgress(userId, questionId, accessToken);
      if (rows[0]?.answer?.response === expectedAnswer) return rows[0];
      await new Promise(resolve => setTimeout(resolve, 500));
    }
    throw new Error("Hosted browser answer was not synchronized to Supabase.");
  }

  try {
    const first = await signInInNewBrowserContext("browser-one");
    contextOne = first.context;

    const firstInput = first.page.locator("#contextStage [data-response]").first();
    await firstInput.waitFor({ state: "visible", timeout: 25000 });
    const questionId = await firstInput.evaluate(el =>
      el.closest("[data-question-id]")?.getAttribute("data-question-id")
    );
    assert.ok(questionId, "The hosted browser must select a real open question.");

    const answerFromBrowserOne = "Opgeslagen vanuit de eerste browsercontext.";
    await firstInput.fill(answerFromBrowserOne);
    await waitForCloudAnswer(questionId, answerFromBrowserOne);

    // The second context signs in only after device one has saved its answer,
    // so the test proves an actual fresh-session restore from hosted storage.
    const second = await signInInNewBrowserContext("browser-two");
    contextTwo = second.context;
    const secondInput = await answerInputFor(second.page, questionId);
    await second.page.waitForFunction(({ questionId, expected }) => {
      const question = [...document.querySelectorAll("#contextStage [data-question-id]")]
        .find(node => node.getAttribute("data-question-id") === questionId);
      return question?.querySelector("[data-response]")?.value === expected;
    }, { questionId, expected: answerFromBrowserOne }, { timeout: 30000 });
    assert.equal(await secondInput.inputValue(), answerFromBrowserOne,
      "A second browser context must restore the answer saved by the first.");

    const answerFromBrowserTwo = "Bijgewerkt vanuit de tweede browsercontext.";
    await secondInput.fill(answerFromBrowserTwo);
    await waitForCloudAnswer(questionId, answerFromBrowserTwo);

    await first.page.reload({ waitUntil: "networkidle", timeout: 45000 });
    await first.page.locator("#learnerSignedIn").waitFor({ state: "visible", timeout: 30000 });
    await first.page.waitForFunction(() =>
      /Voortgang is gesynchroniseerd/i.test(
        document.querySelector("#learnerAccountStatus")?.innerText || ""
      ), null, { timeout: 30000 });
    await first.page.locator("#questionType").selectOption("open");
    const reloadedFirstInput = await answerInputFor(first.page, questionId);
    assert.equal(await reloadedFirstInput.inputValue(), answerFromBrowserTwo,
      "Reloading the first browser context must restore the newer answer from the second context.");

    assert.deepEqual(pageErrors, [],
      "The hosted learner UI must not produce browser-side JavaScript errors.");
  } finally {
    await contextTwo?.close();
    await contextOne?.close();
    await browser.close();
  }
}

async function writeLearnerProgress(userId, questionId, answerText, token) {
  const query = new URLSearchParams({
    on_conflict: "user_id,question_id",
    select: "user_id,question_id,answer,self_score,answer_model_revealed,updated_at"
  });
  return restRequest("bioscope_learner_progress?" + query, token, {
    method: "POST",
    body: [{
      user_id: userId,
      question_id: questionId,
      answer: { response: answerText },
      self_score: answerText === "saved-from-device-two" ? 90 : 80,
      answer_model_revealed: answerText === "saved-from-device-two"
    }],
    prefer: "resolution=merge-duplicates,return=representation"
  });
}

async function passwordLogin(code, pin) {
  const response = await fetch(projectUrl + "/auth/v1/token?grant_type=password", {
    method: "POST",
    headers: {
      apikey: publishableKey,
      "content-type": "application/json",
      accept: "application/json"
    },
    body: JSON.stringify({
      email: code.toLowerCase() + "@learners.bioscope.invalid",
      password: pin
    }),
    signal: AbortSignal.timeout(20000)
  });
  const payload = await response.json().catch(() => null);
  return { response, payload };
}

const pin = makePin();
let learnerCode = "";
let accessToken = "";
let accountCreated = false;
let accountDeleted = false;
let primaryError = null;

async function cleanup() {
  if (!accountCreated || accountDeleted) return;

  // If the Edge login did not return a session, use the standard password grant
  // solely to obtain a session for the account-deletion Edge Function.
  if (!accessToken && learnerCode) {
    const login = await request("bioscope-learner-login", {
      code: learnerCode, pin
    });
    if (login.response.ok && login.payload?.access_token) {
      accessToken = login.payload.access_token;
    } else {
      const fallback = await passwordLogin(learnerCode, pin);
      if (fallback.response.ok && fallback.payload?.access_token) {
        accessToken = fallback.payload.access_token;
      }
    }
  }

  if (accessToken) {
    const deletion = await request(
      "bioscope-delete-learner-account", {}, accessToken
    );
    if (deletion.response.ok && deletion.payload?.deleted === true) {
      accountDeleted = true;
    }
  }

  // A retry can report that no profile remains if a previous delete response
  // was lost. Confirm removal by verifying that a fresh password login fails.
  if (!accountDeleted && learnerCode) {
    const afterCleanup = await passwordLogin(learnerCode, pin);
    if (afterCleanup.response.status === 400 || afterCleanup.response.status === 401) {
      accountDeleted = true;
    }
  }

  if (!accountDeleted) {
    throw new Error(
      "CRITICAL: the temporary hosted learner account could not be confirmed deleted. " +
      "Manual production cleanup is required; credentials were not printed."
    );
  }
}

try {
  const signup = await request("bioscope-learner-accounts", { pin });
  assert.equal(signup.response.status, 201,
    "Temporary learner registration failed with HTTP " + signup.response.status);
  learnerCode = String(signup.payload?.learner_code || "");
  assert.match(learnerCode, /^[23456789ABCDEFGHJKLMNPQRSTUVWXYZ]{10}$/,
    "Registration did not return a valid learner code.");
  accountCreated = true;

  const login = await request("bioscope-learner-login", {
    code: learnerCode,
    pin
  });
  assert.equal(login.response.status, 200,
    "Temporary learner login failed with HTTP " + login.response.status);
  const accessTokenValue = login.payload?.access_token;
  const refreshTokenValue = login.payload?.refresh_token;
  assert.equal(typeof accessTokenValue, "string",
    "Login response did not contain an access token.");
  assert.equal(typeof refreshTokenValue, "string",
    "Login response did not contain a refresh token.");
  // Token formats and lengths are implementation details of Supabase Auth.
  // The actual access token is verified immediately below against /auth/v1/user.
  // Validate that both values are present, then prove the access token with
  // the Auth user endpoint below instead of imposing arbitrary length limits.
  accessToken = accessTokenValue.trim();
  assert.ok(accessToken.length > 0 && refreshTokenValue.trim().length > 0,
    "Login response contained an empty Supabase session token.");

  const userResponse = await fetch(projectUrl + "/auth/v1/user", {
    headers: {
      apikey: publishableKey,
      authorization: "Bearer " + accessToken,
      accept: "application/json"
    },
    signal: AbortSignal.timeout(20000)
  });
  const user = await userResponse.json().catch(() => null);
  assert.equal(userResponse.status, 200,
    "The returned access token could not be validated with Supabase Auth.");
  assert.equal(user?.app_metadata?.bioscope_account_type, "learner",
    "The authenticated account is not marked as a learner.");
  assert.ok(user?.id, "Supabase Auth must return the learner user ID.");

  // Verify that the authenticated learner can read the profile provisioned
  // by the registration Edge Function under the production RLS policy.
  const profile = await restRequest("bioscope_learner_profiles?select=user_id", accessToken);
  assert.equal(profile.response.status, 200,
    "The learner could not read its own profile through PostgREST.");
  assert.deepEqual(profile.payload, [{ user_id: user.id }],
    "RLS must expose exactly the authenticated learner's own profile.");

  // Exercise the actual learner UI in two isolated Chromium browser contexts
  // against the hosted production Auth and PostgREST endpoints.
  await verifyHostedBrowserSync(learnerCode, pin, user.id, accessToken);

  // Device one writes a real progress record to the hosted production database.
  const questionId = "hosted-lifecycle-" + randomUUID();
  const firstWrite = await writeLearnerProgress(
    user.id, questionId, "saved-from-device-one", accessToken
  );
  assert.equal(firstWrite.response.status, 201,
    "Device one could not create a progress row: HTTP " + firstWrite.response.status);
  assert.equal(firstWrite.payload?.length, 1,
    "Device one must receive the inserted progress row.");
  assert.equal(firstWrite.payload[0].answer?.response, "saved-from-device-one",
    "The first device's answer must be stored.");
  assert.ok(firstWrite.payload[0].updated_at,
    "The database must set the progress updated_at timestamp.");

  // Log in a second time to obtain a separate Auth session, as on another device.
  const secondLogin = await request("bioscope-learner-login", {
    code: learnerCode,
    pin
  });
  assert.equal(secondLogin.response.status, 200,
    "The same learner could not establish a second independent session.");
  const secondAccessToken = String(secondLogin.payload?.access_token || "").trim();
  const secondRefreshToken = String(secondLogin.payload?.refresh_token || "").trim();
  assert.ok(secondAccessToken && secondRefreshToken,
    "The second login did not return a usable session.");
  assert.notEqual(secondAccessToken, accessToken,
    "Two independent device logins must receive distinct access tokens.");

  const secondUserResponse = await fetch(projectUrl + "/auth/v1/user", {
    headers: {
      apikey: publishableKey,
      authorization: "Bearer " + secondAccessToken,
      accept: "application/json"
    },
    signal: AbortSignal.timeout(20000)
  });
  const secondUser = await secondUserResponse.json().catch(() => null);
  assert.equal(secondUserResponse.status, 200,
    "Supabase Auth did not validate the second device's session.");
  assert.equal(secondUser?.id, user.id,
    "Both device sessions must belong to the same learner profile.");

  // Device two must read device one's data, then update the same question row.
  const fromSecondDevice = await learnerProgress(user.id, questionId, secondAccessToken);
  assert.equal(fromSecondDevice.length, 1,
    "Device two must read the progress written by device one.");
  assert.equal(fromSecondDevice[0].answer?.response, "saved-from-device-one",
    "Device two must see the latest saved answer from device one.");

  const secondWrite = await writeLearnerProgress(
    user.id, questionId, "saved-from-device-two", secondAccessToken
  );
  assert.ok(secondWrite.response.ok,
    "Device two could not update the existing progress row: HTTP " + secondWrite.response.status);
  assert.equal(secondWrite.payload?.length, 1,
    "Device two must receive the updated progress row.");
  assert.equal(secondWrite.payload[0].answer?.response, "saved-from-device-two",
    "Device two's updated answer must be stored.");

  // Device one must read the newer answer written through device two's session.
  const fromFirstDeviceAfterUpdate = await learnerProgress(user.id, questionId, accessToken);
  assert.equal(fromFirstDeviceAfterUpdate.length, 1,
    "Device one must still see exactly one progress row.");
  assert.equal(fromFirstDeviceAfterUpdate[0].answer?.response, "saved-from-device-two",
    "Device one must see the update made by device two.");
  assert.equal(fromFirstDeviceAfterUpdate[0].self_score, 90,
    "The self score must synchronize between the independent sessions.");
  assert.equal(fromFirstDeviceAfterUpdate[0].answer_model_revealed, true,
    "The answer-model-revealed state must synchronize between the independent sessions.");

  const deletion = await request(
    "bioscope-delete-learner-account", {}, secondAccessToken
  );
  assert.equal(deletion.response.status, 200,
    "Temporary learner deletion failed with HTTP " + deletion.response.status);
  assert.equal(deletion.payload?.deleted, true,
    "The deletion function did not confirm successful removal.");
  accountDeleted = true;

  const loginAfterDeletion = await request("bioscope-learner-login", {
    code: learnerCode,
    pin
  });
  assert.equal(loginAfterDeletion.response.status, 401,
    "A deleted learner account must no longer be able to log in.");

  process.stdout.write(
    "Hosted learner lifecycle passed: temporary account created, session authenticated, " +
    "two independent Auth sessions and two real Chromium browser contexts synchronized hosted progress, " +
    "account deleted, and subsequent login rejected. " +
    "No learner credentials were logged.\n"
  );
} catch (error) {
  primaryError = error;
} finally {
  try {
    await cleanup();
  } catch (cleanupError) {
    primaryError = primaryError
      ? new Error(String(primaryError.message || primaryError) + "\n" + cleanupError.message)
      : cleanupError;
  }
}

if (primaryError) throw primaryError;
