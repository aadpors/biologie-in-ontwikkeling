
-- RLS authorization test: a teacher account cannot read or update reports,
-- while a permanent non-anonymous admin can. This runs only in local disposable CI.
-- Disposable test identities for Authenticator Assurance Level policies.
insert into auth.users (id,aud,role,email,raw_app_meta_data,raw_user_meta_data)
values
 ('11111111-1111-4111-8111-111111111111','authenticated','authenticated','problem-report-admin@example.test','{"role":"admin"}'::jsonb,'{}'::jsonb),
 ('44444444-4444-4444-8444-444444444444','authenticated','authenticated','problem-report-admin-no-factor@example.test','{"role":"admin"}'::jsonb,'{}'::jsonb)
on conflict (id) do nothing;

insert into auth.mfa_factors (id,user_id,factor_type,status,created_at,updated_at)
values (
 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
 '11111111-1111-4111-8111-111111111111',
 'totp','verified',now(),now()
)
on conflict (id) do nothing;

insert into public.bioscope_problem_reports (
  id,category,description,page_key,page_path,page_title,report_origin
) values (
  '00000000-0000-4000-8000-000000000224',
  'technical_issue','Local RLS authorization fixture','practice',
  '/examenoefenen.html','BioScope test','page'
);

do $anon_report_access$
begin
  if has_table_privilege('anon','public.bioscope_problem_reports','SELECT')
     or has_table_privilege('anon','public.bioscope_problem_reports','UPDATE') then
    raise exception 'anon must not have direct report table read or update privileges';
  end if;
end;
$anon_report_access$;

set role authenticated;
select set_config('request.jwt.claim.sub','33333333-3333-4333-8333-333333333333',false);
select set_config('request.jwt.claims','{"sub":"33333333-3333-4333-8333-333333333333","role":"authenticated","is_anonymous":false,"app_metadata":{"role":"teacher"}}',false);
do $teacher_report_access$
declare
  v_count integer;
  v_rows integer;
begin
  select count(*) into v_count from public.bioscope_problem_reports;
  if v_count <> 0 then
    raise exception 'A teacher without admin role unexpectedly read problem reports';
  end if;
  update public.bioscope_problem_reports
  set status='resolved'
  where id='00000000-0000-4000-8000-000000000224';
  get diagnostics v_rows = row_count;
  if v_rows <> 0 then
    raise exception 'A teacher without admin role unexpectedly updated a problem report';
  end if;
end;
$teacher_report_access$;
reset role;

set role authenticated;
select set_config('request.jwt.claim.sub','44444444-4444-4444-8444-444444444444',false);
select set_config('request.jwt.claims','{"sub":"44444444-4444-4444-8444-444444444444","role":"authenticated","is_anonymous":false,"aal":"aal2","app_metadata":{"role":"admin"}}',false);
do $admin_aal2_without_factor$
declare
  v_count integer;
  v_rows integer;
begin
  select count(*) into v_count from public.bioscope_problem_reports
  where id='00000000-0000-4000-8000-000000000224';
  if v_count <> 0 then
    raise exception 'An admin without an active verified factor must not read reports, even with a stale AAL2 claim';
  end if;
  if bioscope_private.current_user_has_verified_mfa_factor() then
    raise exception 'The current admin has no verified MFA factor but the private check returned true';
  end if;
  update public.bioscope_problem_reports
  set status='resolved'
  where id='00000000-0000-4000-8000-000000000224';
  get diagnostics v_rows = row_count;
  if v_rows <> 0 then
    raise exception 'An admin without an active verified factor must not update reports';
  end if;
end;
$admin_aal2_without_factor$;
reset role;

set role authenticated;
select set_config('request.jwt.claim.sub','11111111-1111-4111-8111-111111111111',false);
select set_config('request.jwt.claims','{"sub":"11111111-1111-4111-8111-111111111111","role":"authenticated","is_anonymous":false,"aal":"aal1","app_metadata":{"role":"admin"}}',false);
do $admin_aal1_report_access$
declare
  v_count integer;
  v_rows integer;
