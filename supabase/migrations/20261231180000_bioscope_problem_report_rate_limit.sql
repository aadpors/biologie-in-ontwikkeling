-- Privacyvriendelijke, server-only spambeperking voor BioScope-probleemmeldingen.
-- De tabel bevat uitsluitend een HMAC-hash van het door Cloudflare aangeleverde client-IP.
-- Ruwe IP-adressen worden niet opgeslagen; pogingen worden na 24 uur verwijderd.

create table if not exists bioscope_private.problem_report_attempts (
  id bigint generated always as identity primary key,
  ip_hash text not null,
  created_at timestamptz not null default now()
);

create index if not exists problem_report_attempts_hash_created_idx
  on bioscope_private.problem_report_attempts(ip_hash, created_at desc);
create index if not exists problem_report_attempts_created_idx
  on bioscope_private.problem_report_attempts(created_at);

alter table bioscope_private.problem_report_attempts enable row level security;
revoke all on bioscope_private.problem_report_attempts from public, anon, authenticated;

create or replace function public.consume_bioscope_problem_report_slot(p_ip_hash text)
returns boolean
language plpgsql
security definer
set search_path = ''
as $bioscope_problem_report_slot$
declare
  v_recent_count integer;
  v_daily_count integer;
begin
  if p_ip_hash is null or length(p_ip_hash) <> 64 or p_ip_hash !~ '^[0-9a-f]{64}$' then
    return false;
  end if;

  perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(p_ip_hash, 0));
  delete from bioscope_private.problem_report_attempts
   where created_at < pg_catalog.now() - interval '24 hours';

  select count(*) into v_recent_count
    from bioscope_private.problem_report_attempts
   where ip_hash = p_ip_hash
     and created_at > pg_catalog.now() - interval '15 minutes';

  select count(*) into v_daily_count
    from bioscope_private.problem_report_attempts
   where ip_hash = p_ip_hash
     and created_at > pg_catalog.now() - interval '24 hours';

  if v_recent_count >= 40 or v_daily_count >= 200 then
    return false;
  end if;

  insert into bioscope_private.problem_report_attempts(ip_hash) values (p_ip_hash);
  return true;
end;
$bioscope_problem_report_slot$;

revoke all on function public.consume_bioscope_problem_report_slot(text) from public, anon, authenticated;
grant execute on function public.consume_bioscope_problem_report_slot(text) to service_role;

-- Verwijder tijdelijke verbindingshashes ook wanneer er geen nieuwe meldingen
-- binnenkomen. De geplande taak bewaart geen ruwe IP-adressen.
create extension if not exists pg_cron with schema pg_catalog;
grant usage on schema cron to postgres;
grant all privileges on all tables in schema cron to postgres;

select cron.schedule(
  'bioscope-problem-report-attempt-cleanup',
  '*/5 * * * *',
  $job$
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
