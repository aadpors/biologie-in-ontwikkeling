import assert from "node:assert/strict";
import fs from "node:fs";
import { randomInt } from "node:crypto";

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

  const deletion = await request(
    "bioscope-delete-learner-account", {}, accessToken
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
    "account deleted, and subsequent login rejected. No learner credentials were logged.\n"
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
