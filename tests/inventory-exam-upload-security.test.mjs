import assert from "node:assert/strict";
import fs from "node:fs";
import test from "node:test";

const source = fs.readFileSync(
  "supabase/functions/inventory-exam-upload/index.ts",
  "utf8"
);
const bucketMigration = fs.readFileSync(
  "supabase/migrations/20270101230000_restrict_exam_inbox_uploads.sql",
  "utf8"
);
const permissionsMigration = fs.readFileSync(
  "supabase/migrations/20261214072635_secure_exam_ingest_admin_only.sql",
  "utf8"
);
const permanentAdminMigration = fs.readFileSync(
  "supabase/migrations/20261214091415_restrict_exam_ingest_to_permanent_admins.sql",
  "utf8"
);

test("inventory endpoint has exact production origins and isolates local development", () => {
  assert.match(source, /const PRODUCTION_ORIGINS = new Set\(\[/);
  assert.match(source, /"https:\/\/bioscope\.edu\.eu\.org"/);
  assert.match(source, /"https:\/\/aadpors\.github\.io"/);
  assert.match(source, /!HOSTED_EDGE_RUNTIME && LOCAL_DEVELOPMENT_ORIGINS\.has\(origin\)/);
  assert.doesNotMatch(source, /access-control-allow-origin": "\*"/i);
  assert.match(source, /if \(!isAllowedOrigin\(origin\)\)/);
});

test("inventory endpoint limits and validates request bodies", () => {
  assert.match(source, /MAX_REQUEST_BODY_BYTES = 8 \* 1024/);
  assert.ok(source.includes("application" + String.fromCharCode(92) + "/json"));
  assert.match(source, /req\.body\.getReader\(\)/);
  assert.match(source, /total > MAX_REQUEST_BODY_BYTES/);
  assert.match(source, /job_id ontbreekt|Een geldige job_id ontbreekt/);
  assert.match(source, /\[0-9a-f\]\{8\}-\[0-9a-f\]\{4\}/i);
});

test("inventory endpoint restricts processing to permanent admins", () => {
  assert.match(source, /auth\.getUser\(token\)/);
  assert.match(source, /userData\.user\.is_anonymous === true/);
  assert.match(source, /app_metadata\?\.role !== "admin"/);
});

test("inventory endpoint rejects ZIP archives until bounded streaming extraction exists", () => {
  assert.match(source, /lowerFilename\.endsWith\("\.zip"\)/);
  assert.match(source, /ZIP-inventarisatie is tijdelijk uitgeschakeld/);
  assert.doesNotMatch(source, /unzipSync|MAX_UNZIPPED|npm:fflate/);
});

test("PDF processing is bounded below the hosted Edge Function worker memory ceiling", () => {
  assert.match(source, /MAX_UPLOAD_BYTES = 16 \* 1024 \* 1024/);
  assert.match(source, /MAX_PDF_PAGES = 250/);
  assert.match(source, /MAX_PDF_TEXT_CHARACTERS = 2_000_000/);
  assert.match(source, /source\.size > MAX_UPLOAD_BYTES/);
});

test("database claim is atomic and excludes concurrent processing jobs", () => {
  assert.match(source, /\.in\("status", \["uploaded", "failed"\]\)/);
  assert.match(source, /\.select\("id"\)\s*\.maybeSingle\(\)/);
  assert.match(source, /if \(!claim\) return json\(/);
  assert.match(source, /\.eq\("status", "processing"\)/);
});

test("endpoint responses are not cached and internal failures are not returned", () => {
  assert.match(source, /"cache-control": "no-store"/);
  assert.match(source, /"x-content-type-options": "nosniff"/);
  assert.match(source, /"referrer-policy": "no-referrer"/);
  assert.match(source, /De inventarisatie is mislukt\. Controleer het PDF-bestand en probeer opnieuw\./);
  assert.match(source, /claimed && jobId && admin/);
});

test("inventory function uses the pinned Supabase JavaScript client", () => {
  assert.match(source, /npm:@supabase\/supabase-js@2\.121\.0/);
  assert.doesNotMatch(source, /supabase-js@2\.49\.1/);
});

test("exam inbox bucket is private and limited to PDF plus JSON with a 16 MiB ceiling", () => {
  assert.match(bucketMigration, /public = false/);
  assert.match(bucketMigration, /file_size_limit = 16777216/);
  assert.match(bucketMigration, /array\['application\/pdf', 'application\/json'\]/);
  assert.doesNotMatch(bucketMigration, /application\/zip|application\/x-zip-compressed|application\/octet-stream/);
});

test("exam ingest migrations revoke temporary anonymous permissions", () => {
  assert.ok(permissionsMigration.includes("revoke all on table public.exam_ingest_jobs from public, anon"));
  assert.ok(permissionsMigration.includes("revoke all on table public.exam_ingest_events from public, anon"));
  assert.match(permissionsMigration, /drop policy if exists "Temporary hidden-admin/i);
  assert.ok(permissionsMigration.includes("grant select, insert, update on table public.exam_ingest_jobs to authenticated"));
  assert.ok(permissionsMigration.includes("grant select on table public.exam_ingest_events to authenticated"));
});

test("exam ingest RLS excludes anonymous Auth sessions from jobs, events and storage", () => {
  assert.ok((permanentAdminMigration.match(/is_anonymous/g) || []).length >= 10);
  assert.ok((permanentAdminMigration.match(/role\x27\) = \x27admin\x27/g) || []).length >= 5);
  assert.match(permanentAdminMigration, /bucket_id = 'exam-inbox'/);
  assert.doesNotMatch(permanentAdminMigration, /to anon/i);
});
