import assert from "node:assert/strict";
import { randomUUID } from "node:crypto";

// Paired read-only requests to Supabase REST. Both select zero rows. The
// baseline should reach the Supabase gateway. The second request deliberately
// supplies a reserved TEST-NET address as CF-Connecting-IP; Cloudflare should
// reject the client-supplied platform header before forwarding the request.
const endpoint = new URL(
  "https://xhlkjruauimxrjyvqiac.supabase.co/rest/v1/publication_feedback?select=publication_id&limit=0"
);
const publishableKey = "sb_publishable_JMTRtNzb0FY30ukrmpvdRg_z2B9oRgt";
const forgedIp = "198.51.100.77"; // TEST-NET-2; never a real client address.
const marker = "BioScope-CF-Connecting-IP-Audit/" + randomUUID();
const browserAgent = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 ";

async function request(extraHeaders = {}) {
  const response = await fetch(endpoint, {
    method: "GET",
    headers: {
      apikey: publishableKey,
      authorization: "Bearer " + publishableKey,
      accept: "application/json",
      "user-agent": browserAgent + marker + (extraHeaders["cf-connecting-ip"] ? "-spoof" : "-baseline"),
      ...extraHeaders
    },
    signal: AbortSignal.timeout(15000)
  });
  return { response, body: await response.text(), ray: response.headers.get("cf-ray") };
}

const baseline = await request();
assert.equal(
  baseline.response.status,
  200,
  "The baseline zero-row Supabase REST request should succeed; status=" + baseline.response.status +
    "; cf-ray=" + (baseline.ray || "missing") + "; response=" + baseline.body.slice(0, 300)
);
assert.ok(baseline.ray, "The baseline response should contain a Cloudflare Ray ID.");
assert.deepEqual(JSON.parse(baseline.body), [], "The baseline limit=0 request must return no table rows.");

const spoof = await request({ "cf-connecting-ip": forgedIp });
assert.equal(
  spoof.response.status,
  403,
  "Cloudflare should reject a client-supplied CF-Connecting-IP header; status=" + spoof.response.status +
    "; cf-ray=" + (spoof.ray || "missing") + "; response=" + spoof.body.slice(0, 300)
);
assert.ok(spoof.ray, "The spoof-rejection response should contain a Cloudflare Ray ID.");
assert.match(
  spoof.body,
  /Error 1000: DNS points to prohibited IP/i,
  "The spoof request must be rejected by the Cloudflare edge, not by an application-level response."
);

console.log("CF_HEADER_AUDIT_BASELINE_USER_AGENT=" + marker + "-baseline");
console.log("CF_HEADER_AUDIT_BASELINE_RAY=" + baseline.ray);
console.log("CF_HEADER_AUDIT_BASELINE_STATUS=" + baseline.response.status);
console.log("CF_HEADER_AUDIT_SPOOF_USER_AGENT=" + marker + "-spoof");
console.log("CF_HEADER_AUDIT_FORGED_IP=" + forgedIp);
console.log("CF_HEADER_AUDIT_SPOOF_RAY=" + spoof.ray);
console.log("CF_HEADER_AUDIT_SPOOF_STATUS=" + spoof.response.status);
console.log("CF_HEADER_AUDIT_SPOOF_RESULT=blocked_at_cloudflare_edge");
