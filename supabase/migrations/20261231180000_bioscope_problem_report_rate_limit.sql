-- Privacyvriendelijke, server-only spambeperking voor BioScope.
-- De tabel bevat uitsluitend een HMAC-hash van het door Cloudflare aangeleverde client-IP
-- en een SHA-256-hash van een eenmalig Turnstile-token. Ruwe IP-adressen en tokens
-- worden niet opgeslagen; tokenhashes worden na 10 minuten gewist, pogingen na 24 uur.

create table if not exists bioscope_private.problem_report_attempts (
  id bigint generated always as identity primary key,
  ip_hash text not null,
  token_hash text,
  created_at timestamptz not null default now()
);

alter table bioscope_private.problem_report_attempts
  add column if not exists token_hash text;

create index if not exists problem_report_attempts_hash_created_idx
  on bioscope_private.problem_report_attempts(ip_hash, created_at desc);
create index if not exists problem_report_attempts_created_idx
  on bioscope_private.problem_report_attempts(created_at);
create unique index if not exists problem_report_attempts_token_hash_uidx
  on bioscope_private.problem_report_attempts(token_hash);

alter table bioscope_private.problem_report_attempts enable row level security;
revoke all on bioscope_private.problem_report_attempts from public, anon, authenticated;

-- Remove the earlier one-argument form if this migration is re-run on a local
-- development database that already applied an earlier preview revision.
drop function if exists public.consume_bioscope_problem_report_slot(text);

create or replace function public.consume_bioscope_problem_report_slot(
  p_ip_hash text,
  p_token_hash text
)
returns text
language plpgsql
security definer
set search_path = ''
as $bioscope_problem_report_slot$
declare
  v_recent_count integer;
  v_daily_count integer;
  v_attempt_id bigint;
begin
  if p_ip_hash is null or length(p_ip_hash) <> 64 or p_ip_hash !~ '^[0-9a-f]{64}$'
     or p_token_hash is null or length(p_token_hash) <> 64 or p_token_hash !~ '^[0-9a-f]{64}$' then
    return 'invalid';
  end if;

  -- Always acquire locks in the same order. The per-IP lock serializes the
  -- rolling rate counters; the per-token lock prevents concurrent replay from
  -- different IP addresses. The unique index is a second line of defence.
  perform pg_catalog.pg_advisory_xact_lock(
    pg_catalog.hashtextextended('ip:' || p_ip_hash, 0)
  );
  perform pg_catalog.pg_advisory_xact_lock(
    pg_catalog.hashtextextended('token:' || p_token_hash, 0)
  );

  if exists (
    select 1
      from bioscope_private.problem_report_attempts
     where token_hash = p_token_hash
  ) then
    return 'duplicate_token';
  end if;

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

  insert into bioscope_private.problem_report_attempts(ip_hash, token_hash)
    values (p_ip_hash, p_token_hash)
    on conflict (token_hash) do nothing
    returning id into v_attempt_id;

  if v_attempt_id is null then
    return 'duplicate_token';
  end if;

  return 'accepted';
end;
$bioscope_problem_report_slot$;

revoke all on function public.consume_bioscope_problem_report_slot(text, text) from public, anon, authenticated;
grant execute on function public.consume_bioscope_problem_report_slot(text, text) to service_role;

-- Verwijder tokenhashes snel na hun bruikbare tokenperiode. De IP-rate-limit
-- blijft onafhankelijk maximaal 24 uur tellen.
create extension if not exists pg_cron with schema pg_catalog;
grant usage on schema cron to postgres;
grant all privileges on all tables in schema cron to postgres;

select cron.schedule(
  'bioscope-problem-report-attempt-cleanup',
  '*/5 * * * *',
  $job$
    update bioscope_private.problem_report_attempts
       set token_hash = null
     where created_at < now() - interval '10 minutes'
       and token_hash is not null;

    delete from bioscope_private.problem_report_attempts
     where created_at < now() - interval '24 hours';
  $job$
);

-- Voorstel voor retentie van meldingsinhoud: maximaal 180 dagen vanaf ontvangst.
-- Dit is een technische concepttermijn en moet vóór vrijgave door de
-- verwerkingsverantwoordelijke/privacy officer worden goedgekeurd.
select cron.schedule(
  'bioscope-problem-report-report-retention',
  '30 3 * * *',
  $job$
    delete from public.bioscope_problem_reports
     where created_at < now() - interval '180 days';
  $job$
);

-- Houd de historie van uitsluitend de eigen housekeeping-jobs begrensd.
select cron.schedule(
  'bioscope-problem-report-cron-history-cleanup',
  '15 3 * * *',
  $job$
    delete from cron.job_run_details as history
     using cron.job as scheduled
     where history.jobid = scheduled.jobid
       and scheduled.jobname in (
         'bioscope-problem-report-attempt-cleanup',
         'bioscope-problem-report-report-retention',
         'bioscope-problem-report-cron-history-cleanup'
       )
       and history.end_time < now() - interval '7 days';
  $job$
);
