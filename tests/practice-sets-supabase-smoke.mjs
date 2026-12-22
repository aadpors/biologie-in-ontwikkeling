const base = process.env.API_URL || process.env.SUPABASE_URL;
const anonKey = process.env.ANON_KEY;
const serviceKey = process.env.SERVICE_ROLE_KEY;

if (!base || !anonKey || !serviceKey) {
  throw new Error("Supabase local API_URL, ANON_KEY or SERVICE_ROLE_KEY is missing.");
}

async function request(path, { key = anonKey, token = key, method = "GET", body, headers = {} } = {}) {
  const response = await fetch(new URL(path, base), {
    method,
    headers: {
      apikey: key,
      Authorization: `Bearer ${token}`,
      ...(body === undefined ? {} : { "Content-Type": "application/json" }),
      ...headers
    },
    ...(body === undefined ? {} : { body: JSON.stringify(body) })
  });
  const raw = await response.text();
  let data;
  try { data = raw ? JSON.parse(raw) : null; } catch { data = raw; }
  return { response, data };
}

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

async function expectOk(path, options, label) {
  const result = await request(path, options);
  assert(result.response.ok, `${label} failed (HTTP ${result.response.status})`);
  return result.data;
}

const suffix = Date.now();
const email = `bioscope-teacher-${suffix}@example.test`;
const password = `Local-test-${suffix}-Aa9!`;

const createdUser = await expectOk("/auth/v1/admin/users", {
  key: serviceKey,
  token: serviceKey,
  method: "POST",
  body: { email, password, email_confirm: true, app_metadata: { role: "teacher" } }
}, "Create local teacher");
assert(createdUser.id, "Auth did not return a teacher user ID.");

const login = await expectOk("/auth/v1/token?grant_type=password", {
  method: "POST",
  body: { email, password }
}, "Teacher password login");
assert(login.access_token, "Teacher login did not return an access token.");

const createdSet = await expectOk("/rest/v1/rpc/create_teacher_practice_set", {
  token: login.access_token,
  method: "POST",
  body: {
    p_title: "Supabase integratietest",
    p_instructions: "Formatief oefenen",
    p_settings: { shuffle: false },
    p_items: [{ question_id: "smoke-q1", question: { number: 1 }, feedback: { answerText: "Antwoordmodel" } }]
  }
}, "Create practice set through PostgREST");
assert(createdSet.id, "Create RPC returned no set ID.");

const directInsert = await request("/rest/v1/teacher_practice_sets", {
  token: login.access_token,
  method: "POST",
  body: { owner_id: createdUser.id, title: "Directe insert mag niet" }
});
assert(!directInsert.response.ok,
  "Teacher unexpectedly has direct INSERT privileges on practice-set tables.");

const directUpdate = await request(`/rest/v1/teacher_practice_sets?id=eq.${createdSet.id}`, {
  token: login.access_token,
  method: "PATCH",
  body: { title: "Directe update mag niet" }
});
assert(!directUpdate.response.ok,
  "Teacher unexpectedly has direct UPDATE privileges on practice-set tables.");

const published = await expectOk("/rest/v1/rpc/publish_teacher_practice_set", {
  token: login.access_token,
  method: "POST",
  body: { p_practice_set_id: createdSet.id }
}, "Publish practice set");
assert(typeof published.access_code === "string" && published.access_code.length === 20,
  "Published share code is not 20 characters.");

const anonymous = await expectOk("/auth/v1/signup", {
  method: "POST",
  body: { data: {} }
}, "Anonymous Auth sign-in");
assert(anonymous.access_token && anonymous.user?.is_anonymous === true,
  "Auth did not create an anonymous user session.");

const studentSet = await expectOk("/rest/v1/rpc/get_public_teacher_practice_set", {
  token: anonymous.access_token,
  method: "POST",
  body: { p_access_code: published.access_code }
}, "Student share-code RPC");
assert(studentSet.title === "Supabase integratietest" && studentSet.items?.length === 1,
  "Student did not receive the published set and question.");

const directRead = await expectOk("/rest/v1/teacher_practice_sets?select=id", {
  token: anonymous.access_token
}, "Student direct table read");
assert(Array.isArray(directRead) && directRead.length === 0,
  "Student could read teacher-owned table rows directly.");

const privateSchema = await request("/rest/v1/", {
  headers: { "Accept-Profile": "bioscope_private" }
});
assert(privateSchema.response.status === 406,
  "bioscope_private is exposed through PostgREST (expected HTTP 406).");

const unauthenticatedRpc = await request("/rest/v1/rpc/get_public_teacher_practice_set", {
  method: "POST",
  body: { p_access_code: published.access_code }
});
assert(!unauthenticatedRpc.response.ok,
  "Share-code RPC unexpectedly allowed a request without an Auth session.");

const updatedPublished = await expectOk("/rest/v1/rpc/update_teacher_practice_set", {
  token: login.access_token,
  method: "POST",
  body: {
    p_practice_set_id: createdSet.id,
    p_title: "Supabase integratietest bijgewerkt",
    p_instructions: "Nieuwe instructie",
    p_settings: { shuffle: true },
    p_items: [{ question_id: "smoke-q2", question: { number: 2 }, feedback: { answerText: "Nieuw antwoordmodel" } }]
  }
}, "Update published practice set");
assert(updatedPublished.status === "published",
  "Update RPC must preserve the published status.");

const anonymous = await expectOk("/auth/v1/signup", {
  method: "POST",
  body: { data: {} }
}, "Anonymous Auth sign-in");
assert(anonymous.access_token && anonymous.user?.is_anonymous === true,
  "Auth did not create an anonymous user session.");

const studentSet = await expectOk("/rest/v1/rpc/get_public_teacher_practice_set", {
  token: anonymous.access_token,
  method: "POST",
  body: { p_access_code: published.access_code }
}, "Student share-code RPC");
assert(studentSet.title === "Supabase integratietest bijgewerkt" && studentSet.instructions === "Nieuwe instructie" && studentSet.items?.length === 1,
  "The existing student share code did not return the updated published set.");
assert(studentSet.items[0].question_id === "smoke-q2",
  "Updated published question snapshot was not returned to the student.");

const directRead = await expectOk("/rest/v1/teacher_practice_sets?select=id", {
  token: anonymous.access_token
}, "Student direct table read");
assert(Array.isArray(directRead) && directRead.length === 0,
  "Student could read teacher-owned table rows directly.");

const privateSchema = await request("/rest/v1/", {
  headers: { "Accept-Profile": "bioscope_private" }
});
assert(privateSchema.response.status === 406,
  "bioscope_private is exposed through PostgREST (expected HTTP 406).");

const unauthenticatedRpc = await request("/rest/v1/rpc/get_public_teacher_practice_set", {
  method: "POST",
  body: { p_access_code: published.access_code }
});
assert(!unauthenticatedRpc.response.ok,
  "Share-code RPC unexpectedly allowed a request without an Auth session.");

console.log("PASS: real GoTrue anonymous Auth, teacher login, PostgREST RPCs, published-set editing with stable share code, direct-table RLS and private-schema exposure.");
