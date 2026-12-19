-- The two private rate-limit tables are backend-only implementation details.
-- No RLS policies are intentional: browser roles must never read or write attempts.
-- The service_role has BYPASSRLS, and the SECURITY DEFINER RPCs execute as postgres.
ALTER TABLE bioscope_private.learner_signup_attempts ENABLE ROW LEVEL SECURITY;
ALTER TABLE bioscope_private.learner_login_attempts ENABLE ROW LEVEL SECURITY;
