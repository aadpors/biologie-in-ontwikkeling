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
  if not has_table_privilege('service_role', v_reports, 'INSERT') then
    raise exception 'Service role must be able to insert reports';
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
end
$$;
select 'BioScope problem-report RLS and service-role boundary OK' as result;
