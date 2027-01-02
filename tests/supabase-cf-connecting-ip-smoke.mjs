import assert from "node:assert/strict";
import { randomUUID } from "node:crypto";

// Paired CORS preflights to the same Supabase REST endpoint. Preflight does
// not read table rows or require the caller to have table privileges. The
// baseline should reach the Supabase gateway. The second request deliberately
// supplies a reserved TEST-NET address as CF-Connecting-IP; Cloudflare should
// reject that client-controlled platform header before forwarding the request.
// This does not prove that every possible direct-origin path is unavailable.
const endpoint = new URL(
  "https://xhlkjruauimxrjyvqiac.supabase.co/rest/v1/publication_feedback?select=publication_id"
);
const forgedIp = "198.51.100.77"; // TEST-NET-2; never a real client address.
const marker = "BioScope-CF-Connecting-IP-Audit/" + randomUUID();
const baselineAgent = "BioScope-CF-Connecting-IP-Audit " + marker + "-baseline";
const spoofAgent = "BioScope-CF-Connecting-IP-Audit " + marker + "-spoof";
console.log("CF_HEADER_AUDIT_BASELINE_USER_AGENT=" + baselineAgent);
console.log("CF_HEADER_AUDIT_SPOOF_USER_AGENT=" + spoofAgent);

async function preflight(extraHeaders = {}) {
  const response = await fetch(endpoint, {
    method: "OPTIONS",
    headers: {
      origin: "https://bioscope.edu.eu.org",
      "access-control-request-method": "GET",
      "access-control-request-headers": "apikey,authorization,content-type",
      "user-agent": extraHeaders["cf-connecting-ip"] ? spoofAgent : baselineAgent,
      ...extraHeaders
    },
    signal: AbortSignal.timeout(15000)
  });
  return { response, body: await response.text(), ray: response.headers.get("cf-ray") };
}

const baseline = await preflight();
assert.equal(
  baseline.response.status,
  200,
  "The baseline Supabase REST preflight should succeed; status=" + baseline.response.status +
    "; cf-ray=" + (baseline.ray || "missing") + "; response=" + baseline.body.slice(0, 300)
);
assert.ok(baseline.ray, "The baseline response should contain a Cloudflare Ray ID.");

const spoof = await preflight({ "cf-connecting-ip": forgedIp });
assert.equal(
  spoof.response.status,
  403,
  "Cloudflare should reject a client-supplied CF-Connecting-IP header; status=" + spoof.response.status +
    "; cf-ray=" + (spoof.ray || "missing") + "; response=" + spoof.body.slice(0, 300)
);
assert.ok(spoof.ray, "The spoof-rejection response should contain a Cloudflare Ray ID.");
assert.match(
  spoof.body,
  /DNS points to prohibited IP/i,
  "The spoof request must be rejected by the Cloudflare edge, not by an application-level response."
);

console.log("CF_HEADER_AUDIT_BASELINE_RAY=" + baseline.ray);
console.log("CF_HEADER_AUDIT_BASELINE_STATUS=" + baseline.response.status);
console.log("CF_HEADER_AUDIT_FORGED_IP=" + forgedIp);
console.log("CF_HEADER_AUDIT_SPOOF_RAY=" + spoof.ray);
console.log("CF_HEADER_AUDIT_SPOOF_STATUS=" + spoof.response.status);
console.log("CF_HEADER_AUDIT_SPOOF_RESULT=blocked_at_cloudflare_edge");
