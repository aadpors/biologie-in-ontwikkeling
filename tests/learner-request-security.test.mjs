import assert from "node:assert/strict";
import fs from "node:fs";
import test from "node:test";

const signup = fs.readFileSync("supabase/functions/bioscope-learner-accounts/index.ts", "utf8");
const login = fs.readFileSync("supabase/functions/bioscope-learner-login/index.ts", "utf8");
const deletion = fs.readFileSync("supabase/functions/bioscope-delete-learner-account/index.ts", "utf8");

for (const [name, source] of [["signup", signup], ["login", login]]) {
  test(name + " bounds request parsing and requires exact JSON content type", () => {
    assert.match(source, /MAX_REQUEST_BODY_BYTES = 8 \* 1024/);
    assert.match(source, /async function readJsonBody\(req: Request\)/);
    assert.match(source, /req\.body\.getReader\(\)/);
    assert.match(source, /total > MAX_REQUEST_BODY_BYTES/);
    assert.ok(source.includes("application" + String.fromCharCode(92) + "/json"));
    assert.match(source, /await readJsonBody\(req\)/);
    assert.doesNotMatch(source, /await req\.json\(\)/);
    assert.match(source, /error instanceof RequestBodyError/);
  });

  test(name + " accepts only the intended site origins", () => {
    assert.match(source, /"https:\/\/bioscope\.edu\.eu\.org"/);
    assert.match(source, /"https:\/\/aadpors\.github\.io"/);
    assert.doesNotMatch(source, /"https:\/\/not-allowed\.example"/);
    assert.ok(source.includes("const PRODUCTION_ORIGINS = new Set(["));
    assert.ok(source.includes("const LOCAL_DEVELOPMENT_ORIGINS = new Set(["));
    assert.ok(source.includes("!HOSTED_EDGE_RUNTIME && LOCAL_DEVELOPMENT_ORIGINS.has(origin)"));
    assert.ok(source.includes("if (!isAllowedOrigin(origin))"));

  });
}

test("signup and login retain HMAC/IP and per-account rate limits", () => {
  assert.match(signup, /crypto\.subtle\.sign\("HMAC"/);
  assert.match(signup, /consume_bioscope_learner_signup_slot/);
  assert.match(login, /crypto\.subtle\.sign\("HMAC"/);
  assert.match(login, /consume_bioscope_learner_login_slot/);
  assert.match(login, /Sb-Forwarded-For/);
});

test("learner deletion has a production-only Origin allowlist", () => {
  assert.ok(deletion.includes("const PRODUCTION_ORIGINS = new Set(["));
  assert.ok(deletion.includes("const LOCAL_DEVELOPMENT_ORIGINS = new Set(["));
  assert.ok(deletion.includes("!HOSTED_EDGE_RUNTIME && LOCAL_DEVELOPMENT_ORIGINS.has(origin)"));
  assert.ok(deletion.includes("if (!isAllowedOrigin(origin))"));
});

test("learner deletion requires a verified, non-anonymous learner session", () => {
  assert.match(deletion, /AUTH\.auth\.getUser\(accessToken\)/);
  assert.match(deletion, /user\.is_anonymous/);
  assert.match(deletion, /bioscope_account_type !== "learner"/);
  assert.match(deletion, /ADMIN\.auth\.admin\.deleteUser\(user\.id\)/);
  assert.match(deletion, /"https:\/\/bioscope\.edu\.eu\.org"/);
});
