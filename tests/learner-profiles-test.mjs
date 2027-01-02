import fs from "node:fs";
import assert from "node:assert/strict";

const html=fs.readFileSync("examenoefenen.html","utf8");
const migration=fs.readFileSync("supabase/migrations/20261219100220_bioscope_learner_profiles.sql","utf8");
const rateLimitRlsMigration=fs.readFileSync("supabase/migrations/20261219140427_secure_learner_rate_limit_tables.sql","utf8");
const firstAttemptMigration=fs.readFileSync("supabase/migrations/20261220192201_bioscope_learner_first_attempt_stats.sql","utf8");
const privateStatsMigration=fs.readFileSync("supabase/migrations/20261220192959_private_learner_stats_rpc.sql","utf8");
const benchmarkMigration=fs.readFileSync("supabase/migrations/20261220193515_learner_benchmark_eligibility.sql","utf8");
const questionCountMigration=fs.readFileSync("supabase/migrations/20261220200309_learner_question_count_from_progress.sql","utf8");
const aiAssistanceMigration=fs.readFileSync("supabase/migrations/20261221110000_bioscope_ai_assistance.sql","utf8");
const rateLimitRlsCheck=fs.readFileSync("tests/learner-rate-limit-rls-check.sql","utf8");
const edge=fs.readFileSync("supabase/functions/bioscope-learner-accounts/index.ts","utf8");
const deleteEdge=fs.readFileSync("supabase/functions/bioscope-delete-learner-account/index.ts","utf8");
const loginEdge=fs.readFileSync("supabase/functions/bioscope-learner-login/index.ts","utf8");
const configJsonc=fs.readFileSync("supabase/config.jsonc","utf8");
const activeConfig=JSON.parse(configJsonc);

