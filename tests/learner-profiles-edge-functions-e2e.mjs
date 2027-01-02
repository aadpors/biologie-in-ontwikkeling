import assert from "node:assert/strict";
import { randomUUID } from "node:crypto";

const apiUrl = process.env.API_URL;
const anonKey = process.env.ANON_KEY;
const publishableKey = process.env.PUBLISHABLE_KEY || anonKey;
const serviceRoleKey = process.env.SERVICE_ROLE_KEY;
for (const [name, value] of Object.entries({
  API_URL: apiUrl,
  ANON_KEY: anonKey,
  PUBLISHABLE_KEY: publishableKey,
  SERVICE_ROLE_KEY: serviceRoleKey
})) {
  assert.ok(value, `Missing local Supabase environment variable: ${name}`);
}
assert.ok(publishableKey.startsWith("sb_publishable_") || publishableKey === anonKey,
  "Local learner Edge Function tests must use the publishable key when the CLI provides it");

const origin = "http://localhost:3000";
const functionUrl = name => new URL(`/functions/v1/${name}`, apiUrl);
const authUrl = path => new URL(path, apiUrl);

async function callFunction(name, { method = "POST", body, originHeader = origin, accessToken, includeContentType = true, extraHeaders = {} } = {}) {
  const headers = { apikey: publishableKey, Origin: originHeader, ...extraHeaders };
  if (accessToken) headers.Authorization = `Bearer ${accessToken}`;
  if (includeContentType) headers["Content-Type"] = "application/json";
  const response = await fetch(functionUrl(name), {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body)
  });
  const raw = await response.text();
  let data = null;
  try { data = raw ? JSON.parse(raw) : null; } catch { data = raw; }
  return { response, data };
}

async function auth(path, { method = "GET", key = publishableKey, token = key, body } = {}) {
  const headers = { apikey: key, Authorization: `Bearer ${token}` };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const response = await fetch(authUrl(path), {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body)
  });
  const raw = await response.text();
  let data = null;
  try { data = raw ? JSON.parse(raw) : null; } catch { data = raw; }
  return { response, data };
}

function checkOk(result, message) {
  assert.ok(result.response.ok, `${message}: HTTP ${result.response.status} ${JSON.stringify(result.data)}`);
  return result.data;
}