begin
  select count(*) into v_count from public.bioscope_problem_reports
  where id='00000000-0000-4000-8000-000000000224';
  if v_count <> 0 then
    raise exception 'An admin at AAL1 must not read problem reports';
  end if;
  if not bioscope_private.current_user_has_verified_mfa_factor() then
    raise exception 'The verified factor fixture must be visible to the private check';
  end if;
  update public.bioscope_problem_reports
  set status='resolved'
  where id='00000000-0000-4000-8000-000000000224';
  get diagnostics v_rows = row_count;
  if v_rows <> 0 then
    raise exception 'An admin at AAL1 must not update problem reports';
  end if;
end;
$admin_aal1_report_access$;
reset role;

set role authenticated;
select set_config('request.jwt.claim.sub','11111111-1111-4111-8111-111111111111',false);
select set_config('request.jwt.claims','{"sub":"11111111-1111-4111-8111-111111111111","role":"authenticated","is_anonymous":false,"aal":"aal2","app_metadata":{"role":"admin"}}',false);
do $admin_report_access$
declare
  v_count integer;
  v_rows integer;
  v_description text;
begin
  select count(*) into v_count from public.bioscope_problem_reports
  where id='00000000-0000-4000-8000-000000000224';
  if v_count <> 1 then
    raise exception 'A permanent non-anonymous admin must be able to read a problem report';
  end if;
  if not bioscope_private.current_user_has_verified_mfa_factor() then
    raise exception 'AAL2 admin must have an active verified factor';
  end if;
  update public.bioscope_problem_reports
  set status='resolved',admin_note='RLS-test bevestigd',resolved_at=now(),updated_at=now()
  where id='00000000-0000-4000-8000-000000000224';
  get diagnostics v_rows = row_count;
  if v_rows <> 1 then
    raise exception 'A permanent non-anonymous admin must be able to update report workflow fields';
  end if;
  begin
    update public.bioscope_problem_reports
    set description='Tampering must not be possible'
    where id='00000000-0000-4000-8000-000000000224';
    raise exception 'An admin unexpectedly changed immutable report content';
  exception when insufficient_privilege then
    null;
  end;
  select description into v_description from public.bioscope_problem_reports
  where id='00000000-0000-4000-8000-000000000224';
  if v_description <> 'Local RLS authorization fixture' then
    raise exception 'Admin workflow permissions unexpectedly changed the report content';
  end if;
end;
$admin_report_access$;
reset role;

delete from public.bioscope_problem_reports
where id='00000000-0000-4000-8000-000000000224';
delete from auth.mfa_factors where id='aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa';
delete from auth.users where id in (
 '11111111-1111-4111-8111-111111111111',
 '44444444-4444-4444-8444-444444444444'
);

do $report_rate_limit_check$
declare
  v_reports regclass := 'public.bioscope_problem_reports'::regclass;
  v_attempts regclass := 'bioscope_private.problem_report_attempts'::regclass;
  v_token_claims regclass := 'bioscope_private.problem_report_token_claims'::regclass;
