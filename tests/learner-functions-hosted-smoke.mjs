import assert from "node:assert/strict";
import fs from "node:fs";

const html = fs.readFileSync("examenoefenen.html", "utf8");
const config = html.match(/createClient\("(https:\/\/[^"]+\.supabase\.co)","(sb_publishable_[^"]+)"\s*,/);
assert.ok(config, "The learner page must expose its existing public Supabase URL and publishable key.");

const projectUrl = config[1].replace(/\/$/, "");
const publishableKey = config[2];
const origin = "https://aadpors.github.io";
const functionNames = [
  "bioscope-learner-accounts",
  "bioscope-learner-login",
  "bioscope-delete-learner-account"
];

async function request(functionName, method, body) {
  const headers = {
    apikey: publishableKey,
    origin,
    accept: "application/json"
  };
  if (method === "OPTIONS") {
    headers["access-control-request-method"] = "POST";
    headers["access-control-request-headers"] = "apikey,authorization,content-type,x-client-info";
  } else {
    headers["content-type"] = "application/json";
  }
  const response = await fetch(projectUrl + "/functions/v1/" + functionName, {
    method,
    headers,
    ...(body === undefined ? {} : { body: JSON.stringify(body) }),
    signal: AbortSignal.timeout(20000)
  });
  const raw = await response.text();
  let payload = null;
  try { payload = raw ? JSON.parse(raw) : null; } catch { /* retain raw response for failure output */ }
  return { response, payload, raw };
}

for (const name of functionNames) {
  const preflight = await request(name, "OPTIONS");
  assert.equal(preflight.response.status, 200,
    name + " OPTIONS preflight failed: HTTP " + preflight.response.status + " " + preflight.raw);
  assert.equal(preflight.response.headers.get("access-control-allow-origin"), origin,
    name + " must allow the public BioScope origin");
  const methods = (preflight.response.headers.get("access-control-allow-methods") || "").toUpperCase();
  assert.ok(methods.includes("POST") && methods.includes("OPTIONS"),
    name + " must advertise POST and OPTIONS");
}

const signup = await request("bioscope-learner-accounts", "POST", { pin: "12345678" });
assert.equal(signup.response.status, 400,
  "Signup must reject a deliberately weak test PIN before provisioning: HTTP " +
  signup.response.status + " " + signup.raw);
assert.match(String(signup.payload?.error || ""), /pincode|herhaling|telreeks/i);

const login = await request("bioscope-learner-login", "POST", {
  code: "INVALID",
  pin: "12345678"
});
assert.equal(login.response.status, 401,
  "Login must reject a malformed test learner code: HTTP " +
  login.response.status + " " + login.raw);
assert.match(String(login.payload?.error || ""), /leerlingcode|pincode/i);
assert.equal(login.response.headers.get("cache-control"), "no-store",
  "Login responses must not be cached");

const deletion = await request("bioscope-delete-learner-account", "POST", {});
assert.equal(deletion.response.status, 401,
  "Account deletion must reject requests without a learner session: HTTP " +
  deletion.response.status + " " + deletion.raw);
assert.match(String(deletion.payload?.error || ""), /ingelogd|aanmelding/i);

process.stdout.write(
  "Hosted learner Edge Function smoke test passed: three OPTIONS checks, invalid signup/login rejected, and unauthenticated deletion rejected. No learner account or database row was created.\n"
);