let learnerId = null;
const privilegedIds = [];
try {
  const preflight = await callFunction("bioscope-learner-accounts", {
    method: "OPTIONS",
    body: undefined,
    includeContentType: false,
    extraHeaders: {
      "Access-Control-Request-Method": "POST",
      "Access-Control-Request-Headers": "apikey,content-type"
    }
  });
  assert.equal(preflight.response.status, 200, "Unauthenticated browser preflight must reach the function");

  const blockedOrigin = await callFunction("bioscope-learner-accounts", {
    body: { pin: "49381726" },
    originHeader: "https://not-allowed.example",
    extraHeaders: { "cf-connecting-ip": "203.0.113.10" }
  });
  assert.equal(blockedOrigin.response.status, 403, "Signup must reject an unapproved website origin");

  const weakPin = await callFunction("bioscope-learner-accounts", {
    body: { pin: "12345678" },
    extraHeaders: { "cf-connecting-ip": "203.0.113.10" }
  });
  assert.equal(weakPin.response.status, 400, "Signup must reject a predictable PIN");

  const wrongContentType = await callFunction("bioscope-learner-accounts", {
    body: undefined,
    includeContentType: false,
    extraHeaders: { "cf-connecting-ip": "203.0.113.10" }
  });
  assert.equal(wrongContentType.response.status, 415, "Signup must reject non-JSON requests");

  const oversizedSignup = await callFunction("bioscope-learner-accounts", {
    body: { pin: "1".repeat(9000) },
    extraHeaders: { "cf-connecting-ip": "203.0.113.10" }
  });
  assert.equal(oversizedSignup.response.status, 413, "Signup must reject request bodies above 8 KiB");

  // No Authorization header is sent here: verify_jwt=false must let first-time
  // account creation reach the function before a learner JWT exists.
  const created = checkOk(await callFunction("bioscope-learner-accounts", {
    body: { pin: "49381726" },
    extraHeaders: { "cf-connecting-ip": "203.0.113.11" }
  }), "Create learner through the real local Edge Function");
  assert.equal(created.learner_code.length, 10, "The provisioning function must return a ten-character learner code");
  assert.match(created.learner_code, /^[23456789ABCDEFGHJKLMNPQRSTUVWXYZ]{10}$/);

  const blockedLoginOrigin = await callFunction("bioscope-learner-login", {
    body: { code: created.learner_code, pin: "49381726" },
    originHeader: "https://not-allowed.example",
    extraHeaders: { "cf-connecting-ip": "203.0.113.19" }
  });
  assert.equal(blockedLoginOrigin.response.status, 403, "Login must reject an unapproved website origin");

  const oversizedLogin = await callFunction("bioscope-learner-login", {
    body: { code: created.learner_code, pin: "1".repeat(9000) },
    extraHeaders: { "cf-connecting-ip": "203.0.113.19" }
  });
  assert.equal(oversizedLogin.response.status, 413, "Login must reject request bodies above 8 KiB");

  for (let attempt = 1; attempt <= 5; attempt++) {
    const wrongPin = await callFunction("bioscope-learner-login", {
      body: { code: created.learner_code, pin: "11111111" },
      extraHeaders: { "cf-connecting-ip": "203.0.113.20" }
    });
    assert.equal(wrongPin.response.status, 401, `Incorrect learner PIN attempt ${attempt} must fail generically`);
  }

  const session = checkOk(await callFunction("bioscope-learner-login", {
    body: { code: created.learner_code, pin: "49381726" },
    extraHeaders: { "cf-connecting-ip": "203.0.113.20" }
  }), "Sign in through the throttled learner login Edge Function");
  assert.ok(session.access_token && session.refresh_token, "Login function must return only the session tokens needed by the browser");
  const learnerUser = checkOk(await auth("/auth/v1/user", { token: session.access_token }), "Resolve learner identity from returned access token");
  learnerId = learnerUser.id;

  for (let attempt = 1; attempt <= 10; attempt++) {
    const wrongPin = await callFunction("bioscope-learner-login", {
      body: { code: created.learner_code, pin: "11111111" },
      extraHeaders: { "cf-connecting-ip": "203.0.113.20" }
    });
    assert.equal(wrongPin.response.status, 401, `Incorrect learner PIN attempt after successful login ${attempt} must still be checked`);
  }
  const throttledLogin = await callFunction("bioscope-learner-login", {
    body: { code: created.learner_code, pin: "49381726" },
    extraHeaders: { "cf-connecting-ip": "203.0.113.20" }
  });
  assert.equal(throttledLogin.response.status, 429, "The 11th attempt for the same IP and learner code inside 15 minutes must be rate-limited");

  const independentIpLogin = checkOk(await callFunction("bioscope-learner-login", {
    body: { code: created.learner_code, pin: "49381726" },
    extraHeaders: { "cf-connecting-ip": "203.0.113.21" }
  }), "A learner must still be able to sign in from a different IP after another IP is throttled");
  assert.ok(independentIpLogin.access_token && independentIpLogin.refresh_token);
  const deleteSession = independentIpLogin;

  const noTokenDelete = await callFunction("bioscope-delete-learner-account", {
    body: {},
    includeContentType: false
  });
  assert.equal(noTokenDelete.response.status, 401, "The delete handler must reject missing bearer tokens");

  const invalidTokenDelete = await callFunction("bioscope-delete-learner-account", {
    body: {},
    accessToken: "not-a-valid-jwt"
  });
  assert.equal(invalidTokenDelete.response.status, 401, "The delete handler must verify the bearer token with Supabase Auth");

  const deletePreflight = await callFunction("bioscope-delete-learner-account", {
    method: "OPTIONS",
    body: undefined,
    includeContentType: false,
    extraHeaders: {
      "Access-Control-Request-Method": "POST",
      "Access-Control-Request-Headers": "apikey,authorization,content-type"
    }
  });
  assert.equal(deletePreflight.response.status, 200, "Delete preflight must reach the handler without requiring a user JWT");

  const deleted = checkOk(await callFunction("bioscope-delete-learner-account", {
    body: {},
    accessToken: deleteSession.access_token
  }), "Delete learner through the real local Edge Function");
  assert.deepEqual(deleted, { deleted: true });
  learnerId = null;

  const profileAfterDelete = checkOk(await auth(`/rest/v1/bioscope_learner_profiles?select=user_id&user_id=eq.${learnerUser.id}`, {
    key: serviceRoleKey,
    token: serviceRoleKey
  }), "Verify cascade after Edge Function deletion");
  assert.deepEqual(profileAfterDelete, [], "Edge Function account deletion must cascade-delete the learner profile");

  const staleProfileRead = await auth(`/rest/v1/bioscope_learner_profiles?select=user_id&user_id=eq.${learnerUser.id}`, {
    token: deleteSession.access_token
  });
  assert.ok(!staleProfileRead.response.ok || staleProfileRead.data.length === 0,
    "A token issued before account deletion must not read the deleted learner profile");
  const staleProgressRead = await auth(`/rest/v1/bioscope_learner_progress?select=question_id&user_id=eq.${learnerUser.id}`, {
    token: deleteSession.access_token
  });
  assert.ok(!staleProgressRead.response.ok || staleProgressRead.data.length === 0,
    "A token issued before account deletion must not read deleted learner progress");

  const staleProgressWrite = await auth("/rest/v1/bioscope_learner_progress", {
    method: "POST",
    token: deleteSession.access_token,
    body: {
      user_id: learnerUser.id,
      question_id: "stale-token-write",
      answer: { response: "must be denied" },
      self_score: 50,
      answer_model_revealed: false
    }
  });
  assert.ok(!staleProgressWrite.response.ok, "A token issued before account deletion must not write learner progress");

  const blockedDeleteOrigin = await callFunction("bioscope-delete-learner-account", {
    body: {},
    accessToken: deleteSession.access_token,
    originHeader: "https://not-allowed.example"
  });
  assert.equal(blockedDeleteOrigin.response.status, 403, "Delete must reject an unapproved website origin");

  for (const role of ["teacher", "admin"]) {
    const code = role === "teacher" ? "BCDFGHJKL2" : "MNPQRSTVW3";
    const email = code.toLowerCase() + "@learners.bioscope.invalid";
    const password = "49381726";
    const createdRoleUser = checkOk(await auth("/auth/v1/admin/users", {
      method: "POST",
      key: serviceRoleKey,
      token: serviceRoleKey,
      body: {
        email,
        password,
        email_confirm: true,
        app_metadata: { bioscope_account_type: "learner", role }
      }
    }), `Create ${role} account fixture`);
    const roleUser = createdRoleUser.user || createdRoleUser;
    privilegedIds.push(roleUser.id);
    checkOk(await auth("/rest/v1/bioscope_learner_profiles", {
      method: "POST",
      key: serviceRoleKey,
      token: serviceRoleKey,
      body: { user_id: roleUser.id }
    }), `Create ${role} profile fixture`);
    const roleSession = checkOk(await auth("/auth/v1/token?grant_type=password", {
      method: "POST",
      body: { email, password }
    }), `Sign in ${role} fixture`);
    const deniedRoleLogin = await callFunction("bioscope-learner-login", {
      body: { code, pin: password },
      extraHeaders: { "cf-connecting-ip": role === "teacher" ? "203.0.113.31" : "203.0.113.32" }
    });
    assert.equal(deniedRoleLogin.response.status, 401, `Login endpoint must not issue learner sessions to ${role} accounts`);
    assert.equal(deniedRoleLogin.data?.access_token, undefined, `Login endpoint must not expose a session token to ${role} accounts`);

    const deniedRoleDelete = await callFunction("bioscope-delete-learner-account", {
      body: {},
      accessToken: roleSession.access_token
    });
    assert.equal(deniedRoleDelete.response.status, 403, `Delete endpoint must reject ${role} accounts`);
  }

  const unprovisionedCode = "Y23456789A";
  const unprovisionedEmail = unprovisionedCode.toLowerCase() + "@learners.bioscope.invalid";
  const unprovisioned = checkOk(await auth("/auth/v1/admin/users", {
    method: "POST",
    key: serviceRoleKey,
    token: serviceRoleKey,
    body: {
      email: unprovisionedEmail,
      password: "49381726",
      email_confirm: true,
      app_metadata: { bioscope_account_type: "learner" }
    }
  }), "Create learner-marked Auth account without a profile");
  const unprovisionedUser = unprovisioned.user || unprovisioned;
  privilegedIds.push(unprovisionedUser.id);
  const deniedUnprovisionedLogin = await callFunction("bioscope-learner-login", {
    body: { code: unprovisionedCode, pin: "49381726" },
    extraHeaders: { "cf-connecting-ip": "203.0.113.33" }
  });
  assert.equal(deniedUnprovisionedLogin.response.status, 401, "Login must reject Auth accounts without a provisioned learner profile");
  assert.equal(deniedUnprovisionedLogin.data?.access_token, undefined, "Login must not expose a token for an unprovisioned account");

  console.log("Local Edge Function E2E: learner-only session issuance, per-IP/code login throttling, provisioning, deletion and cascade cleanup passed.");
} finally {
  if (learnerId) {
    await auth(`/auth/v1/admin/users/${learnerId}`, {
      method: "DELETE",
      key: serviceRoleKey,
      token: serviceRoleKey
    }).catch(() => {});
  }
  for (const userId of privilegedIds) {
    await auth(`/auth/v1/admin/users/${userId}`, {
      method: "DELETE",
      key: serviceRoleKey,
      token: serviceRoleKey
    }).catch(() => {});
  }
}
