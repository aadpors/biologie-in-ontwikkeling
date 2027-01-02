-- PostgreSQL integration test for the BioScope formative practice-set migration.
-- This runs against a disposable PostgreSQL service, not the production Supabase project.
\set ON_ERROR_STOP on

DO $$
BEGIN
  CREATE ROLE anon NOLOGIN;
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;
DO $$
BEGIN
  CREATE ROLE authenticated NOLOGIN;
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;
DO $$
BEGIN
  CREATE ROLE service_role NOLOGIN;
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

CREATE SCHEMA auth;
CREATE TABLE auth.users (id uuid PRIMARY KEY,email text,raw_app_meta_data jsonb not null default '{}'::jsonb);
CREATE OR REPLACE FUNCTION auth.uid()
RETURNS uuid LANGUAGE sql STABLE
AS $$ SELECT nullif(current_setting('request.jwt.claim.sub', true), '')::uuid $$;
CREATE OR REPLACE FUNCTION auth.jwt()
RETURNS jsonb LANGUAGE sql STABLE
AS $$ SELECT coalesce(nullif(current_setting('request.jwt.claims', true), '')::jsonb, '{}'::jsonb) $$;
GRANT USAGE ON SCHEMA auth TO anon, authenticated;
GRANT EXECUTE ON FUNCTION auth.uid(), auth.jwt() TO anon, authenticated;

INSERT INTO auth.users(id,email,raw_app_meta_data) VALUES
 ('11111111-1111-4111-8111-111111111111','teacher@example.test','{"role":"teacher"}'::jsonb),
 ('22222222-2222-4222-8222-222222222222','ABCDEF1234@learners.bioscope.invalid','{"bioscope_account_type":"learner"}'::jsonb),
 ('33333333-3333-4333-8333-333333333333','other-teacher@example.test','{"role":"teacher"}'::jsonb);

\echo 'Applying migration to disposable PostgreSQL'
\i supabase/migrations/20261215183155_teacher_practice_sets.sql
\i supabase/migrations/20261222190000_allow_published_practice_set_updates.sql

-- Minimal learner tables required by the reporting migration.
CREATE TABLE public.bioscope_learner_profiles (user_id uuid PRIMARY KEY REFERENCES auth.users(id),benchmark_eligible boolean NOT NULL DEFAULT false);
CREATE TABLE public.bioscope_learner_first_attempts (user_id uuid NOT NULL REFERENCES auth.users(id),question_id text NOT NULL,earned_points numeric NOT NULL,max_points numeric NOT NULL,attempted_at timestamptz NOT NULL DEFAULT now(),PRIMARY KEY(user_id,question_id));
CREATE TABLE bioscope_private.learner_ai_question_usage (user_id uuid NOT NULL REFERENCES auth.users(id),question_id text NOT NULL,first_successful_at timestamptz NOT NULL DEFAULT now(),last_successful_at timestamptz NOT NULL DEFAULT now(),successful_response_count integer NOT NULL DEFAULT 1,PRIMARY KEY(user_id,question_id));
INSERT INTO public.bioscope_learner_profiles(user_id) VALUES ('22222222-2222-4222-8222-222222222222');
\i supabase/migrations/20261223120000_teacher_practice_set_progress_reporting.sql

\echo 'Teacher creates and publishes a practice set'
SET ROLE authenticated;
SELECT set_config('request.jwt.claim.sub','11111111-1111-4111-8111-111111111111',false);
SELECT set_config('request.jwt.claims','{"sub":"11111111-1111-4111-8111-111111111111","role":"authenticated","app_metadata":{"role":"teacher"}}',false);
SELECT public.create_teacher_practice_set(
 'Test oefenset','Formatief oefenen','{"shuffle":false}'::jsonb,
 '[{"question_id":"havo-2026-t1-q01","question":{"number":1},"feedback":{"answerText":"Antwoordmodel"}}]'::jsonb
) AS created \gset
SELECT (:'created'::jsonb ->> 'id') AS set_id \gset
DO $direct_dml$
BEGIN
  BEGIN
    INSERT INTO public.teacher_practice_sets(owner_id,title) VALUES(auth.uid(),'Directe insert mag niet');
    RAISE EXCEPTION 'Direct teacher table insert was unexpectedly allowed';
  EXCEPTION WHEN insufficient_privilege THEN
    NULL;
  END;
  BEGIN
    UPDATE public.teacher_practice_sets SET title='Directe update mag niet'
    WHERE owner_id=auth.uid();
    RAISE EXCEPTION 'Direct teacher table update was unexpectedly allowed';
  EXCEPTION WHEN insufficient_privilege THEN
    NULL;
  END;
