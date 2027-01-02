import assert from "node:assert/strict";
import { randomUUID } from "node:crypto";

// Read-only gateway preflight. The two documentation-only addresses are
// deliberately forged as a test: Cloudflare should replace CF-Connecting-IP
// with the network address actually connecting to its edge before Supabase
// records the request. This does not invoke an application function or write
// to the BioScope database.
const endpoint = new URL(
  "https://xhlkjruauimxrjyvqiac.supabase.co/rest/v1/publication_feedback?select=publication_id"
);
const forgedIp = "198.51.100.77"; // TEST-NET-2; never a real client address.
const marker = "BioScope-CF-Connecting-IP-Audit/" + randomUUID();

const response = await fetch(endpoint, {
  method: "OPTIONS",
  headers: {
    origin: "https://bioscope.edu.eu.org",
    "access-control-request-method": "GET",
    "access-control-request-headers": "apikey,authorization,content-type",
    "cf-connecting-ip": forgedIp,
    "user-agent": marker
  },
  signal: AbortSignal.timeout(15000)
});

assert.equal(response.status, 200, "The read-only Supabase API preflight should succeed.");
const ray = response.headers.get("cf-ray");
assert.ok(ray, "The Supabase API response should contain a Cloudflare Ray ID.");
console.log("CF_HEADER_AUDIT_USER_AGENT=" + marker);
console.log("CF_HEADER_AUDIT_RAY=" + ray);
console.log("CF_HEADER_AUDIT_FORGED_IP=" + forgedIp);
console.log("CF_HEADER_AUDIT_STATUS=" + response.status);
