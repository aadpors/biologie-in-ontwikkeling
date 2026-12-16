import fs from "node:fs";
import assert from "node:assert/strict";

const html=fs.readFileSync("examenoefenen.html","utf8");
const migration=fs.readFileSync("supabase/migrations/20261216100000_bioscope_learner_profiles.sql","utf8");
const edge=fs.readFileSync("supabase/functions/bioscope-learner-accounts/index.ts","utf8");
const config=fs.readFileSync("supabase/config.toml","utf8");

assert.match(html,/<script type="module">[\s\S]*?createClient\(/);
assert.match(html,/id="showCreateLearner"/);
assert.match(html,/id="showLoginLearner"/);
assert.match(html,/id="learnerCodeNotice"/);
assert.match(html,/bioscope_learner_progress/);
assert.match(html,/clearLocalPracticeState\(\)/);
assert.match(html,/saveGuestPracticeState/);
assert.match(html,/restoreGuestPracticeState/);
assert.match(html,/readLearnerPending/);
assert.match(html,/writeLearnerPending/);
assert.match(html,/const pending=readLearnerPending\(\);for\(const \[id,row\] of Object\.entries\(pending\)\)/);
assert.match(html,/zonder leerlingcode en pincode kan je profiel niet worden hersteld/);
assert.match(html,/queueLearnerProgressSync\(id\)/);
assert.match(html,/async function mergeGuestPracticeIntoLearner\(\)/);
assert.match(html,/signInLearner\(code,pin,true\)/);
assert.match(html,/signInLearner\(code,pin,preserveGuest=false\)/);
assert.match(html,/async function startLearnerPractice\(\)/);
assert.doesNotMatch(html,/student.?number.*password/i);

const start=html.indexOf('<script type="module">')+'<script type="module">'.length;
const end=html.indexOf("</script>",start);
assert.ok(start>0&&end>start,"Module-script moet correct afgesloten zijn");
const script=html.slice(start,end).replace(/^import .*;\s*/m,"");
assert.doesNotThrow(()=>new Function(script),"Oefenmodule-script moet syntactisch geldig JavaScript zijn");

assert.match(migration,/create table if not exists public\.bioscope_learner_profiles/);
assert.match(migration,/create table if not exists public\.bioscope_learner_progress/);
assert.match(migration,/touch_learner_progress_updated_at/);
assert.match(migration,/as \$learner_progress_timestamp\$/);
assert.match(migration,/\$learner_progress_timestamp\$;/);
assert.match(migration,/before insert or update on public\.bioscope_learner_progress/);
assert.match(migration,/enable row level security/i);
assert.match(migration,/user_id = \(select auth\.uid\(\)\)/);
assert.match(migration,/exists \(select 1 from public\.bioscope_learner_profiles p where p\.user_id = \(select auth\.uid\(\)\)\)/);
assert.match(migration,/is_anonymous/);
assert.match(migration,/app_metadata/);
assert.match(migration,/revoke insert, update, delete on public\.bioscope_learner_profiles from authenticated/i);
assert.match(migration,/consume_bioscope_learner_signup_slot/);
assert.match(migration,/if v_count >= 100 then/);
assert.doesNotMatch(migration,/grant .* to anon/i);

assert.match(config,/\[functions\.bioscope-learner-accounts\]/);
assert.match(config,/verify_jwt = false/);
assert.match(edge,/SUPABASE_SERVICE_ROLE_KEY/);
assert.match(edge,/auth\.admin\.createUser/);
assert.match(edge,/email_confirm: true/);
assert.match(edge,/consume_bioscope_learner_signup_slot/);
assert.match(edge,/^\s*if \(!ALLOWED_ORIGINS\.has\(origin\)\)/m);
assert.match(edge,/\^\\d\{8,12\}\$/);
assert.match(edge,/learner_code: code/);
assert.doesNotMatch(edge,/SERVICE_ROLE_KEY.{0,30}json\(/s);

console.log("Learner profiles: UI, module syntax, RLS isolation and account provisioning checks passed.");