END $direct_dml$;
SELECT public.update_teacher_practice_set(
 (:'set_id')::uuid,
 'Test oefenset bijgewerkt',
 'Instructie bijgewerkt',
 '{"shuffle":true}'::jsonb,
 '[{"question_id":"havo-2026-t1-q02","question":{"number":2},"feedback":{"answerText":"Bijgewerkt antwoordmodel"}}]'::jsonb
);
SELECT (:'set_id') AS keep_set_id \gset
DO $rollback$
DECLARE v_id uuid; v_title text; v_count integer;
BEGIN
  SELECT id INTO v_id
  FROM public.teacher_practice_sets
  WHERE owner_id=auth.uid() AND title='Test oefenset bijgewerkt';

  BEGIN
    PERFORM public.update_teacher_practice_set(
      v_id,
      'Deze wijziging moet terugrollen',
      'Ongeldige dubbele vragen',
      '{"shuffle":false}'::jsonb,
      '[{"question_id":"duplicate","question":{"number":3}},{"question_id":"duplicate","question":{"number":4}}]'::jsonb
    );
    RAISE EXCEPTION 'Duplicate question IDs were unexpectedly accepted';
  EXCEPTION WHEN unique_violation THEN
    NULL;
  END;

  SELECT title INTO v_title FROM public.teacher_practice_sets WHERE id=v_id;
  SELECT count(*) INTO v_count FROM public.teacher_practice_set_items WHERE practice_set_id=v_id;
  IF v_title <> 'Test oefenset bijgewerkt' OR v_count <> 1
     OR NOT EXISTS(SELECT 1 FROM public.teacher_practice_set_items WHERE practice_set_id=v_id AND question_id='havo-2026-t1-q02') THEN
    RAISE EXCEPTION 'Failed update did not roll back atomically';
  END IF;
END $rollback$;

SELECT public.publish_teacher_practice_set((:'set_id')::uuid) AS published \gset
SELECT (:'published'::jsonb ->> 'access_code') AS access_code \gset
SELECT set_config('bioscope_test.access_code', :'access_code', false);
SELECT set_config('bioscope_test.set_id', :'set_id', false);
DO $legacy_compat$
DECLARE v jsonb;
BEGIN
  v:=public.get_public_teacher_practice_set(current_setting('bioscope_test.access_code'));
  IF v->'items'->0->'question'->>'number' <> '2'
    OR v->'items'->0->'feedback'->>'answerText' <> 'Bijgewerkt antwoordmodel' THEN
    RAISE EXCEPTION 'A legacy client must still receive its existing question snapshot and feedback during rollout';
  END IF;
END $legacy_compat$;
DO $sharecode$ BEGIN IF char_length(current_setting('bioscope_test.access_code')) <> 20 THEN RAISE EXCEPTION 'Share code must contain 20 characters'; END IF; END $sharecode$;

