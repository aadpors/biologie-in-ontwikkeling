-- Privacyvriendelijke, server-only spambeperking voor BioScope.
-- De pre-Siteverify limiter bewaart uitsluitend een HMAC-hash van het door
-- Cloudflare aangeleverde client-IP. Een geldige Siteverify-token wordt daarna
-- apart als SHA-256-hash geclaimd. Ruwe IP-adressen en ruwe tokens worden nooit
-- opgeslagen; de verwijderdrempels zijn 24 uur voor IP-attempts en 10 minuten voor tokenclaims.
-- Bij tijdige vijfminuten-cronuitvoering is de beoogde bewaartijd circa 24u5m en 15m;
-- cronuitval of -vertraging kan de feitelijke bewaartijd verlengen.

create table if not exists bioscope_private.problem_report_attempts (
  id bigint generated always as identity primary key,
  ip_hash text not null,
  created_at timestamptz not null default now()
);

-- Upgrade safety for a preview database that already applied the earlier
-- combined limiter migration.
drop index if exists bioscope_private.problem_report_attempts_token_hash_uidx;
alter table bioscope_private.problem_report_attempts
  add column if not exists ip_hash text;
alter table bioscope_private.problem_report_attempts
  add column if not exists created_at timestamptz not null default now();
alter table bioscope_private.problem_report_attempts
  drop column if exists token_hash;

create index if not exists problem_report_attempts_hash_created_idx
  on bioscope_private.problem_report_attempts(ip_hash, created_at desc);
create index if not exists problem_report_attempts_created_idx
  on bioscope_private.problem_report_attempts(created_at);

create table if not exists bioscope_private.problem_report_token_claims (
  token_hash text primary key check (length(token_hash) = 64 and token_hash ~ '^[0-9a-f]{64}$'),
  created_at timestamptz not null default now()
);
create index if not exists problem_report_token_claims_created_idx
  on bioscope_private.problem_report_token_claims(created_at);

alter table bioscope_private.problem_report_attempts enable row level security;
alter table bioscope_private.problem_report_token_claims enable row level security;
revoke all on bioscope_private.problem_report_attempts from public, anon, authenticated;
revoke all on bioscope_private.problem_report_token_claims from public, anon, authenticated;

drop function if exists public.consume_bioscope_problem_report_slot(text);
drop function if exists public.consume_bioscope_problem_report_slot(text, text);

create or replace function public.reserve_bioscope_problem_report_slot(p_ip_hash text)
returns text
language plpgsql
security definer
set search_path = ''
as $bioscope_problem_report_reserve$
declare
  v_recent_count integer;
  v_daily_count integer;
begin
  if p_ip_hash is null or length(p_ip_hash) <> 64 or p_ip_hash !~ '^[0-9a-f]{64}$' then
    return 'invalid';
  end if;

  perform pg_catalog.pg_advisory_xact_lock(
    pg_catalog.hashtextextended('ip:' || p_ip_hash, 0)
  );

  select count(*) into v_recent_count
    from bioscope_private.problem_report_attempts
   where ip_hash = p_ip_hash
     and created_at > pg_catalog.now() - interval '15 minutes';

  select count(*) into v_daily_count
    from bioscope_private.problem_report_attempts
   where ip_hash = p_ip_hash
     and created_at > pg_catalog.now() - interval '24 hours';

  if v_recent_count >= 40 or v_daily_count >= 200 then
    return 'rate_limited';
  end if;

  -- Count well-formed submission attempts before Siteverify, including attempts
  -- whose token later fails verification. This protects the external call itself.
  insert into bioscope_private.problem_report_attempts(ip_hash) values (p_ip_hash);
  return 'accepted';
end;
$bioscope_problem_report_reserve$;

create or replace function public.claim_bioscope_problem_report_token(p_token_hash text)
returns text
language plpgsql
security definer
set search_path = ''
as $bioscope_problem_report_claim$
declare
  v_token_hash text;
begin
  if p_token_hash is null or length(p_token_hash) <> 64 or p_token_hash !~ '^[0-9a-f]{64}$' then
    return 'invalid';
  end if;

  perform pg_catalog.pg_advisory_xact_lock(
    pg_catalog.hashtextextended('token:' || p_token_hash, 0)
  );

  insert into bioscope_private.problem_report_token_claims(token_hash)
    values (p_token_hash)
    on conflict (token_hash) do nothing
    returning token_hash into v_token_hash;

  if v_token_hash is null then
    return 'duplicate_token';
  end if;

  return 'claimed';
end;
$bioscope_problem_report_claim$;

revoke all on function public.reserve_bioscope_problem_report_slot(text) from public, anon, authenticated;
revoke all on function public.claim_bioscope_problem_report_token(text) from public, anon, authenticated;
grant execute on function public.reserve_bioscope_problem_report_slot(text) to service_role;
grant execute on function public.claim_bioscope_problem_report_token(text) to service_role;

create extension if not exists pg_cron with schema pg_catalog;
grant usage on schema cron to postgres;
grant all privileges on all tables in schema cron to postgres;

-- Rebuild only this feature's own scheduled jobs so this migration remains
-- safe in a preview database that had the earlier draft schedule.
do $unschedule_problem_report_jobs$
declare
  v_job_id bigint;
begin
  for v_job_id in
    select jobid from cron.job
     where jobname in (
       'bioscope-problem-report-attempt-cleanup',
       'bioscope-problem-report-token-cleanup',
       'bioscope-problem-report-report-retention',
       'bioscope-problem-report-cron-history-cleanup'
     )
  loop
    perform cron.unschedule(v_job_id);
  end loop;
end;
$unschedule_problem_report_jobs$;

select cron.schedule(
  'bioscope-problem-report-attempt-cleanup',
  '*/5 * * * *',
  $job$
    delete from bioscope_private.problem_report_attempts
     where created_at < now() - interval '24 hours';
  $job$
);

select cron.schedule(
  'bioscope-problem-report-token-cleanup',
  '*/5 * * * *',
  $job$
    delete from bioscope_private.problem_report_token_claims
     where created_at < now() - interval '10 minutes';
  $job$
);

-- Voorstel: meldingen komen na 180 dagen vanaf ontvangst in aanmerking voor verwijdering.
-- Bij tijdige dagelijkse cronuitvoering is de beoogde bewaartijd bijna 181 dagen;
-- cronuitval of -vertraging kan de feitelijke bewaartijd verlengen. Dit is een technische
-- concepttermijn en moet vóór vrijgave door de
-- verwerkingsverantwoordelijke/privacy officer worden goedgekeurd.
select cron.schedule(
  'bioscope-problem-report-report-retention',
  '30 3 * * *',
  $job$
    delete from public.bioscope_problem_reports
     where created_at < now() - interval '180 days';
  $job$
);

select cron.schedule(
  'bioscope-problem-report-cron-history-cleanup',
  '15 3 * * *',
  $job$
    delete from cron.job_run_details as history
     using cron.job as scheduled
     where history.jobid = scheduled.jobid
       and scheduled.jobname in (
         'bioscope-problem-report-attempt-cleanup',
         'bioscope-problem-report-token-cleanup',
         'bioscope-problem-report-report-retention',
         'bioscope-problem-report-cron-history-cleanup'
       )
       and history.end_time < now() - interval '7 days';
  $job$
);
