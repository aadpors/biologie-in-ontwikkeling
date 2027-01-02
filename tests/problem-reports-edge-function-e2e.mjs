import assert from "node:assert/strict";
import { createHash, createHmac } from "node:crypto";

const apiUrl = process.env.API_URL;
const publishableKey = process.env.PUBLISHABLE_KEY;
const serviceRoleKey = process.env.SERVICE_ROLE_KEY;
const secretKey = process.env.SECRET_KEY;
if (!apiUrl || !publishableKey || !serviceRoleKey || !secretKey) {
  throw new Error("API_URL, PUBLISHABLE_KEY, SERVICE_ROLE_KEY and SECRET_KEY are required for local problem-report tests.");
}

const baseUrl = apiUrl.replace(/\/$/, "");
const endpoint = baseUrl + "/functions/v1/bioscope-submit-problem-report";
const origin = "http://localhost:3000";
const token = "XXXX.DUMMY.TOKEN.XXXX";
const baseHeaders = {
  apikey: publishableKey,
  "content-type": "application/json",
  origin,
  "cf-connecting-ip": "198.51.100.20"
};
const report = description => ({
  category: "content_error",
  description,
  page_key: "practice",
  page_path: "/examenoefenen.html",
  page_title: "BioScope | Examenoefenen",
  report_origin: "question",
  question_id: "havo-2025-t1-q04",
  question_number: 4,
  exam_level: "havo",
  exam_year: 2025,
  exam_period: 1,
  context_label: "Celbiologie",
  turnstileToken: token
});
async function post(body, headers = baseHeaders) {
  return fetch(endpoint, { method: "POST", headers, body: JSON.stringify(body) });
}

const preflight = await fetch(endpoint, { method: "OPTIONS", headers: { origin } });
assert.equal(preflight.status, 200, "Local Edge Function must accept the preview origin");
// The local Supabase gateway may answer preflight with its own wildcard
// CORS header; actual POSTs still pass through the Edge Function Origin check.


const blockedOrigin = await post(report("Blocked origin test report"), {
  ...baseHeaders,
  origin: "https://not-bioscope.example"
});
assert.equal(blockedOrigin.status, 403, "Unknown origins must be rejected");

const missingIp = await post(report("Missing trusted IP test report"), {
  apikey: publishableKey,
  "content-type": "application/json",
  origin
});
assert.equal(missingIp.status, 503, "Requests without the trusted Cloudflare client-IP header must fail closed");

const unexpectedField = await post({
  ...report("Unexpected report field test"),
  email: "not-collected@example.invalid"
});
assert.equal(unexpectedField.status, 400, "Unexpected identifiers must be rejected before Turnstile verification or storage");

const oversizedStream = new ReadableStream({
  start(controller) {
    controller.enqueue(new TextEncoder().encode(JSON.stringify(report("x".repeat(9000)))));
    controller.close();
  }
});
const oversized = await fetch(endpoint, {
  method: "POST",
  headers: baseHeaders,
  body: oversizedStream,
  duplex: "half"
});
assert.equal(oversized.status, 413, "Oversized chunked requests without Content-Length must be rejected");

const invalidToken = await post({
  ...report("Forged Turnstile token test report"),
  turnstileToken: "forged-browser-token"
}, {
  ...baseHeaders,
  "cf-connecting-ip": "198.51.100.21"
});
assert.equal(invalidToken.status, 403, "A forged Turnstile token must be rejected");

const good = await post(report("Valid BioScope report from local E2E test"));
assert.equal(good.status, 200, "A valid Turnstile submission within the limit must be accepted");
assert.equal((await good.json()).ok, true);

// Seed the rate limiter directly with the service role. The production Edge
// Function uses the same server-held key and HMAC algorithm for the client IP.
const limitedIp = "198.51.100.22";
const limiterKey = createHash("sha256")
  .update("bioscope:problem-reports:ip-rate-limit:v1\\n" + secretKey)
  .digest();
const ipHash = createHmac("sha256", limiterKey).update(limitedIp).digest("hex");
for (let index = 0; index < 40; index++) {
  const response = await fetch(baseUrl + "/rest/v1/rpc/consume_bioscope_problem_report_slot", {
    method: "POST",
    headers: {
      apikey: serviceRoleKey,
      authorization: "Bearer " + serviceRoleKey,
      "content-type": "application/json"
    },
    body: JSON.stringify({ p_ip_hash: ipHash })
  });
  assert.equal(response.status, 200, "Rate-limit RPC must accept service-role calls");
  assert.equal(await response.json(), true, "Each of the first 40 attempts should be accepted");
}
const deniedAttempt = await fetch(baseUrl + "/rest/v1/rpc/consume_bioscope_problem_report_slot", {
  method: "POST",
  headers: {
    apikey: serviceRoleKey,
    authorization: "Bearer " + serviceRoleKey,
    "content-type": "application/json"
  },
  body: JSON.stringify({ p_ip_hash: ipHash })
});
assert.equal(deniedAttempt.status, 200);
assert.equal(await deniedAttempt.json(), false, "The 41st attempt must be denied by the database limiter");

const limited = await post(report("Over-limit BioScope report"), {
  ...baseHeaders,
  "cf-connecting-ip": limitedIp
});
assert.equal(limited.status, 429, "The Edge Function must enforce the database rate limit");

const query = new URLSearchParams({
  select: "id,description,page_path,question_id",
  description: "eq.Valid BioScope report from local E2E test"
});
const stored = await fetch(baseUrl + "/rest/v1/bioscope_problem_reports?" + query, {
  headers: { apikey: serviceRoleKey, authorization: "Bearer " + serviceRoleKey }
});
assert.equal(stored.status, 200, "Service role should be able to verify stored reports");
const rows = await stored.json();
assert.equal(rows.length, 1, "Exactly one valid report should have been stored");
assert.equal(rows[0].page_path, "/examenoefenen.html");
assert.equal(rows[0].question_id, "havo-2025-t1-q04");
console.log("BioScope problem-report Edge Function: Turnstile, origin checks, HMAC IP limiting and DB writes OK.");