\echo 'Published practice sets remain shared and can be safely updated by their owner'
SELECT public.update_teacher_practice_set(
 (:'set_id')::uuid,
 'Gedeelde oefenset bijgewerkt',
 'Bijgewerkte leerlinginstructie',
 '{"shuffle":false}'::jsonb,
 '[{"question_id":"havo-2026-t1-q01"},{"question_id":"havo-2026-t1-q02"}]'::jsonb
);
DO $published$
DECLARE v_title text; v_status text; v_code text; v_count integer; v_id uuid;
BEGIN
  SELECT id,title,status,access_code INTO v_id,v_title,v_status,v_code
  FROM public.teacher_practice_sets
  WHERE owner_id=auth.uid() AND access_code=current_setting('bioscope_test.access_code');
  IF v_title <> 'Gedeelde oefenset bijgewerkt' OR v_status <> 'published' OR v_code <> current_setting('bioscope_test.access_code') THEN
    RAISE EXCEPTION 'Published update changed the wrong fields or rotated the share code';
  END IF;
  SELECT count(*) INTO v_count FROM public.teacher_practice_set_items WHERE practice_set_id=v_id;
  IF v_count <> 2 OR NOT EXISTS(SELECT 1 FROM public.teacher_practice_set_items WHERE practice_set_id=v_id AND question_id='havo-2026-t1-q01') OR NOT EXISTS(SELECT 1 FROM public.teacher_practice_set_items WHERE practice_set_id=v_id AND question_id='havo-2026-t1-q02') THEN
    RAISE EXCEPTION 'Published update did not replace the selected questions';
  END IF;
END $published$;
RESET ROLE;

\echo 'Student reads published set only through share-code RPC'
SET ROLE authenticated;
-- Re-enter the learner role for the negative set-creation authorization check.
SELECT set_config('request.jwt.claim.sub','22222222-2222-4222-8222-222222222222',false);
SELECT set_config('request.jwt.claims','{"sub":"22222222-2222-4222-8222-222222222222","role":"authenticated","is_anonymous":false,"app_metadata":{"bioscope_account_type":"learner"}}',false);
DO $$
DECLARE v jsonb;
BEGIN
  v := public.get_public_teacher_practice_set(current_setting('bioscope_test.access_code'));
  IF v->>'title' <> 'Gedeelde oefenset bijgewerkt' THEN RAISE EXCEPTION 'Updated published set not returned to student'; END IF;
  IF v->>'instructions' <> 'Bijgewerkte leerlinginstructie' THEN RAISE EXCEPTION 'Updated instructions missing'; END IF;
  IF jsonb_array_length(v->'items') <> 2 THEN RAISE EXCEPTION 'ID-only question list missing'; END IF;
  IF v->'items'->0->>'question_id' <> 'havo-2026-t1-q01' OR v->'items'->1->>'question_id' <> 'havo-2026-t1-q02' THEN RAISE EXCEPTION 'Published update did not preserve ordered IDs'; END IF;
  IF v->'items'->0 ? 'question' OR v->'items'->0 ? 'feedback' THEN RAISE EXCEPTION 'Public RPC exposed snapshots or feedback'; END IF;
  IF EXISTS(SELECT 1 FROM public.teacher_practice_set_items WHERE practice_set_id=(v->>'id')::uuid AND question_snapshot IS NOT NULL) THEN RAISE EXCEPTION 'Newly created sets must not store snapshots'; END IF;
  IF (SELECT count(*) FROM public.teacher_practice_sets) <> 0 THEN
    RAISE EXCEPTION 'Student can read teacher table directly';
  END IF;
  IF (SELECT count(*) FROM public.teacher_practice_set_items) <> 0 THEN
    RAISE EXCEPTION 'Student can read item table directly';
  END IF;
  IF public.get_public_teacher_practice_set('NOT-A-REAL-CODE') IS NOT NULL THEN
    RAISE EXCEPTION 'Unknown share code returned a set';
  END IF;
END $$;

