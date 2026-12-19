-- Local CI assertion for the private learner rate-limit tables.
-- This test is intentionally run only against the local Supabase stack.
DO $bioscope_rate_limit_rls_check$
DECLARE
  v_table_count integer;
  v_all_rls_enabled boolean;
  v_policy_count integer;
  v_backend_rpc_count integer;
BEGIN
  SELECT count(*), coalesce(bool_and(c.relrowsecurity), false)
    INTO v_table_count, v_all_rls_enabled
  FROM pg_catalog.pg_class c
  JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace
  WHERE n.nspname = 'bioscope_private'
    AND c.relname IN ('learner_signup_attempts', 'learner_login_attempts')
    AND c.relkind = 'r';

  IF v_table_count <> 2 OR NOT v_all_rls_enabled THEN
    RAISE EXCEPTION 'Both private learner rate-limit tables must exist with RLS enabled';
  END IF;

  SELECT count(*) INTO v_policy_count
  FROM pg_catalog.pg_policies
  WHERE schemaname = 'bioscope_private'
    AND tablename IN ('learner_signup_attempts', 'learner_login_attempts');

  IF v_policy_count <> 0 THEN
    RAISE EXCEPTION 'Private learner rate-limit tables must have no client RLS policies';
  END IF;

  IF has_table_privilege('anon', 'bioscope_private.learner_signup_attempts',
       'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')
     OR has_table_privilege('authenticated', 'bioscope_private.learner_signup_attempts',
       'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')
     OR has_table_privilege('anon', 'bioscope_private.learner_login_attempts',
       'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')
     OR has_table_privilege('authenticated', 'bioscope_private.learner_login_attempts',
       'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER') THEN
    RAISE EXCEPTION 'Browser roles must not have direct privileges on private learner rate-limit tables';
  END IF;

  IF NOT has_table_privilege('service_role', 'bioscope_private.learner_signup_attempts',
       'SELECT,INSERT,DELETE')
     OR NOT has_table_privilege('service_role', 'bioscope_private.learner_login_attempts',
       'SELECT,INSERT,DELETE') THEN
    RAISE EXCEPTION 'service_role must retain the table privileges required by learner rate limiting';
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM pg_catalog.pg_roles
    WHERE rolname = 'service_role' AND rolbypassrls
  ) OR NOT EXISTS (
    SELECT 1 FROM pg_catalog.pg_roles
    WHERE rolname = 'postgres' AND rolbypassrls
  ) THEN
    RAISE EXCEPTION 'service_role and postgres must retain BYPASSRLS for trusted backend operations';
  END IF;

  SELECT count(*) INTO v_backend_rpc_count
  FROM pg_catalog.pg_proc p
  JOIN pg_catalog.pg_namespace n ON n.oid = p.pronamespace
  WHERE n.nspname = 'public'
    AND p.proname IN (
      'consume_bioscope_learner_signup_slot',
      'consume_bioscope_learner_login_slot',
      'clear_bioscope_learner_login_slots'
    )
    AND p.prosecdef
    AND pg_catalog.pg_get_userbyid(p.proowner) = 'postgres'
    AND has_function_privilege('service_role', p.oid, 'EXECUTE')
    AND NOT has_function_privilege('anon', p.oid, 'EXECUTE')
    AND NOT has_function_privilege('authenticated', p.oid, 'EXECUTE');

  IF v_backend_rpc_count <> 3 THEN
    RAISE EXCEPTION 'All three rate-limit RPCs must remain postgres-owned SECURITY DEFINER functions executable only by service_role';
  END IF;

  RAISE NOTICE 'Private learner rate-limit RLS verified: both tables enabled, no policies, browser roles have no table access, service-role RPC path retained.';
END;
$bioscope_rate_limit_rls_check$;
