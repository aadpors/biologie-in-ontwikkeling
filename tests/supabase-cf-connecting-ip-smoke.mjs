import assert from "node:assert/strict";
import { randomUUID } from "node:crypto";

// Read-only Supabase REST request. limit=0 guarantees that no table rows are
// returned. The reserved TEST-NET address is deliberately supplied as a
// client-controlled CF-Connecting-IP value. The gateway log must show the
// actual network client address instead if Cloudflare overwrites the header.
const endpoint = new URL(
  "https://xhlkjruauimxrjyvqiac.supabase.co/rest/v1/publication_feedback?select=publication_id&limit=0"
);
const publishableKey = "sb_publishable_JMTRtNzb0FY30ukrmpvdRg_z2B9oRgt";
const forgedIp = "198.51.100.77"; // TEST-NET-2; never a real client address.
const marker = "BioScope-CF-Connecting-IP-Audit/" + randomUUID();

const response = await fetch(endpoint, {
  method: "GET",
  headers: {
    apikey: publishableKey,
    authorization: "Bearer " + publishableKey,
    accept: "application/json",
    "cf-connecting-ip": forgedIp,
    "user-agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 " + marker
  },
  signal: AbortSignal.timeout(15000)
});

const ray = response.headers.get("cf-ray");
const body = await response.text();
assert.equal(
  response.status,
  200,
  "The zero-row Supabase REST request should succeed; status=" + response.status +
    "; cf-ray=" + (ray || "missing") + "; response=" + body.slice(0, 300)
);
assert.ok(ray, "The Supabase API response should contain a Cloudflare Ray ID.");
assert.deepEqual(JSON.parse(body), [], "The limit=0 request must return no table rows.");
console.log("CF_HEADER_AUDIT_USER_AGENT=" + marker);
console.log("CF_HEADER_AUDIT_RAY=" + ray);
console.log("CF_HEADER_AUDIT_FORGED_IP=" + forgedIp);
console.log("CF_HEADER_AUDIT_STATUS=" + response.status);