DO $set_progress$ DECLARE v_set uuid:=current_setting('bioscope_test.set_id')::uuid; BEGIN
  -- A learner must explicitly start the set; a progress RPC cannot silently create participation.
  BEGIN
    PERFORM public.record_teacher_practice_set_progress(v_set,'havo-2026-t1-q01','{"response":"Vooraf"}'::jsonb,1,false,true);
    RAISE EXCEPTION 'Progress unexpectedly created a participant';
  EXCEPTION WHEN raise_exception THEN
    IF SQLERRM = 'Progress unexpectedly created a participant' THEN RAISE; END IF;
  END;
  PERFORM public.start_teacher_practice_set(v_set);
  PERFORM public.record_teacher_practice_set_progress(v_set,'havo-2026-t1-q01','{"response":"Eerste antwoord"}'::jsonb,1,false,true);
  PERFORM public.record_teacher_practice_set_first_attempt(v_set,'havo-2026-t1-q01','{"response":"Eerste antwoord"}'::jsonb,1,2,'2000-01-01'::timestamptz);
END $set_progress$;
RESET ROLE;

-- An earlier normal-module attempt must not be mistaken for an attempt in this set.
INSERT INTO public.bioscope_learner_first_attempts(user_id,question_id,earned_points,max_points)
VALUES ('22222222-2222-4222-8222-222222222222','havo-2026-t1-q02',1,2);

SET ROLE service_role;
SELECT set_config('request.jwt.claims','{"role":"service_role","app_metadata":{}}',false);
SELECT public.record_bioscope_ai_assistance('22222222-2222-4222-8222-222222222222','havo-2026-t1-q01',current_setting('bioscope_test.set_id')::uuid);
SELECT public.record_bioscope_ai_assistance('22222222-2222-4222-8222-222222222222','havo-2026-t1-q02',current_setting('bioscope_test.set_id')::uuid);
-- The old deployed Worker calls the same RPC without a set identifier.
SELECT public.record_bioscope_ai_assistance('22222222-2222-4222-8222-222222222222','havo-2026-t1-q03');
RESET ROLE;
DO $legacy_ai_api$
DECLARE v_user uuid:='22222222-2222-4222-8222-222222222222';v_set uuid:=current_setting('bioscope_test.set_id')::uuid;
BEGIN
 IF NOT EXISTS(select 1 from bioscope_private.learner_ai_question_usage where user_id=v_user and question_id='havo-2026-t1-q03') THEN
  RAISE EXCEPTION 'Legacy two-argument AI marker did not record global use';
 END IF;
 IF EXISTS(select 1 from bioscope_private.teacher_practice_set_ai_usage where practice_set_id=v_set and user_id=v_user and question_id='havo-2026-t1-q03') THEN
  RAISE EXCEPTION 'Legacy AI marker must not attribute non-set assistance to a practice set';
 END IF;
END $legacy_ai_api$;

SET ROLE authenticated;
SELECT set_config('request.jwt.claim.sub','22222222-2222-4222-8222-222222222222',false);
SELECT set_config('request.jwt.claims','{"sub":"22222222-2222-4222-8222-222222222222","role":"authenticated","is_anonymous":false,"app_metadata":{"bioscope_account_type":"learner"}}',false);
SELECT public.record_teacher_practice_set_first_attempt(current_setting('bioscope_test.set_id')::uuid,'havo-2026-t1-q02','{"response":"Antwoord met AI-hulp"}'::jsonb,2,2,now());
SELECT public.record_teacher_practice_set_first_attempt(current_setting('bioscope_test.set_id')::uuid,'havo-2026-t1-q01','{"response":"Latere poging"}'::jsonb,2,2,now());
RESET ROLE;
DO $first_attempts$
DECLARE v_user uuid:=auth.uid();v_set uuid:=current_setting('bioscope_test.set_id')::uuid;
BEGIN
  IF (SELECT ai_used_before_attempt FROM bioscope_private.teacher_practice_set_first_attempts WHERE practice_set_id=v_set AND user_id=v_user AND question_id='havo-2026-t1-q02') IS DISTINCT FROM true THEN
    RAISE EXCEPTION 'AI use before first attempt was not captured';
  END IF;
  IF (SELECT ai_used_before_attempt FROM bioscope_private.teacher_practice_set_first_attempts WHERE practice_set_id=v_set AND user_id=v_user AND question_id='havo-2026-t1-q01') IS DISTINCT FROM false THEN
    RAISE EXCEPTION 'AI use after first attempt changed the initial flag';
  END IF;
  IF (SELECT answer->>'response' FROM bioscope_private.teacher_practice_set_first_attempts WHERE practice_set_id=v_set AND user_id=v_user AND question_id='havo-2026-t1-q01') <> 'Eerste antwoord' THEN
    RAISE EXCEPTION 'A later answer overwrote the first attempt';
  END IF;
  IF (SELECT attempted_at < '2020-01-01'::timestamptz FROM bioscope_private.teacher_practice_set_first_attempts WHERE practice_set_id=v_set AND user_id=v_user AND question_id='havo-2026-t1-q01') THEN
    RAISE EXCEPTION 'Client-supplied timestamp must not replace the database timestamp';
  END IF;
