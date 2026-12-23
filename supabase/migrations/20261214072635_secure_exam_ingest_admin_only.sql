begin;

drop policy if exists "Temporary anonymous-session access to exam jobs" on public.exam_ingest_jobs;
drop policy if exists "Temporary hidden-admin access to exam jobs" on public.exam_ingest_jobs;
drop policy if exists "Temporary anonymous-session access to exam events" on public.exam_ingest_events;
drop policy if exists "Temporary hidden-admin access to exam events" on public.exam_ingest_events;

drop policy if exists "Temporary anonymous-session upload to exam inbox" on storage.objects;
drop policy if exists "Temporary anonymous-session read exam inbox" on storage.objects;
drop policy if exists "Temporary anonymous-session update exam inbox" on storage.objects;
drop policy if exists "Temporary anonymous-session delete exam inbox" on storage.objects;
drop policy if exists "Temporary hidden-admin upload to exam inbox" on storage.objects;
drop policy if exists "Temporary hidden-admin read exam inbox" on storage.objects;
drop policy if exists "Temporary hidden-admin update exam inbox" on storage.objects;
drop policy if exists "Temporary hidden-admin delete exam inbox" on storage.objects;

revoke all on table public.exam_ingest_jobs from public, anon;
revoke all on table public.exam_ingest_events from public, anon;
grant select, insert, update on table public.exam_ingest_jobs to authenticated;
grant select on table public.exam_ingest_events to authenticated;

create policy "BioScope admins manage exam jobs"
on public.exam_ingest_jobs
for all to authenticated
using ((select auth.jwt() -> 'app_metadata' ->> 'role') = 'admin')
with check ((select auth.jwt() -> 'app_metadata' ->> 'role') = 'admin');

create policy "BioScope admins read exam events"
on public.exam_ingest_events
for select to authenticated
using ((select auth.jwt() -> 'app_metadata' ->> 'role') = 'admin');

create policy "BioScope admins upload exam inbox"
on storage.objects
for insert to authenticated
with check (bucket_id = 'exam-inbox' and (select auth.jwt() -> 'app_metadata' ->> 'role') = 'admin');

create policy "BioScope admins read exam inbox"
on storage.objects
for select to authenticated
using (bucket_id = 'exam-inbox' and (select auth.jwt() -> 'app_metadata' ->> 'role') = 'admin');

create policy "BioScope admins update exam inbox"
on storage.objects
for update to authenticated
using (bucket_id = 'exam-inbox' and (select auth.jwt() -> 'app_metadata' ->> 'role') = 'admin')
with check (bucket_id = 'exam-inbox' and (select auth.jwt() -> 'app_metadata' ->> 'role') = 'admin');

create policy "BioScope admins delete exam inbox"
on storage.objects
for delete to authenticated
using (bucket_id = 'exam-inbox' and (select auth.jwt() -> 'app_metadata' ->> 'role') = 'admin');

commit;
