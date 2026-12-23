import assert from "node:assert/strict";
import { randomUUID } from "node:crypto";

const apiUrl = process.env.API_URL;
const anonKey = process.env.ANON_KEY;
const serviceRoleKey = process.env.SERVICE_ROLE_KEY;
for (const [name, value] of Object.entries({ API_URL: apiUrl, ANON_KEY: anonKey, SERVICE_ROLE_KEY: serviceRoleKey })) {
  assert.ok(value, `Missing local Supabase environment variable: ${name}`);
}

async function api(path, { method = "GET", key = anonKey, token = key, body, prefer } = {}) {
  const headers = { apikey: key, Authorization: `Bearer ${token}`, Accept: "application/json" };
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

async function createPermanentAccount(app_metadata = {}) {
  const suffix = randomUUID();
  const email = `publication-feedback-${suffix}@example.invalid`;
  const password = `BioScope-${suffix}-Aa1!`;
  const created = checkOk(await api("/auth/v1/admin/users", {
    method: "POST",
    key: serviceRoleKey,
    token: serviceRoleKey,
    body: { email, password, email_confirm: true, app_metadata }
  }), "Create local publication-feedback account");
  const user = created.user || created;
  assert.ok(user.id, "Auth Admin API must return the new user ID");
  const session = checkOk(await api("/auth/v1/token?grant_type=password", {
    method: "POST",
    body: { email, password }
  }), "Sign in publication-feedback test account");
  assert.equal(session.user?.id, user.id, "The sign-in response must identify the created account");
  return { id: user.id, email, password, accessToken: session.access_token, user: session.user };
}

const createdIds = [];
const publicationId = `__publication-feedback-e2e-${randomUUID()}__`;

try {
  // A new permanent email account is given the teacher role by the production signup trigger.
  const teacher = await createPermanentAccount();
  createdIds.push(teacher.id);
  assert.equal(teacher.user.app_metadata?.role, "teacher",
    "A permanent email account must receive the server-managed teacher role");

  // The learner marker must exclude a learner account from the teacher role.
  const learner = await createPermanentAccount({ bioscope_account_type: "learner" });
  createdIds.push(learner.id);
  assert.notEqual(learner.user.app_metadata?.role, "teacher",
    "A provisioned learner account must not receive the teacher role");

  const ownVotes = [
    { user_id: teacher.id, publication_id: publicationId, audience: "Havo", rating: "interesting" },
    { user_id: teacher.id, publication_id: publicationId, audience: "Vwo", rating: "not" }
  ];
  const saved = checkOk(await api(
    "/rest/v1/publication_feedback?on_conflict=user_id,publication_id,audience&select=user_id,publication_id,audience,rating",
    {
      method: "POST",
      token: teacher.accessToken,
      body: ownVotes,
      prefer: "resolution=merge-duplicates,return=representation"
    }
  ), "A teacher must save one vote per publication and audience");
  assert.equal(saved.length, 2, "The same teacher must be able to vote separately for Havo and Vwo");
  assert.deepEqual(saved.map(row => row.audience).sort(), ["Havo", "Vwo"]);

  const ownRows = checkOk(await api(
    `/rest/v1/publication_feedback?select=publication_id,audience,rating&user_id=eq.${teacher.id}&publication_id=eq.${encodeURIComponent(publicationId)}`,
    { token: teacher.accessToken }
  ), "A teacher must be able to read their own votes");
  assert.equal(ownRows.length, 2);

  const learnerRows = checkOk(await api(
    `/rest/v1/publication_feedback?select=publication_id,audience,rating&user_id=eq.${teacher.id}&publication_id=eq.${encodeURIComponent(publicationId)}`,
    { token: learner.accessToken }
  ), "A learner's row-level read must return no teacher votes");
  assert.deepEqual(learnerRows, [], "Learner accounts must not read teacher votes");

  const deniedInsert = await api("/rest/v1/publication_feedback", {
    method: "POST",
    token: learner.accessToken,
    body: { user_id: learner.id, publication_id: publicationId, audience: "Beide", rating: "interesting" },
    prefer: "return=representation"
  });
  assert.ok(!deniedInsert.response.ok,
    `A learner must not be able to create a publication vote (HTTP ${deniedInsert.response.status})`);

  const forgedOwner = await api("/rest/v1/publication_feedback", {
    method: "POST",
    token: teacher.accessToken,
    body: { user_id: learner.id, publication_id: publicationId, audience: "Beide", rating: "interesting" },
    prefer: "return=representation"
  });
  assert.ok(!forgedOwner.response.ok,
    `A teacher must not be able to write a vote for another account (HTTP ${forgedOwner.response.status})`);

  const totals = checkOk(await api("/rest/v1/rpc/publication_feedback_totals", {
    method: "POST",
    key: anonKey,
    token: anonKey,
    body: {}
  }), "The public library must be able to read aggregate counts without creating an anonymous Auth account");
  const havoTotal = totals.find(row => row.publication_id === publicationId && row.audience === "Havo");
  const vwoTotal = totals.find(row => row.publication_id === publicationId && row.audience === "Vwo");
  assert.equal(Number(havoTotal?.interesting_count || 0), 1);
  assert.equal(Number(vwoTotal?.not_interesting_count || 0), 1);
  assert.ok(!("user_id" in (havoTotal || {})), "Aggregate totals must not expose account identifiers");

  const publicRawRows = await api("/rest/v1/publication_feedback?select=user_id&limit=1", {
    key: anonKey,
    token: anonKey
  });
  assert.ok(!publicRawRows.response.ok,
    "The public anon role must not be able to read individual publication votes");

  const updated = checkOk(await api(
    `/rest/v1/publication_feedback?user_id=eq.${teacher.id}&publication_id=eq.${encodeURIComponent(publicationId)}&audience=eq.Havo`,
    {
      method: "PATCH",
      token: teacher.accessToken,
      body: { rating: "not" },
      prefer: "return=representation"
    }
  ), "A teacher must be able to change their own vote");
  assert.equal(updated.length, 1);
  assert.equal(updated[0].rating, "not");

  checkOk(await api(
    `/rest/v1/publication_feedback?user_id=eq.${teacher.id}&publication_id=eq.${encodeURIComponent(publicationId)}`,
    { method: "DELETE", token: teacher.accessToken, prefer: "return=minimal" }
  ), "A teacher must be able to withdraw their own votes");

  console.log("Publication-feedback Supabase integration passed: teacher role, audience-scoped votes, learner denial, public aggregates and private vote rows.");
} finally {
  for (const id of createdIds) {
    await api(`/auth/v1/admin/users/${id}`, {
      method: "DELETE",
      key: serviceRoleKey,
      token: serviceRoleKey
    }).catch(() => {});
  }
  // The test votes are scoped to temporary accounts and cascade on account deletion.
}