END $first_attempts$;

SET ROLE authenticated;
SELECT set_config('request.jwt.claim.sub','11111111-1111-4111-8111-111111111111',false);
SELECT set_config('request.jwt.claims','{"sub":"11111111-1111-4111-8111-111111111111","role":"authenticated","app_metadata":{"role":"teacher"}}',false);
DO $teacher_report$
DECLARE v_report jsonb;v_after jsonb;v_set uuid:=current_setting('bioscope_test.set_id')::uuid;
BEGIN
  v_report:=public.get_teacher_practice_set_report(v_set);
  IF v_report->'set'->>'title' <> 'Gedeelde oefenset bijgewerkt' THEN RAISE EXCEPTION 'Teacher report set metadata missing'; END IF;
  IF jsonb_array_length(v_report->'participants') <> 1 THEN RAISE EXCEPTION 'Teacher report participant missing'; END IF;
  IF v_report->'participants'->0->>'learner_code' <> 'ABCDEF1234' THEN RAISE EXCEPTION 'Report must show the pseudonymous learner code only'; END IF;
  IF (v_report->'participants'->0->>'ai_used_question_count')::integer <> 2 THEN RAISE EXCEPTION 'AI use count missing'; END IF;
  IF jsonb_array_length(v_report->'participants'->0->'ai_uses') <> 2 THEN RAISE EXCEPTION 'Per-question AI-use details missing'; END IF;
  IF (v_report->'participants'->0->>'scored_count')::integer <> 2 THEN RAISE EXCEPTION 'First-attempt count missing'; END IF;
  IF (v_report->'participants'->0->>'earned_points')::numeric <> 3 OR (v_report->'participants'->0->>'possible_points')::numeric <> 4 THEN RAISE EXCEPTION 'Total first-attempt points are incorrect'; END IF;
  IF (v_report->'participants'->0->>'independent_earned_points')::numeric <> 1 OR (v_report->'participants'->0->>'independent_possible_points')::numeric <> 2 THEN RAISE EXCEPTION 'AI-assisted first attempt must be excluded from independent points'; END IF;
  IF (v_report->'participants'->0->>'answered_count')::integer <> 1 THEN RAISE EXCEPTION 'Answered progress count missing'; END IF;
  IF jsonb_array_length(v_report->'participants'->0->'first_attempts') <> 2 THEN RAISE EXCEPTION 'First-attempt details missing'; END IF;

  -- Editing metadata is safe after participation, but changing the questions would
  -- orphan the historical report and must be rejected atomically.
  PERFORM public.update_teacher_practice_set(
    v_set,'Gedeelde oefenset hernoemd','Nieuwe instructie','{"shuffle":false}'::jsonb,
    '[{"question_id":"havo-2026-t1-q01"},{"question_id":"havo-2026-t1-q02"}]'::jsonb
  );
  v_after:=public.get_teacher_practice_set_report(v_set);
  IF jsonb_array_length(v_after->'participants'->0->'first_attempts') <> 2
     OR (v_after->'set'->>'question_count')::integer <> 2 THEN
    RAISE EXCEPTION 'Metadata edit removed historical practice-set reporting rows';
  END IF;
  BEGIN
    PERFORM public.update_teacher_practice_set(
      v_set,'Deze selectie moet worden geweigerd','', '{}'::jsonb,
      '[{"question_id":"havo-2026-t1-q03"}]'::jsonb
    );
    RAISE EXCEPTION 'A started practice set unexpectedly changed its question selection';
  EXCEPTION WHEN raise_exception THEN
    IF SQLERRM = 'A started practice set unexpectedly changed its question selection' THEN RAISE; END IF;
  END;
  v_after:=public.get_teacher_practice_set_report(v_set);
  IF jsonb_array_length(v_after->'participants'->0->'first_attempts') <> 2
     OR (v_after->'set'->>'question_count')::integer <> 2 THEN
    RAISE EXCEPTION 'Rejected question-selection edit damaged historical reporting rows';
  END IF;
