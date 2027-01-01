do $$
declare
  v_reports regclass := 'public.bioscope_problem_reports'::regclass;
  v_attempts regclass := 'bioscope_private.problem_report_attempts'::regclass;
begin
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
  if has_function_privilege('anon', 'public.consume_bioscope_problem_report_slot(text)', 'EXECUTE')
    or has_function_privilege('authenticated', 'public.consume_bioscope_problem_report_slot(text)', 'EXECUTE') then
    raise exception 'Browser roles must not execute the rate-limit function';
  end if;
  if not has_function_privilege('service_role', 'public.consume_bioscope_problem_report_slot(text)', 'EXECUTE') then
    raise exception 'Service role must execute the rate-limit function';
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
    raise exception 'The 24-hour rate-limit cleanup must run every five minutes';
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
end
$$;