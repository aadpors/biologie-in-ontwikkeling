import assert from "node:assert/strict";
import { randomUUID } from "node:crypto";

const apiUrl = process.env.API_URL;
const anonKey = process.env.ANON_KEY;
const serviceRoleKey = process.env.SERVICE_ROLE_KEY;

for (const [name, value] of Object.entries({ API_URL: apiUrl, ANON_KEY: anonKey, SERVICE_ROLE_KEY: serviceRoleKey })) {
  assert.ok(value, `Missing local Supabase environment variable: ${name}`);
}

async function api(path, { method = "GET", key = anonKey, token = key, body, prefer } = {}) {
  const headers = {
    apikey: key,
    Authorization: `Bearer ${token}`,
    Accept: "application/json"
  };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (prefer) headers.Prefer = prefer;
  const response = await fetch(new URL(path, apiUrl), {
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

const createdIds = [];
async function createLearner(role = null) {
  const id = randomUUID();
  const email = `learner-${id}@example.invalid`;
  const password = "49381726";
  const app_metadata = { bioscope_account_type: "learner" };
  if (role) app_metadata.role = role;
  const created = checkOk(await api("/auth/v1/admin/users", {
    method: "POST",
    key: serviceRoleKey,
    token: serviceRoleKey,
    body: { email, password, email_confirm: true, app_metadata }
  }), `Create local ${role || "learner"} user`);
  const user = created.user || created;
  assert.ok(user.id, "Auth admin API must return the new user ID");
  createdIds.push(user.id);
  checkOk(await api("/rest/v1/bioscope_learner_profiles", {
    method: "POST",
    key: serviceRoleKey,
    token: serviceRoleKey,
    body: { user_id: user.id },
    prefer: "return=minimal"
  }), "Provision learner profile");
  const session = checkOk(await api("/auth/v1/token?grant_type=password", {
    method: "POST",
    body: { email, password }
  }), "Password sign-in");
  assert.equal(session.user.id, user.id, "Password sign-in must return the provisioned user");
  return { id: user.id, accessToken: session.access_token, email, password };
}

async function signInAgain(email, password) {
  const session = checkOk(await api("/auth/v1/token?grant_type=password", {
    method: "POST",
    body: { email, password }
  }), "Sign in the same learner from an independent device session");
  assert.ok(session.user?.id, "A second Auth session must identify the same learner");
  return { id: session.user.id, accessToken: session.access_token };
}


async function progressRows(userId, accessToken) {
  const query = new URLSearchParams({
    select: "user_id,question_id,answer,self_score,answer_model_revealed,updated_at",
    user_id: `eq.${userId}`
  });
  return checkOk(await api(`/rest/v1/bioscope_learner_progress?${query}`, { token: accessToken }), "Read learner progress");
}

async function upsertProgress(userId, accessToken, questionId, answer) {
  const query = new URLSearchParams({ on_conflict: "user_id,question_id", select: "*" });
  return api(`/rest/v1/bioscope_learner_progress?${query}`, {
    method: "POST",
    token: accessToken,
    body: [{
      user_id: userId,
      question_id: questionId,
      answer,
      self_score: 80,
      answer_model_revealed: false
    }],
    prefer: "resolution=merge-duplicates,return=representation"
  });
}

async function assertDenied(result, label) {
  assert.ok(!result.response.ok, `${label}: expected the database to deny this operation, got HTTP ${result.response.status}`);
}

try {
  const learnerA = await createLearner();
  const learnerB = await createLearner();
  const questionId = "local-e2e-question";

  const ownProfile = checkOk(await api("/rest/v1/bioscope_learner_profiles?select=user_id", {
    token: learnerA.accessToken
  }), "Read own learner profile");
  assert.deepEqual(ownProfile, [{ user_id: learnerA.id }], "A learner must be able to read exactly their own profile");

  await assertDenied(await api("/rest/v1/bioscope_learner_profiles", {
    method: "POST",
    token: learnerA.accessToken,
    body: { user_id: learnerA.id }
  }), "Client-side learner profile creation");

  const otherProfile = checkOk(await api("/rest/v1/bioscope_learner_profiles?select=user_id", {
    token: learnerB.accessToken
  }), "Read second learner profile");
  assert.deepEqual(otherProfile, [{ user_id: learnerB.id }], "A second learner must see only their own profile");

  const ownWrite = checkOk(await upsertProgress(learnerA.id, learnerA.accessToken, questionId, { response: "answer-a" }), "Write own progress");
  assert.equal(ownWrite.length, 1, "The learner must be able to save one own progress record");
  assert.equal(ownWrite[0].answer.response, "answer-a");
  assert.ok(ownWrite[0].updated_at, "The database trigger must set updated_at");

  const ownRows = await progressRows(learnerA.id, learnerA.accessToken);
  assert.equal(ownRows.length, 1);
  assert.equal(ownRows[0].answer.response, "answer-a");

  // Two independent Auth sessions for one profile represent two different devices.
  const learnerASecondDevice = await signInAgain(learnerA.email, learnerA.password);
  assert.equal(learnerASecondDevice.id, learnerA.id, "The second device session must authenticate as the same learner");
  assert.notEqual(learnerASecondDevice.accessToken, learnerA.accessToken, "The two independent device sessions must use distinct access tokens");

  const secondDeviceRows = await progressRows(learnerA.id, learnerASecondDevice.accessToken);
  assert.equal(secondDeviceRows.length, 1, "A second device session must read the same cloud progress");
  assert.equal(secondDeviceRows[0].answer.response, "answer-a", "A second device must see the first device's saved answer");

  const secondDeviceWrite = checkOk(await upsertProgress(
    learnerA.id,
    learnerASecondDevice.accessToken,
    questionId,
    { response: "answer-from-second-device" }
  ), "Update shared learner progress from a second device session");
  assert.equal(secondDeviceWrite[0].answer.response, "answer-from-second-device");

  const firstDeviceAfterUpdate = await progressRows(learnerA.id, learnerA.accessToken);
  assert.equal(firstDeviceAfterUpdate.length, 1);
  assert.equal(firstDeviceAfterUpdate[0].answer.response, "answer-from-second-device",
    "The first device session must immediately read the answer saved by the second device");


  // AI used before the first score excludes that question from the independent index.
  const aiQuestionId = "havo-2026-t1-q01";
  await assertDenied(await api("/rest/v1/rpc/record_bioscope_ai_assistance", {
    method: "POST",
    token: learnerA.accessToken,
    body: { p_user_id: learnerA.id, p_question_id: aiQuestionId }
  }), "A learner must not be able to forge an AI-assistance marker directly");

  const aiMarkerBefore = checkOk(await api("/rest/v1/rpc/record_bioscope_ai_assistance", {
    method: "POST",
    key: serviceRoleKey,
    token: serviceRoleKey,
    body: { p_user_id: learnerA.id, p_question_id: aiQuestionId }
  }), "Trusted backend records successful AI help before the first scored attempt");
  assert.equal(aiMarkerBefore, true, "AI help before a first score must be marked as assisted");
  checkOk(await api("/rest/v1/bioscope_learner_first_attempts", {
    method: "POST",
    token: learnerA.accessToken,
    body: { user_id: learnerA.id, question_id: aiQuestionId, earned_points: 2, max_points: 3, attempted_at: new Date().toISOString() },
    prefer: "return=representation"
  }), "Save the first scored attempt after AI help");
  const assistedAttempts = checkOk(await api("/rest/v1/bioscope_learner_first_attempts?select=question_id,independent&user_id=eq." + learnerA.id, {
    token: learnerA.accessToken
  }), "Read AI-assisted first attempt");
  assert.deepEqual(assistedAttempts, [{ question_id: aiQuestionId, independent: false }]);
  const assistedStats = checkOk(await api("/rest/v1/rpc/get_bioscope_learner_stats", {
    method: "POST",
    token: learnerA.accessToken,
    body: {}
  }), "Read index after AI-assisted first attempt");
  assert.equal(assistedStats[0].independent_questions, 0);
  assert.equal(assistedStats[0].assisted_questions, 1);
  assert.equal(Number(assistedStats[0].earned_points), 0);
  assert.equal(Number(assistedStats[0].possible_points), 0,
    "AI-assisted questions must not affect either side of the independent points ratio");

  // If the first attempt was stored first, later AI use cannot reclassify it.
  const independentQuestionId = "havo-2026-t1-q02";
  checkOk(await api("/rest/v1/bioscope_learner_first_attempts", {
    method: "POST",
    token: learnerB.accessToken,
    body: { user_id: learnerB.id, question_id: independentQuestionId, earned_points: 1, max_points: 2, attempted_at: new Date().toISOString() },
    prefer: "return=representation"
  }), "Save an independent first scored attempt before AI help");
  const aiMarkerAfter = checkOk(await api("/rest/v1/rpc/record_bioscope_ai_assistance", {
    method: "POST",
    key: serviceRoleKey,
    token: serviceRoleKey,
    body: { p_user_id: learnerB.id, p_question_id: independentQuestionId }
  }), "Trusted backend records AI help after a first scored attempt");
  assert.equal(aiMarkerAfter, false, "Later AI help must not alter an already stored first attempt");
  const independentAttempts = checkOk(await api("/rest/v1/bioscope_learner_first_attempts?select=question_id,independent&user_id=eq." + learnerB.id, {
    token: learnerB.accessToken
  }), "Read the independently scored first attempt");
  assert.deepEqual(independentAttempts, [{ question_id: independentQuestionId, independent: true }]);

  const otherRows = await progressRows(learnerB.id, learnerB.accessToken);
  assert.deepEqual(otherRows, [], "A learner must not read another learner's progress");

  const crossUserRows = checkOk(await api(`/rest/v1/bioscope_learner_progress?select=user_id,question_id&user_id=eq.${learnerA.id}`, {
    token: learnerB.accessToken
  }), "Attempt cross-user progress read");
  assert.deepEqual(crossUserRows, [], "A learner querying another user's exact ID must still receive no progress rows");

  await assertDenied(await upsertProgress(learnerB.id, learnerA.accessToken, "cross-user-write", { response: "should-not-write" }),
    "Cross-user progress insert");

  const updateQuery = new URLSearchParams({ user_id: `eq.${learnerA.id}`, question_id: `eq.${questionId}` });
  await assertDenied(await api(`/rest/v1/bioscope_learner_progress?${updateQuery}`, {
    method: "PATCH",
    token: learnerA.accessToken,
    body: { user_id: learnerB.id }
  }), "Changing ownership of an existing progress record");

  const anonymousRead = await api("/rest/v1/bioscope_learner_profiles?select=user_id", {
    key: anonKey,
    token: anonKey
  });
  await assertDenied(anonymousRead, "Unauthenticated public access to learner profiles");

  await assertDenied(await api("/rest/v1/rpc/consume_bioscope_learner_signup_slot", {
    method: "POST",
    body: { p_ip_hash: "c".repeat(64) }
  }), "Public access to service-role-only signup rate-limit RPC");

  await assertDenied(await api("/rest/v1/rpc/consume_bioscope_learner_login_slot", {
    method: "POST",
    body: { p_login_hash: "d".repeat(64) }
  }), "Public access to service-role-only learner login rate-limit RPC");
  await assertDenied(await api("/rest/v1/rpc/clear_bioscope_learner_login_slots", {
    method: "POST",
    body: { p_login_hash: "d".repeat(64) }
  }), "Public access to service-role-only learner login reset RPC");

  const anonymousSessionResult = await api("/auth/v1/signup", {
    method: "POST",
    body: { data: {} }
  });
  const anonymousSession = checkOk(anonymousSessionResult, "Create anonymous Auth session");
  assert.equal(anonymousSession.user?.is_anonymous, true, "Anonymous Auth sign-in must set is_anonymous=true");
  createdIds.push(anonymousSession.user.id);
  checkOk(await api("/rest/v1/bioscope_learner_profiles", {
    method: "POST",
    key: serviceRoleKey,
    token: serviceRoleKey,
    body: { user_id: anonymousSession.user.id },
    prefer: "return=minimal"
  }), "Create local fixture profile for anonymous Auth user");
  const anonymousProfile = checkOk(await api("/rest/v1/bioscope_learner_profiles?select=user_id", {
    token: anonymousSession.access_token
  }), "Anonymous Auth profile read");
  assert.deepEqual(anonymousProfile, [], "Anonymous Auth sessions must not read learner profiles even if a profile row exists");
  await assertDenied(await upsertProgress(anonymousSession.user.id, anonymousSession.access_token,
    "anonymous-auth-write", { response: "must be denied" }), "Anonymous Auth progress write");

  for (const role of ["teacher", "admin"]) {
    const privilegedRoleUser = await createLearner(role);
    const profileRows = checkOk(await api("/rest/v1/bioscope_learner_profiles?select=user_id", {
      token: privilegedRoleUser.accessToken
    }), `${role} profile read`);
    assert.deepEqual(profileRows, [], `${role} app_metadata role must not gain learner-profile access`);
    const deniedProgress = await upsertProgress(privilegedRoleUser.id, privilegedRoleUser.accessToken,
      `privileged-${role}`, { response: "should-not-write" });
    await assertDenied(deniedProgress, `${role} progress write`);
  }

  const tooLarge = await upsertProgress(learnerA.id, learnerA.accessToken, "oversized-answer",
    { response: "x".repeat(17000) });
  await assertDenied(tooLarge, "Answer payload above the 16 KiB database limit");

  const invalidScoreQuery = new URLSearchParams({ on_conflict: "user_id,question_id" });
  await assertDenied(await api(`/rest/v1/bioscope_learner_progress?${invalidScoreQuery}`, {
    method: "POST",
    token: learnerA.accessToken,
    body: [{
      user_id: learnerA.id,
      question_id: "invalid-score",
      answer: {},
      self_score: 101,
      answer_model_revealed: false
    }],
    prefer: "resolution=merge-duplicates,return=representation"
  }), "Self-score outside 0-100");

  const rateLimitHash = "a".repeat(64);
  for (let attempt = 1; attempt <= 100; attempt++) {
    const slot = checkOk(await api("/rest/v1/rpc/consume_bioscope_learner_signup_slot", {
      method: "POST",
      key: serviceRoleKey,
      token: serviceRoleKey,
      body: { p_ip_hash: rateLimitHash }
    }), `Consume signup rate-limit slot ${attempt}`);
    assert.equal(slot, true, `Signup slot ${attempt} should be available`);
  }
  const exhaustedSlot = checkOk(await api("/rest/v1/rpc/consume_bioscope_learner_signup_slot", {
    method: "POST",
    key: serviceRoleKey,
    token: serviceRoleKey,
    body: { p_ip_hash: rateLimitHash }
  }), "Check exhausted signup rate-limit bucket");
  assert.equal(exhaustedSlot, false, "The 101st signup slot for one IP hash must be rejected");

  const independentSlot = checkOk(await api("/rest/v1/rpc/consume_bioscope_learner_signup_slot", {
    method: "POST",
    key: serviceRoleKey,
    token: serviceRoleKey,
    body: { p_ip_hash: "b".repeat(64) }
  }), "Check independent signup rate-limit bucket");
  assert.equal(independentSlot, true, "A different IP hash must have an independent signup bucket");

  for (const userId of createdIds) {
    checkOk(await api(`/auth/v1/admin/users/${userId}`, {
      method: "DELETE",
      key: serviceRoleKey,
      token: serviceRoleKey
    }), "Delete local test user");
  }
  createdIds.length = 0;

  const cascadedProfiles = checkOk(await api("/rest/v1/bioscope_learner_profiles?select=user_id", {
    key: serviceRoleKey,
    token: serviceRoleKey
  }), "Read profiles after cleanup");
  assert.deepEqual(cascadedProfiles, [], "Deleting Auth users must cascade-delete all learner profile rows");

  const cascadedProgress = checkOk(await api("/rest/v1/bioscope_learner_progress?select=user_id,question_id", {
    key: serviceRoleKey,
    token: serviceRoleKey
  }), "Read progress after Auth cleanup");
  assert.deepEqual(cascadedProgress, [], "Deleting Auth users must cascade-delete all learner progress rows");

  console.log("Local Supabase E2E: Auth, two-session progress sync, learner isolation, RLS ownership, role exclusions, data constraints, signup rate limit and cascades passed.");
} finally {
  for (const userId of createdIds) {
    await api(`/auth/v1/admin/users/${userId}`, {
      method: "DELETE",
      key: serviceRoleKey,
      token: serviceRoleKey
    }).catch(() => {});
  }
}
