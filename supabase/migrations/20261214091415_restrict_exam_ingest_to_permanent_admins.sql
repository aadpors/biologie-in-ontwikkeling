-- Versterk exam-invoerpolicies: onderscheid permanente accounts van anonymous Auth-users.
-- Anonymous Auth-users krijgen de Postgres-rol authenticated; controleer daarom
-- expliciet de is_anonymous-JWT-claim naast de server-beheerde adminrol.
-- De claim en app_metadata worden per statement als initPlan gelezen.

begin;

drop policy if exists "BioScope admins manage exam jobs" on public.exam_ingest_jobs;
create policy "BioScope admins manage exam jobs"
on public.exam_ingest_jobs
for all to authenticated
using (
  ((select auth.jwt()) ->> 'is_anonymous')::boolean is false
  and ((select auth.jwt()) -> 'app_metadata' ->> 'role') = 'admin'
)
with check (
  ((select auth.jwt()) ->> 'is_anonymous')::boolean is false
  and ((select auth.jwt()) -> 'app_metadata' ->> 'role') = 'admin'
);

drop policy if exists "BioScope admins read exam events" on public.exam_ingest_events;
create policy "BioScope admins read exam events"
on public.exam_ingest_events
for select to authenticated
using (
  ((select auth.jwt()) ->> 'is_anonymous')::boolean is false
  and ((select auth.jwt()) -> 'app_metadata' ->> 'role') = 'admin'
);

drop policy if exists "BioScope admins upload exam inbox" on storage.objects;
create policy "BioScope admins upload exam inbox"
on storage.objects
for insert to authenticated
with check (
  bucket_id = 'exam-inbox'
  and ((select auth.jwt()) ->> 'is_anonymous')::boolean is false
  and ((select auth.jwt()) -> 'app_metadata' ->> 'role') = 'admin'
);

drop policy if exists "BioScope admins read exam inbox" on storage.objects;
create policy "BioScope admins read exam inbox"
on storage.objects
for select to authenticated
using (
  bucket_id = 'exam-inbox'
  and ((select auth.jwt()) ->> 'is_anonymous')::boolean is false
  and ((select auth.jwt()) -> 'app_metadata' ->> 'role') = 'admin'
);

drop policy if exists "BioScope admins update exam inbox" on storage.objects;
create policy "BioScope admins update exam inbox"
on storage.objects
for update to authenticated
using (
  bucket_id = 'exam-inbox'
  and ((select auth.jwt()) ->> 'is_anonymous')::boolean is false
  and ((select auth.jwt()) -> 'app_metadata' ->> 'role') = 'admin'
)
with check (
  bucket_id = 'exam-inbox'
  and ((select auth.jwt()) ->> 'is_anonymous')::boolean is false
  and ((select auth.jwt()) -> 'app_metadata' ->> 'role') = 'admin'
);

drop policy if exists "BioScope admins delete exam inbox" on storage.objects;
create policy "BioScope admins delete exam inbox"
on storage.objects
for delete to authenticated
using (
  bucket_id = 'exam-inbox'
  and ((select auth.jwt()) ->> 'is_anonymous')::boolean is false
  and ((select auth.jwt()) -> 'app_metadata' ->> 'role') = 'admin'
);

commit;