END $teacher_report$;

SELECT set_config('request.jwt.claim.sub','22222222-2222-4222-8222-222222222222',false);
SELECT set_config('request.jwt.claims','{"sub":"22222222-2222-4222-8222-222222222222","role":"authenticated","is_anonymous":false,"app_metadata":{"bioscope_account_type":"learner"}}',false);
DO $$
BEGIN
  PERFORM public.create_teacher_practice_set('Not allowed','','{}','[{"question_id":"x"}]');
  RAISE EXCEPTION 'Student unexpectedly created a practice set';
EXCEPTION WHEN raise_exception THEN
  IF SQLERRM = 'Student unexpectedly created a practice set' THEN RAISE; END IF;
END $$;
RESET ROLE;

\echo 'Different teacher cannot see another teacher\'s set'
SET ROLE authenticated;
SELECT set_config('request.jwt.claim.sub','22222222-2222-4222-8222-222222222222',false);
SELECT set_config('request.jwt.claims','{"sub":"22222222-2222-4222-8222-222222222222","role":"authenticated","app_metadata":{"role":"teacher"}}',false);
DO $$
BEGIN
  IF (SELECT count(*) FROM public.teacher_practice_sets) <> 0 THEN
    RAISE EXCEPTION 'Teacher can see another owner''s set';
  END IF;
END $$;
RESET ROLE;

\echo 'Signed-in anonymous Supabase account cannot use teacher-only policies'
SET ROLE authenticated;
SELECT set_config('request.jwt.claim.sub','44444444-4444-4444-8444-444444444444',false);
SELECT set_config('request.jwt.claims','{"sub":"44444444-4444-4444-8444-444444444444","role":"authenticated","is_anonymous":true,"app_metadata":{}}',false);
DO $signed_in_anon$
DECLARE
  v_count integer;
BEGIN
  IF (SELECT count(*) FROM public.teacher_practice_sets) <> 0 THEN
    RAISE EXCEPTION 'A signed-in anonymous account unexpectedly read teacher practice sets';
  END IF;
  IF (SELECT count(*) FROM public.teacher_practice_set_items) <> 0 THEN
    RAISE EXCEPTION 'A signed-in anonymous account unexpectedly read teacher practice items';
  END IF;
  BEGIN
    PERFORM public.create_teacher_practice_set(
      'Anonymous must not create','','{}','[{"question_id":"x"}]'
    );
    RAISE EXCEPTION 'A signed-in anonymous account unexpectedly created a teacher practice set';
  EXCEPTION WHEN raise_exception THEN
    IF SQLERRM = 'A signed-in anonymous account unexpectedly created a teacher practice set' THEN RAISE; END IF;
  END;
END $signed_in_anon$;
RESET ROLE;

\echo 'Anonymous database role cannot use share-code RPC without an Auth session'
SET ROLE anon;
SELECT set_config('request.jwt.claim.sub','',false);
SELECT set_config('request.jwt.claims','{"role":"anon","app_metadata":{}}',false);
DO $$
BEGIN
  PERFORM public.get_public_teacher_practice_set('ANY-CODE');
  RAISE EXCEPTION 'Unauthenticated anon role unexpectedly retrieved a set';