begin
  if not exists (
    select 1
    from pg_catalog.pg_proc p
    join pg_catalog.pg_namespace n on n.oid = p.pronamespace
    where n.nspname = 'bioscope_private'
      and p.proname = 'current_user_has_verified_mfa_factor'
      and p.prosecdef
      and pg_catalog.pg_get_userbyid(p.proowner) = 'postgres'
      and coalesce(array_to_string(p.proconfig, ','), '') like '%search_path=""%'
      and has_function_privilege('authenticated', p.oid, 'EXECUTE')
      and not has_function_privilege('anon', p.oid, 'EXECUTE')
  ) then
    raise exception 'Private MFA check must be postgres-owned, search_path-safe and callable only by authenticated users';
  end if;
  if has_table_privilege('authenticated','auth.mfa_factors','SELECT')
     or has_table_privilege('anon','auth.mfa_factors','SELECT') then
    raise exception 'Browser roles must not get direct read access to Authenticator factor records';
  end if;

  if not (select relrowsecurity from pg_catalog.pg_class where oid = v_reports) then
    raise exception 'Problem report table must have RLS enabled';
  end if;
  if has_table_privilege('anon', v_reports, 'INSERT') or has_table_privilege('authenticated', v_reports, 'INSERT') then
    raise exception 'Browser roles must not insert directly into problem reports';
  end if;
  if not has_column_privilege('service_role', v_reports, 'category', 'INSERT') then
    raise exception 'Service role must be able to insert reports through its granted input columns';
  end if;
  if not (select relrowsecurity from pg_catalog.pg_class where oid = v_attempts) then
    raise exception 'Rate-limit attempts table must have RLS enabled';
  end if;
  if has_table_privilege('anon', v_attempts, 'SELECT') or has_table_privilege('authenticated', v_attempts, 'SELECT') then
    raise exception 'Browser roles must not read rate-limit data';
  end if;
  if has_function_privilege('anon', 'public.reserve_bioscope_problem_report_slot(text)', 'EXECUTE')
    or has_function_privilege('authenticated', 'public.reserve_bioscope_problem_report_slot(text)', 'EXECUTE')
    or has_function_privilege('anon', 'public.claim_bioscope_problem_report_token(text)', 'EXECUTE')
    or has_function_privilege('authenticated', 'public.claim_bioscope_problem_report_token(text)', 'EXECUTE') then
    raise exception 'Browser roles must not execute report rate-limit or token-claim functions';
  end if;
  if not has_function_privilege('service_role', 'public.reserve_bioscope_problem_report_slot(text)', 'EXECUTE')
     or not has_function_privilege('service_role', 'public.claim_bioscope_problem_report_token(text)', 'EXECUTE') then
    raise exception 'Service role must execute both report protection functions';
  end if;
  if to_regprocedure('public.consume_bioscope_problem_report_slot(text)') is not null
     or to_regprocedure('public.consume_bioscope_problem_report_slot(text, text)') is not null then
    raise exception 'Obsolete combined rate-limit function must not remain';
  end if;
  if not (select relrowsecurity from pg_catalog.pg_class where oid = v_token_claims) then
    raise exception 'Turnstile token-claim table must have RLS enabled';
  end if;
  if has_table_privilege('anon', v_token_claims, 'SELECT')
     or has_table_privilege('authenticated', v_token_claims, 'SELECT') then
    raise exception 'Browser roles must not read token-claim hashes';
  end if;
  if not exists (
    select 1 from pg_catalog.pg_indexes
     where schemaname = 'bioscope_private'
       and tablename = 'problem_report_token_claims'
       and indexdef ilike '%unique%'
       and indexdef ilike '%token_hash%'
  ) then
    raise exception 'Turnstile token hashes must have a unique database constraint';
  end if;
  if exists (
    select 1
      from information_schema.columns
     where table_schema = 'bioscope_private'
       and table_name = 'problem_report_attempts'
       and column_name = 'token_hash'
  ) then
    raise exception 'IP rate-limit attempts must not store Turnstile token hashes';
  end if;
  if not exists (select 1 from pg_catalog.pg_extension where extname = 'pg_cron') then
    raise exception 'pg_cron must be enabled for independent rate-limit cleanup';
  end if;
  if not exists (
    select 1 from cron.job
     where jobname = 'bioscope-problem-report-attempt-cleanup'
       and schedule = '*/5 * * * *'
       and command ilike '%delete from bioscope_private.problem_report_attempts%'
       and command ilike '%interval ''24 hours''%'
  ) then
    raise exception 'The 24-hour IP attempt cleanup must run every five minutes';
  end if;
  if not exists (
    select 1 from cron.job
     where jobname = 'bioscope-problem-report-token-cleanup'
       and schedule = '*/5 * * * *'
       and command ilike '%delete from bioscope_private.problem_report_token_claims%'
       and command ilike '%interval ''10 minutes''%'
  ) then
    raise exception 'One-time Turnstile token hashes must be removed after ten minutes';
  end if;
  if not exists (
    select 1 from cron.job
     where jobname = 'bioscope-problem-report-report-retention'
       and schedule = '30 3 * * *'
       and command ilike '%delete from public.bioscope_problem_reports%'
       and command ilike '%interval ''180 days''%'
  ) then
    raise exception 'Problem reports must be removed after the proposed 180-day retention period';
  end if;
  if not exists (
    select 1 from cron.job
     where jobname = 'bioscope-problem-report-cron-history-cleanup'
       and schedule = '15 3 * * *'
       and command ilike '%delete from cron.job_run_details%'
       and command ilike '%using cron.job%'
       and command ilike '%scheduled.jobname in%'
       and command ilike '%bioscope-problem-report-report-retention%'
       and command ilike '%interval ''7 days''%'
  ) then
    raise exception 'Cron job history must be limited to seven days';
  end if;