assert.match(html,/<script type="module">[\s\S]*?createClient\(/);
assert.match(html,/id="showCreateLearner"/);
assert.match(html,/id="showLoginLearner"/);
assert.match(html,/<input id="createLearnerPin" type="password" inputmode="numeric" pattern="\[0-9\]\{8,12\}" minlength="8" maxlength="12" autocomplete="new-password" required>/,"Signup PIN must be numeric, bounded and not autofilled from a saved password");
assert.match(html,/<input id="confirmLearnerPin" type="password" inputmode="numeric" pattern="\[0-9\]\{8,12\}" minlength="8" maxlength="12" autocomplete="new-password" required>/,"Signup must confirm the PIN with matching client-side constraints");
assert.match(html,/<input id="loginLearnerCode" type="text" minlength="10" maxlength="10" autocapitalize="characters" autocomplete="username" required>/,"Login code input must match the generated fixed-length identifier");
assert.match(html,/<input id="loginLearnerPin" type="password" inputmode="numeric" minlength="8" maxlength="12" autocomplete="current-password" required>/,"Login PIN must use password masking and current-password autofill semantics");
assert.match(html,/id="learnerStatQuestions"/,"Learner profile must show first-attempt question count");
assert.match(html,/id="learnerStatPoints"/,"Learner profile must show first-attempt score over possible points");
assert.match(html,/id="learnerStatPercentile"/,"Learner profile must show a percentile");
assert.match(html,/get_bioscope_learner_stats/,"Stats must be loaded through the aggregate RPC");
assert.match(html,/bioscope_learner_first_attempts/,"Immutable first attempts must be stored separately from mutable progress");
assert.match(html,/function queueLearnerFirstAttempt/,"The frontend must capture a first scored attempt");
assert.match(html,/syncPendingLearnerFirstAttempts/,"Queued first attempts must be retried after reconnect");
assert.match(html,/id="learnerAccountStatus" class="learner-account-status" role="status" aria-live="polite"/,"Account feedback must be announced accessibly to assistive technology");
assert.match(html,/id="learnerCodeNotice" class="learner-code-notice" hidden/,"New learner code must be concealed outside the one-time creation notice");

assert.match(html,/gekoppeld aan je leerlingcode/);
assert.match(html,/geen naam of e-mailadres op te geven/);
assert.match(html,/definitief verwijderen/);
assert.match(html,/id="learnerCodeNotice"/);
const signupHandler=html.slice(html.indexOf('$("createLearnerForm").addEventListener'),html.indexOf('$("loginLearnerForm").addEventListener'));
assert.ok(signupHandler.indexOf('$("learnerCodeNotice").hidden=false')<signupHandler.indexOf("await signInLearner(createdCode,pin,true)"),"Generated learner code must be shown before automatic login");
assert.match(html,/id="deleteLearnerAccount"/);
const logoutHandler=html.slice(html.indexOf('$("signOutLearner").addEventListener'),html.indexOf('$("deleteLearnerAccount").addEventListener'));
assert.ok(logoutHandler.indexOf("learnerSyncTimers.values()")<logoutHandler.indexOf("supabase.auth.signOut"),"Logout must cancel pending debounce timers before ending the session");
assert.ok(logoutHandler.indexOf("await Promise.all([...learnerPersistChains.values()]")<logoutHandler.indexOf("supabase.auth.signOut"),"Logout must wait for active writes to settle while preserving the local pending queue");
assert.match(logoutHandler,/learnerUserId!==signingOutId/,"Logout must abort if the active account changes while waiting for writes");
assert.match(logoutHandler,/signOut\(\{scope:"local"\}\)/,"Logout should end only the learner's local Auth session");
const deleteHandler=html.slice(html.indexOf('$("deleteLearnerAccount").addEventListener'),html.indexOf('$("copyLearnerCode").addEventListener'));
assert.ok(deleteHandler.indexOf("learnerSyncTimers.values()")<deleteHandler.indexOf("bioscope-delete-learner-account"),"Profile deletion must cancel delayed sync timers before deleting the cloud account");
assert.ok(deleteHandler.indexOf("await Promise.all([...learnerPersistChains.values()]")<deleteHandler.indexOf("bioscope-delete-learner-account"),"Profile deletion must wait for active writes to settle before deleting the account");
assert.match(deleteHandler,/learnerUserId!==deletedId/,"Profile deletion must abort if the active account changes while waiting for writes");
assert.match(deleteHandler,/try\{await supabase\.auth\.signOut\(\{scope:"local"\}\);\}catch\{\}resetAiCoachSession\(\);if\(deletedId\)\{try\{localStorage\.removeItem\("bioscopeLearnerPending:"\+deletedId\);localStorage\.removeItem\("bioscopeLearnerFirstAttemptsPending:"\+deletedId\);\}catch\{\}\}learnerSession=false/,"After server-side deletion succeeds, reset AI conversation memory and keep the deleted account from remaining active even if local cleanup fails");
assert.match(html,/bioscope-delete-learner-account/);
assert.match(html,/window\.confirm\(/);
assert.match(html,/bioscope_learner_progress/);
assert.match(html,/clearLocalPracticeState\(\)/);
assert.match(html,/saveGuestPracticeState/);
assert.match(html,/restoreGuestPracticeState/);
assert.match(html,/readLearnerPending/);
assert.match(html,/writeLearnerPending/);
assert.match(html,/const pending=readLearnerPending\(\);if\(error\)\{for\(const \[id,row\] of Object\.entries\(pending\)\)/,"If cloud restore fails, queued answers must still be restored locally");
assert.match(html,/if\(error\)\{for\(const \[id,row\] of Object\.entries\(pending\)\)\{[\s\S]*?render\(\);learnerStatus\(learnerPendingStorageFailed\?/, "Cloud-read failures must preserve queued answers and report their recovery status");
assert.match(html,/const cloudRowsById=new Map\(\(rows\|\|\[\]\)\.map\(row=>\[row\.question_id,row\]\)\);let pendingSyncFailed=false;for\(const \[id,row\] of Object\.entries\(pending\)\)/,"When cloud read succeeds, compare pending snapshots against synced cloud rows");
assert.ok(html.includes("if(cloudRow&&(cloudIsNewer||(JSON.stringify(cloudRow.answer||{})===JSON.stringify(row.answer||{})&&(cloudRow.self_score??null)===(row.self_score??null)&&Boolean(cloudRow.answer_model_revealed)===Boolean(row.answer_model_revealed))))"),"A queue row must be discarded when the cloud row is newer or already contains the same progress");
assert.ok(html.includes('select("question_id,answer,self_score,answer_model_revealed,updated_at")'),"Cloud restore must retrieve the server timestamp for conflict resolution");
assert.match(html,/const cloudIsNewer=Number\.isFinite\(pendingUpdatedAt\)&&Number\.isFinite\(cloudUpdatedAt\)&&cloudUpdatedAt>pendingUpdatedAt/,"A cloud row newer than an offline pending snapshot must win during restore");
assert.match(html,/delete pending\[id\];saveLearnerPending\("bioscopeLearnerPending:"\+restoringUserId,pending\);continue;/,"Matching cloud snapshots must be removed from the pending queue before cloud restore");
assert.match(html,/zonder leerlingcode en pincode kan je profiel niet worden hersteld/);
assert.match(html,/queueLearnerProgressSync\(id\)/);
assert.match(html,/const pendingKey="bioscopeLearnerPending:"\+scheduledUserId/,"Progress must be written to the account-specific local pending queue immediately when changed");
assert.match(html,/pending\[questionId\]=queuedRow/,"Queued progress snapshot must be recoverable before the debounce timer fires");
assert.ok(html.indexOf("pending[questionId]=queuedRow")<html.indexOf("setTimeout(()=>{learnerSyncTimers.delete(questionId)"),"Local recovery queue must be updated before delayed cloud sync");
assert.match(html,/let pendingReadable=true;try\{pending=JSON\.parse\(localStorage\.getItem\(pendingKey\)\|\|"\{\}"\)\|\|\{\};\}catch\{learnerPendingStorageFailed=true;pendingReadable=false;\}if\(pendingReadable\)\{pending\[questionId\]=queuedRow;saveLearnerPending\(pendingKey,pending\);\}/,"Debounced progress updates must not overwrite an unreadable local pending queue");
assert.match(html,/const scheduledUserId=learnerUserId/,"Delayed sync must capture the account that scheduled it");
assert.match(html,/learnerUserId!==scheduledUserId/,"Delayed sync must be cancelled after an account switch");
assert.match(html,/const learnerPersistChains=new Map\(\)/,"Progress writes must be serialized per question");
assert.match(html,/function saveLearnerPending\(key,value\)\{try\{localStorage\.setItem\(key,JSON\.stringify\(value\)\);return true;\}catch\{learnerPendingStorageFailed=true;return false;\}\}/,"Offline queue writes must report when browser storage is unavailable instead of silently claiming local persistence");
assert.match(html,/function readLearnerPending\(\)\{try\{return JSON\.parse\(localStorage\.getItem\("bioscopeLearnerPending:"\+learnerUserId\)\|\|"\{\}"\)\|\|\{\};\}catch\{learnerPendingStorageFailed=true;return \{\};\}\}/,"Unreadable offline queues must be reported instead of silently treated as empty");
assert.match(html,/let pendingReadable=true;try\{pending=JSON\.parse\(localStorage\.getItem\(pendingKey\)\|\|"\{\}"\)\|\|\{\};\}catch\{learnerPendingStorageFailed=true;pendingReadable=false;\}if\(pendingReadable\)pending\[questionId\]=row;const pendingStored=pendingReadable&&saveLearnerPending\(pendingKey,pending\)/,"An unreadable offline queue must not be overwritten with a partial replacement; cloud sync may still proceed");
assert.match(html,/if\(error\)\{learnerStatus\(pendingStored\?"Je voortgang is lokaal bewaard en wordt later opnieuw gesynchroniseerd\.":"Online opslaan is mislukt en de lokale opslag is niet beschikbaar\.[^"]*",true\);return false;\}/,"Cloud write failures must report whether queued local progress was actually stored and explain how to avoid losing the current answer");
assert.match(html,/pendingStored\?"Je voortgang is lokaal bewaard en wordt later opnieuw gesynchroniseerd\."/,"Sync failure messaging may claim local persistence only after the pending queue was stored");
assert.match(html,/learnerPendingStorageFailed\?"De lokale opslag voor je offline voortgang is niet beschikbaar\./,"Restore must not claim local recovery when browser storage failed");
assert.match(html,/const targetUserId=learnerUserId/,"A queued write must remain bound to the account that started it");
assert.match(html,/previous\.catch\(\(\)=>\{\}\)\.then\(async\(\)=>/,"A failed write must not block later queued updates");
assert.match(html,/learnerPersistChains\.set\(questionId,current\)/);
assert.match(html,/const restoringUserId=learnerUserId/,"Progress restore must capture the initiating account");
assert.match(html,/const isSameSession=\(\)=>learnerSession&&learnerUserId===restoringUserId/,"Late restore responses must be ignored after account switch");
assert.match(html,/\.eq\("user_id",restoringUserId\)/,"Cloud restore must query only the captured account");
assert.match(html,/await persistLearnerQuestion\(id\);if\(!isSameSession\(\)\)return/,"Pending writes must stop restoring after account switch");
assert.match(html,/latest\[questionId\]\?\.updated_at===row\.updated_at/,"Only the matching successful write may clear its pending row");
assert.match(html,/const learnerRestoreInFlight=new Map\(\)/,"Progress restore requests must be deduplicated per learner account");
assert.match(html,/const learnerRestoreRetryRequested=new Set\(\)/,"A reconnect event during an active restore must queue one further attempt instead of being lost");
assert.match(html,/window\.addEventListener\("online",/,"An active learner's pending progress must be retried automatically when network connectivity returns");
assert.match(html,/restoreLearnerProgress\(true\)/,"Reconnect handling must request a retry even when another restore is already running");
assert.match(html,/if\(error\)\{for\(const \[id,row\] of Object\.entries\(pending\)\)/,"A failed cloud read must restore the account's locally queued answers instead of leaving the exercise state empty");
assert.match(html,/Je lokaal bewaarde antwoorden zijn hersteld en worden opnieuw gesynchroniseerd zodra de verbinding terugkomt/,"Offline restore must explain that local answers are available and will retry on reconnect");
assert.match(html,/const mergeGuest=preserveGuest;const activationBefore=learnerActivationToken;if\(!await activateLearnerSession\(mergeGuest\)\)\{if\(learnerActivationToken===activationBefore\+1\)await supabase\.auth\.signOut\(\{scope:"local"\}\);throw new Error\("Dit account is geen leerlingprofiel of de aanmelding is ondertussen gewijzigd\."\);\}/,"Invalid account role must clean up only its own local session and avoid signing out a newer concurrent activation");
assert.match(html,/async function mergeGuestPracticeIntoLearner\(\)/);
const guestMergeSource=html.slice(html.indexOf("async function mergeGuestPracticeIntoLearner"),html.indexOf("async function signInLearner"));
assert.match(guestMergeSource,/queueLearnerFirstAttempt\(question(?:,true)?\)/,"Scored guest questions must be recorded as first attempts when the guest profile is merged into a learner account");
assert.match(guestMergeSource,/removeItem\("bioscopeLearnerGuestBackupV1"\)/,"After the guest data is safely queued to the learner account, its shared guest backup must be consumed so a second learner cannot inherit it");

assert.match(html,/await signInLearner\(code,pin\);/);
assert.match(html,/signInLearner\(code,pin,preserveGuest=false\)/);
assert.match(html,/async function startLearnerPractice\(\)/);
assert.match(html,/supabase\.auth\.onAuthStateChange\(/,"The learner UI must observe Supabase Auth session invalidation");
assert.match(html,/event!=="SIGNED_OUT"\|\|!learnerSession/,"An external sign-out must clear only an active learner UI");
assert.match(html,/\+\+learnerActivationToken/,"An external sign-out must invalidate outstanding learner activation/restore work");
assert.match(html,/Je leerlingaanmelding is beëindigd/,"An externally invalidated learner session must provide clear feedback and request a new login");
assert.doesNotMatch(html,/student.?number.*password/i);

const start=html.indexOf('<script type="module">')+'<script type="module">'.length;
const end=html.indexOf("</script>",start);
assert.ok(start>0&&end>start,"Module-script moet correct afgesloten zijn");
const script=html.slice(start,end).replace(/^import .*;\s*/m,"");
assert.doesNotThrow(()=>new Function(script),"Oefenmodule-script moet syntactisch geldig JavaScript zijn");

assert.match(migration,/create table if not exists public\.bioscope_learner_profiles/);
assert.match(migration,/create table if not exists public\.bioscope_learner_progress/);
assert.match(firstAttemptMigration,/create table if not exists public\.bioscope_learner_first_attempts/);
assert.match(firstAttemptMigration,/primary key \(user_id, question_id\)/);
assert.match(firstAttemptMigration,/earned_points <= max_points/);
assert.match(firstAttemptMigration,/enable row level security/i);
assert.match(firstAttemptMigration,/for select to authenticated[\s\S]*?user_id = \(select auth\.uid\(\)\)/);
assert.match(firstAttemptMigration,/for insert to authenticated[\s\S]*?user_id = \(select auth\.uid\(\)\)/);
assert.match(firstAttemptMigration,/revoke all on public\.bioscope_learner_first_attempts from public, anon, authenticated/i);
assert.match(firstAttemptMigration,/grant select, insert on public\.bioscope_learner_first_attempts to authenticated/i);
assert.doesNotMatch(firstAttemptMigration,/for update to authenticated|for delete to authenticated/i);
assert.match(privateStatsMigration,/create or replace function bioscope_private\.get_bioscope_learner_stats\(\)/);
assert.match(privateStatsMigration,/security definer[\s\S]*?set search_path = ''/i);
assert.match(privateStatsMigration,/v_user_id uuid := auth\.uid\(\)/);
assert.match(privateStatsMigration,/questions_made >= 10 and peer_summary\.peer_count >= 10/);
assert.match(privateStatsMigration,/drop function public\.get_bioscope_learner_stats\(\)/);
assert.match(privateStatsMigration,/create function public\.get_bioscope_learner_stats\(\)/);
assert.match(privateStatsMigration,/security invoker/i,"Public stats RPC must use invoker privileges and only delegate to the non-exposed private function");
assert.match(privateStatsMigration,/select \* from bioscope_private\.get_bioscope_learner_stats\(\)/);
assert.match(privateStatsMigration,/revoke all on function public\.get_bioscope_learner_stats\(\) from public, anon, authenticated/i);
assert.match(privateStatsMigration,/grant execute on function public\.get_bioscope_learner_stats\(\) to authenticated/i);
assert.match(benchmarkMigration,/add column if not exists benchmark_eligible boolean not null default true/i,
  "New learner profiles must be eligible for the future peer benchmark by default");
assert.match(benchmarkMigration,/update public\.bioscope_learner_profiles\s+set benchmark_eligible = false/i,
  "Pre-existing test profiles must be excluded from the pupil benchmark");
assert.match(benchmarkMigration,/p\.benchmark_eligible/,"The private statistics calculation must read benchmark eligibility");
assert.match(benchmarkMigration,/p\.benchmark_eligible = true/,"Only eligible learner profiles may appear in the comparison cohort");
assert.match(benchmarkMigration,/p\.questions_made >= 10/,"Each comparison learner must have at least ten first attempts");
assert.match(questionCountMigration,/public\.bioscope_learner_progress/,"The made-question counter must use saved answers, not only scored attempts");
assert.match(questionCountMigration,/scored_questions bigint/,"The aggregate must separately report first attempts with a score");
assert.match(questionCountMigration,/jsonb_array_elements_text/,"Incomplete closed-response matrices must not count as made questions");
assert.match(questionCountMigration,/mine\.scored_questions >= 10 and peer_summary\.peer_count >= 10/,"Percentiles must require a minimum number of scored first attempts and peers");



assert.match(migration,/user_id uuid primary key references auth\.users\(id\) on delete cascade/);
assert.match(migration,/user_id uuid not null references auth\.users\(id\) on delete cascade/);
assert.match(migration,/self_score between 0 and 100/);
assert.match(migration,/jsonb_typeof\(answer\) = 'object'/,"Progress answers must be JSON objects");
assert.match(migration,/octet_length\(answer::text\) <= 16384/,"Stored answer payload must be size-limited");
assert.match(migration,/char_length\(question_id\) between 1 and 180/);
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
assert.match(migration,/create table if not exists bioscope_private\.learner_login_attempts/);
assert.match(migration,/create index if not exists learner_login_attempts_hash_created_idx/);
assert.match(migration,/create or replace function public\.consume_bioscope_learner_login_slot/);
assert.match(migration,/create or replace function public\.clear_bioscope_learner_login_slots/);
assert.match(migration,/v_count >= 10 then/,"Learner code/PIN login must be limited to ten attempts per IP-and-code pair in fifteen minutes");
assert.match(migration,/interval '15 minutes'/);
assert.match(migration,/grant execute on function public\.consume_bioscope_learner_login_slot\(text\) to service_role/);
assert.match(migration,/grant execute on function public\.clear_bioscope_learner_login_slots\(text\) to service_role/);
assert.match(migration,/revoke all on function public\.consume_bioscope_learner_login_slot\(text\) from public, anon, authenticated/);
assert.match(migration,/revoke all on function public\.clear_bioscope_learner_login_slots\(text\) from public, anon, authenticated/);

assert.match(migration,/create index if not exists learner_signup_attempts_created_at_idx\s+on bioscope_private\.learner_signup_attempts\(created_at\)/,"Expired signup-attempt cleanup should have a timestamp index to avoid scanning the full table on every signup");
assert.match(migration,/if v_count >= 100 then/);
assert.doesNotMatch(migration,/grant .* to anon/i);

assert.equal(activeConfig.functions?.["bioscope-learner-accounts"]?.verify_jwt, false, "Active config.jsonc must let provisioning reach its own origin, content-type and rate-limit checks before creating Auth users");
assert.equal(activeConfig.functions?.["bioscope-delete-learner-account"]?.verify_jwt, false, "Active config.jsonc must let browser OPTIONS preflight reach the handler, which validates the Bearer JWT itself");
assert.equal(activeConfig.functions?.["bioscope-learner-login"]?.verify_jwt, false, "The login function must validate its own origin, input and rate limit before issuing a Supabase session");
assert.match(edge,/SUPABASE_SECRET_KEYS/,"Provisioning must use Supabase's named secret API key in hosted Edge Functions");
assert.match(edge,/SUPABASE_SERVICE_ROLE_KEY/,"The legacy service_role key may be a local CLI fallback only");
assert.match(edge,/HOSTED_EDGE_RUNTIME/,"Hosted provisioning must distinguish platform runtime from local legacy fallback");
assert.match(edge,/auth\.admin\.createUser/);
assert.match(edge,/const \{ error: cleanupError \} = await ADMIN\.auth\.admin\.deleteUser\(createdUser\.id\)/,"Failed profile insertion must check whether Auth-user rollback succeeded");
assert.match(edge,/if \(cleanupError\)/,"A failed rollback must be surfaced rather than silently ignored");
assert.match(edge,/Learner provisioning rollback failed/,"Rollback failure must be logged for operator investigation");
assert.match(edge,/profileError: profileError\.message/,"Provisioning rollback logs must retain the profile insert failure cause");
assert.match(edge,/cleanupError: cleanupError\.message/,"Provisioning rollback logs must retain the Auth cleanup failure cause");
assert.doesNotMatch(edge,/console\.error\([^\n]*pin/i,"Server logs must not include learner PINs");
assert.match(edge,/tijdelijke account kon niet automatisch worden opgeruimd/,"Rollback failure must return a safe actionable error without exposing backend details");
assert.match(edge,/email_confirm: true/);
// Exact source assertion below avoids regex escaping ambiguity for optional chaining.
assert.match(edge,/user already registered\\|email already exists/i);
assert.ok(edge.includes('const duplicateEmail = error?.code === "email_exists" || /user already registered|email already exists/i.test(String(error?.message || ""));'),"Only explicit duplicate-email Auth errors may trigger learner-code collision retries");
assert.match(edge,/consume_bioscope_learner_signup_slot/);
assert.match(loginEdge,/consume_bioscope_learner_login_slot/);
assert.match(loginEdge,/clear_bioscope_learner_login_slots/);
assert.match(loginEdge,/AUTH\.auth\.getUser\(authData\.access_token\)/,"The login endpoint must validate the user behind the Auth-issued access token");
assert.match(loginEdge,/bioscope_account_type !== "learner"/,"The login endpoint must reject non-learner Auth accounts before returning session tokens");
assert.match(loginEdge,/\["admin", "teacher"\]\.includes/,"The login endpoint must reject teacher and admin role accounts before returning session tokens");
assert.match(loginEdge,/\.eq\("user_id", user\.id\)/,"The login endpoint must require a provisioned learner profile belonging to the authenticated user");
assert.match(loginEdge,/if \(profileError\)/,"A profile lookup failure must fail closed instead of returning an Auth session");

assert.match(loginEdge,/cf-connecting-ip/);
assert.match(loginEdge,/getDefaultApiKey\("SUPABASE_SECRET_KEYS"/,"The login proxy must use Supabase's named secret API key environment");
assert.match(loginEdge,/getDefaultApiKey\("SUPABASE_PUBLISHABLE_KEYS"/,"The login proxy must use the named publishable key to validate Auth users");
assert.match(loginEdge,/"SUPABASE_SERVICE_ROLE_KEY"/,"The legacy service_role key may be used only as a local CLI fallback");
assert.match(loginEdge,/"SUPABASE_ANON_KEY"/,"The legacy anon key may be used only as a local CLI fallback");
assert.match(loginEdge,/apikey: SECRET_API_KEY/,"The forwarded-IP Auth request must authenticate with a secret API key");
assert.match(loginEdge,/"Sb-Forwarded-For": ip/,"The upstream Auth password request must forward the trusted end-user IP for Auth rate limiting");
assert.match(loginEdge,/HOSTED_EDGE_RUNTIME &&\s*\(/,"Hosted login must fail closed unless both new API keys are available");
assert.match(loginEdge,/headers: SECRET_API_KEY\.startsWith\("sb_secret_"\)\s*\?/,"Hosted password login must use the new secret API key without a Bearer key header");
assert.match(loginEdge,/apikey: PUBLISHABLE_API_KEY/,"Local compatibility fallback must use the publishable/anon key");
const secretHeaderStart=loginEdge.indexOf("headers: SECRET_API_KEY");
const secretHeaderEnd=loginEdge.indexOf("\n        : {",secretHeaderStart);
const secretAuthHeaderBlock=loginEdge.slice(secretHeaderStart,secretHeaderEnd);
assert.ok(secretHeaderEnd>secretHeaderStart&&secretAuthHeaderBlock.includes("Sb-Forwarded-For")&&!secretAuthHeaderBlock.includes("Authorization"),"The hosted secret API key branch must send only apikey plus the trusted forwarded IP, never a JWT bearer token");

assert.doesNotMatch(loginEdge,/x-forwarded-for/);
assert.match(loginEdge,/crypto\.subtle\.sign\("HMAC"/,"Login rate-limit keys must be keyed hashes rather than stored codes or IP addresses");
assert.match(loginEdge,/auth\/v1\/token\?grant_type=password/,"The throttling endpoint must proxy password authentication to Supabase Auth");
assert.match(loginEdge,/cache-control": "no-store"/,"Session-bearing login responses must not be cached");
assert.doesNotMatch(loginEdge,/console\.(log|error).*pin/i,"Login server logs must not include PIN data");

assert.match(edge,/req\.headers\.get\("cf-connecting-ip"\)/);
assert.doesNotMatch(edge,/req\.headers\.get\("x-forwarded-for"\)/);
assert.match(edge,/const PRODUCTION_ORIGINS = new Set\(\[/,"Learner signup must have a dedicated production Origin allowlist");
assert.match(edge,/!HOSTED_EDGE_RUNTIME && LOCAL_DEVELOPMENT_ORIGINS\.has\(origin\)/,"Learner signup must allow localhost only outside the hosted runtime");
assert.match(edge,/if \(!isAllowedOrigin\(origin\)\)/,"Learner signup must reject unapproved origins before provisioning");
assert.match(edge,/async function readJsonBody\(req: Request\)/,"Learner signup must parse a bounded JSON stream");
assert.match(edge,/MAX_REQUEST_BODY_BYTES = 8 \* 1024/,"Learner signup JSON must be capped at 8 KiB");
assert.match(edge,/RequestBodyError\(415,/,"Learner signup must reject non-JSON content types");
assert.match(edge,/error\.status, origin/,"Request parsing errors must retain their safe HTTP status");
assert.match(edge,/function isWeakPin\(pin: string\)/);
assert.match(edge,/isWeakPin\(pin\)/);
const weakPinSource=edge.match(/function isWeakPin\(pin: string\) \{[\s\S]*?\n\}/)?.[0];
assert.ok(weakPinSource,"Weak PIN checker source must exist");
const isWeakPin=new Function("return ("+weakPinSource.replace("function isWeakPin(pin: string)","function isWeakPin(pin)")+")")();
assert.equal(isWeakPin("11111111"),true);
assert.equal(isWeakPin("12345678"),true);
assert.equal(isWeakPin("87654321"),true);
assert.equal(isWeakPin("12121212"),true);
assert.equal(isWeakPin("49381726"),false);
assert.match(edge,/const ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"/);
assert.match(edge,/new Uint8Array\(10\)/);
assert.match(edge,/crypto\.getRandomValues\(bytes\)/);
assert.match(edge,/\^\\d\{8,12\}\$/);
assert.match(edge,/learner_code: code/);
assert.doesNotMatch(edge,/SERVICE_ROLE_KEY.{0,30}json\(/s);
assert.match(deleteEdge,/auth\.admin\.deleteUser/);
assert.ok(deleteEdge.includes('const accessToken = authorization.replace(/^Bearer\\s+/i, "");'), "Delete handler must extract the token from the checked Bearer header");
assert.match(deleteEdge,/auth\.getUser\(accessToken\)/, "Delete handler must explicitly validate the supplied JWT against Supabase Auth rather than relying on implicit client session state");
assert.ok(deleteEdge.indexOf('if (req.method === "OPTIONS")') < deleteEdge.indexOf('const authorization = req.headers.get("authorization")'), "CORS preflight must return before requiring a Bearer token");
assert.match(deleteEdge,/app_metadata\?\.bioscope_account_type !== "learner"/);
assert.match(edge,/app_metadata: \{ bioscope_account_type: "learner" \}/);
assert.match(deleteEdge,/getDefaultApiKey\("SUPABASE_SECRET_KEYS"/,"Deletion must use the named secret API key in hosted Edge Functions");
assert.match(deleteEdge,/getDefaultApiKey\("SUPABASE_PUBLISHABLE_KEYS"/,"Deletion must validate the user JWT with the named publishable API key");
assert.match(deleteEdge,/"SUPABASE_SERVICE_ROLE_KEY"/,"Legacy service_role fallback must be local-only");
assert.match(deleteEdge,/"SUPABASE_ANON_KEY"/,"Legacy anon fallback must be local-only");
assert.match(deleteEdge,/HOSTED_EDGE_RUNTIME/,"Hosted deletion must fail closed rather than use legacy API keys");
assert.doesNotMatch(deleteEdge,/SERVICE_KEY.{0,50}json\(/s);


assert.match(html,/if\(error\)\{learnerStatus\(pendingStored\?"Je voortgang is lokaal bewaard en wordt later opnieuw gesynchroniseerd\.":"Online opslaan is mislukt en de lokale opslag is niet beschikbaar\.[^"]*",true\);return false;\}/,"Failed cloud upserts must report whether local pending data was actually stored and explain the retry limitation");
assert.match(html,/const synced=await persistLearnerQuestion\(id\);if\(!isSameSession\(\)\)return;if\(synced!==true\)pendingSyncFailed=true/,"Restore must track pending sync failures instead of reporting success unconditionally");
assert.match(html,/pendingSyncFailed\?"Je voortgang is lokaal bewaard, maar een deel kon nog niet worden gesynchroniseerd\./,"Restore status must distinguish complete sync from retained local-only progress");


assert.match(html,/if\(!learnerSession\|\|learnerUserId!==targetUserId\)return false/,"A serialized pending write must re-check its captured account before sending the upsert");
assert.match(html,/if\(!learnerSession\|\|learnerUserId!==targetUserId\)return false;if\(error\)/,"A late upsert response must not update UI or pending state after account switch");


assert.match(html,/const mergeUserId=learnerUserId/,"Guest-progress merge must capture the learner account that started it");
assert.match(html,/if\(!learnerSession\|\|learnerUserId!==mergeUserId\)return false/,"Guest merge must stop after an account switch, including after each async sync");
assert.match(html,/const synced=await persistLearnerQuestion\(id\);if\(!learnerSession\|\|learnerUserId!==mergeUserId\)return false;if\(synced!==true\)syncFailed=true/,"Guest merge must track failed cloud writes while retaining locally merged progress");
assert.match(html,/return !syncFailed/,"Guest merge must report partial cloud sync instead of unconditional success");
assert.match(html,/if\(!merged\)learnerStatus\("Je gastvoortgang is overgenomen en lokaal bewaard, maar een deel kon nog niet online worden gesynchroniseerd\./,"Login after guest import must clearly report local-only pending progress");


const loginHandler=html.slice(html.indexOf('$("loginLearnerForm").addEventListener'),html.indexOf('$("signOutLearner").addEventListener'));
assert.doesNotMatch(loginHandler,/learnerStatus\("Je voortgang wordt opgehaald\."\)/,"Login handler must not overwrite the final sync status set by profile activation/restore");


assert.match(migration,/alter table public\.bioscope_learner_profiles enable row level security/,"Learner profiles must have RLS enabled");
assert.match(migration,/alter table public\.bioscope_learner_progress enable row level security/,"Learner progress must have RLS enabled");
assert.match(migration,/revoke all on public\.bioscope_learner_profiles, public\.bioscope_learner_progress from public, anon/,"Anonymous/public access to learner tables must be revoked");
assert.match(migration,/revoke insert, update, delete on public\.bioscope_learner_profiles from authenticated/,"Clients must not be able to create or alter their own profile records");
assert.match(migration,/user_id = \(select auth\.uid\(\)\)/,"RLS must scope access to the authenticated user ID");
assert.match(migration,/exists \(select 1 from public\.bioscope_learner_profiles p where p\.user_id = \(select auth\.uid\(\)\)\)/,"Progress access must require a provisioned learner profile");
assert.match(migration,/coalesce\(\(\(select auth\.jwt\(\)\)->>'is_anonymous'\)::boolean, true\) = false/,"RLS must deny anonymous Auth sessions");
assert.match(migration,/->'app_metadata'->>'role',''\) not in \('admin','teacher'\)/,"RLS must deny admin and teacher role accounts");
assert.match(migration,/with check \([\s\S]*user_id = \(select auth\.uid\(\)\)/,"Progress inserts and updates must enforce ownership, not only reads");
assert.match(migration,/revoke all on function public\.consume_bioscope_learner_signup_slot\(text\) from public, anon, authenticated/,"Signup rate-limit RPC must not be callable by browser roles");
assert.match(migration,/grant execute on function public\.consume_bioscope_learner_signup_slot\(text\) to service_role/,"Signup rate-limit RPC must be service-role-only");
assert.match(migration,/pg_advisory_xact_lock/,"Concurrent signup-limit checks must be serialized to avoid race-based limit bypass");
assert.match(migration,/v_count >= 100/,"Signup endpoint must enforce the configured hourly cap in the database");


const signInSource=html.slice(html.indexOf("async function signInLearner"),html.indexOf('$("showCreateLearner").addEventListener'));
assert.match(signInSource,/functions\.invoke\("bioscope-learner-login",\{body:\{code,pin\}\}\)/,"Learner login must go through the server-side throttling function");
assert.match(signInSource,/auth\.setSession\(\{access_token:data\.access_token,refresh_token:data\.refresh_token\}\)/,"The learner UI must persist the session issued by the throttled login function");
assert.doesNotMatch(signInSource,/signInWithPassword/,"Learner login must not bypass the server-side attempt limiter");
assert.match(signInSource,/if\(error\)\{const status=Number\(error\.context\?\.status\|\|0\);if\(status===429\)throw new Error\("Te veel aanmeldpogingen vanaf deze verbinding voor deze leerlingcode\. Probeer over 15 minuten opnieuw\."\);if\(status>=500\)throw new Error\("Inloggen is tijdelijk niet beschikbaar\. Probeer het later opnieuw\."\);throw new Error\("Leerlingcode of pincode is niet juist\."\);\}/,"The learner UI must distinguish incorrect credentials, throttling and temporary server/Auth failures");
assert.match(loginEdge,/const rateLimited = authResponse\.status === 429/,"An upstream Auth rate limit must not be reported as an incorrect learner PIN");
assert.match(loginEdge,/authResponse\.status >= 500/,"Upstream Auth service errors must be reported as temporary availability errors rather than incorrect learner credentials");
assert.match(loginEdge,/temporarilyUnavailable \? 503 : 401/,"Upstream Auth throttling and server failures must not be mistaken for an incorrect PIN");

assert.match(signInSource,/!data\?\.access_token\|\|!data\?\.refresh_token/,"Login must reject responses without a complete token pair");
assert.doesNotMatch(signInSource,/error\.message/,"Raw Auth error details must not be shown for learner login failures");



assert.match(signInSource,/const signedInUserId=learnerUserId/,"Guest merge after login must capture the authenticated learner ID for session isolation");
assert.match(signInSource,/learnerUserId!==signedInUserId/,"Guest merge completion must not use an undefined or stale user variable when validating the active session");
assert.doesNotMatch(signInSource,/learnerUserId!==user\.id/,"Sign-in flow must not reference the out-of-scope user variable after activation");


assert.match(deleteEdge,/\.eq\("user_id", user\.id\)/,"Deletion must look up the profile belonging to the JWT-authenticated user");
assert.match(deleteEdge,/ADMIN\.auth\.admin\.deleteUser\(user\.id\)/,"Deletion must target only the authenticated user resolved by Auth getUser");
assert.match(deleteEdge,/if \(userError \|\| !user\)/,"Deletion must reject invalid or expired bearer tokens before privileged actions");
assert.match(deleteEdge,/user\.is_anonymous \|\| user\.app_metadata\?\.bioscope_account_type !== "learner"/,"Deletion must reject anonymous sessions and non-learner account types");
assert.match(deleteEdge,/\["admin", "teacher"\]\.includes/,"Deletion must reject admin and teacher accounts even if a learner marker is present");
assert.doesNotMatch(deleteEdge,/req\.json\(\)/,"Deletion must not accept a client-supplied user ID or target account payload");
assert.doesNotMatch(deleteEdge,/json\([^\n]*user\.id/,"Deletion responses must not disclose the authenticated user ID");

console.log("Learner profiles: UI, module syntax, RLS isolation and account provisioning checks passed.");

assert.match(html,/learnerActivationToken/,"Concurrent learner activation must track a generation token");
assert.match(html,/const activationToken=\+\+learnerActivationToken/,"Each profile activation must invalidate older pending activation checks");
assert.ok(html.indexOf("if(activationToken!==learnerActivationToken)return false")<html.indexOf("learnerSession=true;learnerUserId=user.id"),"Stale async profile checks must not overwrite the active learner session");
assert.match(html,/learnerAuthFlowBusy=false/,"Learner sign-in lock must always be released");
assert.match(html,/if\(learnerAuthFlowBusy\)throw new Error/,"Concurrent password sign-ins must be rejected instead of racing Auth session state");

assert.match(html,/const activationBefore=learnerActivationToken/,"Login must snapshot activation generation before validating the profile");
assert.match(html,/if\(learnerActivationToken===activationBefore\+1\)await supabase\.auth\.signOut\(\{scope:"local"\}\)/,"A stale activation must not locally sign out a newer account/session");

assert.match(deleteEdge,/const PRODUCTION_ORIGINS = new Set\(\[/,"Delete endpoint must use an explicit production Origin allowlist");
assert.match(deleteEdge,/!HOSTED_EDGE_RUNTIME && LOCAL_DEVELOPMENT_ORIGINS\.has\(origin\)/,"Delete endpoint must allow localhost only outside the hosted runtime");
assert.match(deleteEdge,/if \(!isAllowedOrigin\(origin\)\) return json\(\{ error:/,"Delete endpoint must reject unapproved browser origins before privileged processing");
assert.match(deleteEdge,/if \(req\.method !== "POST"\) return json\(\{ error: "Gebruik POST\." \}, 405, origin\)/,"Delete endpoint must reject non-POST requests");
assert.ok(deleteEdge.includes("if (!/^Bearer") && deleteEdge.includes("test(authorization))"),"Delete endpoint must require a syntactically valid Bearer token");
assert.match(deleteEdge,/"access-control-allow-methods": "POST, OPTIONS"/,"Delete endpoint CORS must expose only POST and preflight");
assert.match(deleteEdge,/"vary": "Origin"/,"Origin-specific CORS responses must vary by Origin");
assert.match(deleteEdge,/return json\(\{ deleted: true \}, 200, origin\)/,"Successful delete must return a minimal confirmation");


assert.ok(rateLimitRlsMigration.toLowerCase().includes("alter table bioscope_private.learner_signup_attempts enable row level security"),
  "The follow-up migration must enable RLS on the private signup-attempt table");
assert.ok(rateLimitRlsMigration.toLowerCase().includes("alter table bioscope_private.learner_login_attempts enable row level security"),
  "The follow-up migration must enable RLS on the private login-attempt table");
assert.ok(!rateLimitRlsMigration.toLowerCase().includes("create policy"),
  "No RLS policies should be created: the private rate-limit tables are backend-only");
assert.ok(rateLimitRlsMigration.toLowerCase().includes("no rls policies are intentional"),
  "The migration must explain why these tables deliberately have no client policies");
for (const required of ["relrowsecurity","pg_catalog.pg_policies","has_table_privilege","has_function_privilege","rolbypassrls"]) {
  assert.ok(rateLimitRlsCheck.includes(required), "The local RLS verification SQL must check " + required);
}
console.log("Learner private rate-limit tables: restrictive RLS and trusted backend access assertions are present.");

assert.match(aiAssistanceMigration,/add column if not exists independent boolean not null default true/i,"AI assistance must preserve an immutable independence marker on first attempts");
assert.match(aiAssistanceMigration,/pg_advisory_xact_lock[\s\S]*?hashtextextended/i,"AI use and the first attempt must be serialized for one learner/question");
assert.match(aiAssistanceMigration,/create table if not exists bioscope_private\.learner_ai_question_usage/i,"AI use metadata must be stored in a private table");
assert.match(aiAssistanceMigration,/revoke all on bioscope_private\.learner_ai_question_usage from public, anon, authenticated, service_role/i,"AI usage metadata must not be directly readable through client roles");
assert.match(aiAssistanceMigration,/create or replace function public\.record_bioscope_ai_assistance[\s\S]*?security invoker/i,"The public AI marker RPC must invoke a private security-definer routine");
assert.match(aiAssistanceMigration,/filter \(where attempts\.independent\)/i,"Only independently answered questions may contribute points to the performance index");
assert.doesNotMatch(aiAssistanceMigration,/pg_catalog\.coalesce/i,"COALESCE must not be schema-qualified in PostgreSQL");

assert.match(aiAssistanceMigration,/if \(auth\.jwt\(\)->>'role'\) is distinct from 'service_role'/i,
  "Only the trusted server-side Worker may write an AI-assistance marker");
assert.match(aiAssistanceMigration,/revoke all on function public\.record_bioscope_ai_assistance\(uuid, text\) from public, anon, authenticated, service_role/i,
  "Learner and anonymous clients must not call the AI-assistance marker RPC");
assert.match(aiAssistanceMigration,/if \(auth\.jwt\(\)->>'role'\) is distinct from 'service_role'/i,
  "Only the trusted server-side Worker may write an AI-assistance marker");
assert.match(aiAssistanceMigration,/revoke all on function public\.record_bioscope_ai_assistance\(uuid, text\) from public, anon, authenticated, service_role/i,
  "Learner and anonymous clients must not call the AI-assistance marker RPC");
assert.match(aiAssistanceMigration,/grant execute on function public\.record_bioscope_ai_assistance\(uuid, text\) to service_role/i,
  "The AI-assistance marker RPC must be restricted to the service role");