EXCEPTION WHEN raise_exception THEN
  IF SQLERRM = 'Unauthenticated anon role unexpectedly retrieved a set' THEN RAISE; END IF;
END $$;
RESET ROLE;

-- The three SECURITY DEFINER teacher RPCs are intentional, but their public
-- EXECUTE grants must be limited to authenticated users and each call must
-- enforce the caller's teacher role and ownership of the target set.
DO $security_definer_acl$
DECLARE
  v_functions integer;
BEGIN
  IF has_function_privilege('anon', 'public.create_teacher_practice_set(text,text,jsonb,jsonb)', 'EXECUTE')
    OR has_function_privilege('anon', 'public.update_teacher_practice_set(uuid,text,text,jsonb,jsonb)', 'EXECUTE')
    OR has_function_privilege('anon', 'public.publish_teacher_practice_set(uuid)', 'EXECUTE') THEN
    RAISE EXCEPTION 'Anonymous role must not execute teacher SECURITY DEFINER RPCs';
  END IF;
  IF NOT has_function_privilege('authenticated', 'public.create_teacher_practice_set(text,text,jsonb,jsonb)', 'EXECUTE')
    OR NOT has_function_privilege('authenticated', 'public.update_teacher_practice_set(uuid,text,text,jsonb,jsonb)', 'EXECUTE')
    OR NOT has_function_privilege('authenticated', 'public.publish_teacher_practice_set(uuid)', 'EXECUTE') THEN
    RAISE EXCEPTION 'Authenticated role must retain the application teacher RPCs';
  END IF;

  SELECT count(*) INTO v_functions
  FROM pg_catalog.pg_proc p
  JOIN pg_catalog.pg_namespace n ON n.oid = p.pronamespace
  WHERE n.nspname = 'public'
    AND p.proname IN ('create_teacher_practice_set','update_teacher_practice_set','publish_teacher_practice_set')
    AND p.prosecdef
    AND pg_catalog.pg_get_userbyid(p.proowner) = 'postgres'
    AND coalesce(array_to_string(p.proconfig, ','), '') LIKE '%search_path=""%';
  IF v_functions <> 3 THEN
    RAISE EXCEPTION 'All three teacher RPCs must be postgres-owned SECURITY DEFINER functions with an empty search_path';
  END IF;
END;
$security_definer_acl$;

SET ROLE authenticated;
SELECT set_config('request.jwt.claim.sub','33333333-3333-4333-8333-333333333333',false);
SELECT set_config('request.jwt.claims','{"sub":"33333333-3333-4333-8333-333333333333","role":"authenticated","app_metadata":{"role":"teacher"}}',false);
DO $other_owner$
DECLARE
  v_set uuid := current_setting('bioscope_test.set_id')::uuid;
  v_title text;
BEGIN
  BEGIN
    PERFORM public.update_teacher_practice_set(
      v_set, 'Niet van deze docent', '', '{}'::jsonb,
      '[{"question_id":"havo-2026-t1-q01"},{"question_id":"havo-2026-t1-q02"}]'::jsonb
    );
    RAISE EXCEPTION 'A different teacher unexpectedly updated another owner''s set';
  EXCEPTION WHEN raise_exception THEN
    IF SQLERRM = 'A different teacher unexpectedly updated another owner''s set' THEN RAISE; END IF;
  END;
  BEGIN
    PERFORM public.publish_teacher_practice_set(v_set);
    RAISE EXCEPTION 'A different teacher unexpectedly published another owner''s set';
  EXCEPTION WHEN raise_exception THEN
    IF SQLERRM = 'A different teacher unexpectedly published another owner''s set' THEN RAISE; END IF;
  END;
  SELECT title INTO v_title FROM public.teacher_practice_sets WHERE id=v_set;
  IF v_title <> 'Gedeelde oefenset hernoemd' THEN
    RAISE EXCEPTION 'A different teacher changed the owner''s set title';
  END IF;
END;
$other_owner$;
RESET ROLE;

\echo 'PASS: migration, teacher ownership, student share-code access, RLS and role boundaries'