end;
$report_rate_limit_check$;

-- Execute the exact cleanup commands registered in pg_cron against disposable
-- old/recent fixtures. This tests the job SQL itself, not just its schedule.
insert into bioscope_private.problem_report_attempts(ip_hash,created_at)
values
  (repeat('a',64), now() - interval '25 hours'),
  (repeat('b',64), now() - interval '23 hours');

insert into bioscope_private.problem_report_token_claims(token_hash,created_at)
values
  (repeat('c',64), now() - interval '11 minutes'),
  (repeat('d',64), now() - interval '5 minutes');

insert into public.bioscope_problem_reports (
  id,category,description,page_key,page_path,page_title,report_origin,status,created_at
) values
  ('00000000-0000-4000-8000-000000000230','technical_issue','Old open report cleanup fixture','practice','/examenoefenen.html','BioScope test','page','new',now() - interval '181 days'),
  ('00000000-0000-4000-8000-000000000231','technical_issue','Recent report retention fixture','practice','/examenoefenen.html','BioScope test','page','new',now() - interval '179 days');

select command from cron.job
 where jobname = 'bioscope-problem-report-attempt-cleanup';
\gexec

select command from cron.job
 where jobname = 'bioscope-problem-report-token-cleanup';
\gexec

select command from cron.job
 where jobname = 'bioscope-problem-report-report-retention';
\gexec

do $scheduled_cleanup_behavior$
begin
  if exists (
    select 1 from bioscope_private.problem_report_attempts
     where ip_hash = repeat('a',64)
  ) then
    raise exception 'The scheduled IP cleanup must remove attempt records older than 24 hours';
  end if;
  if not exists (
    select 1 from bioscope_private.problem_report_attempts
     where ip_hash = repeat('b',64)
  ) then
    raise exception 'The scheduled IP cleanup must preserve recent attempt records';
  end if;
  if exists (
    select 1 from bioscope_private.problem_report_token_claims
     where token_hash = repeat('c',64)
  ) then
    raise exception 'The scheduled token cleanup must remove claims older than ten minutes';
  end if;
  if not exists (
    select 1 from bioscope_private.problem_report_token_claims
     where token_hash = repeat('d',64)
  ) then
    raise exception 'The scheduled token cleanup must preserve recent token claims';
  end if;
  if exists (
    select 1 from public.bioscope_problem_reports
     where id = '00000000-0000-4000-8000-000000000230'
  ) then
    raise exception 'The report-retention job must remove old open reports';
  end if;
  if not exists (
    select 1 from public.bioscope_problem_reports
     where id = '00000000-0000-4000-8000-000000000231'
  ) then
    raise exception 'The report-retention job must preserve recent reports';
  end if;
end;
$scheduled_cleanup_behavior$;

delete from bioscope_private.problem_report_attempts
 where ip_hash in (repeat('a',64), repeat('b',64));
delete from bioscope_private.problem_report_token_claims
 where token_hash in (repeat('c',64), repeat('d',64));
delete from public.bioscope_problem_reports
 where id in (
   '00000000-0000-4000-8000-000000000230',
   '00000000-0000-4000-8000-000000000231'
 );
