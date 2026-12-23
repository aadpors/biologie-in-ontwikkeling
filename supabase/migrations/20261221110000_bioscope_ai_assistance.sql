-- Record only successful AI assistance metadata. Never store prompts or student answers.
-- A successful AI answer before the first scored attempt marks that attempt as assisted.
-- AI-assisted attempts are excluded from both the earned and possible points in the
-- independent performance index; their count is reported separately.

alter table public.bioscope_learner_first_attempts
  add column if not exists independent boolean not null default true;

comment on column public.bioscope_learner_first_attempts.independent is
  'True when no successful AI assistance was delivered before this immutable first scored attempt.';

create table if not exists bioscope_private.learner_ai_question_usage (
  user_id uuid not null references auth.users(id) on delete cascade,
  question_id text not null check (char_length(question_id) between 1 and 180),
  first_successful_at timestamptz not null default pg_catalog.now(),
  last_successful_at timestamptz not null default pg_catalog.now(),
  successful_response_count integer not null default 1 check (successful_response_count > 0),
  primary key (user_id, question_id)
);

comment on table bioscope_private.learner_ai_question_usage is
  'Privacy-minimal AI use metadata per learner and question; never contains prompts, answers, or conversation text.';

alter table bioscope_private.learner_ai_question_usage enable row level security;
revoke all on bioscope_private.learner_ai_question_usage from public, anon, authenticated, service_role;

-- Serialize the AI-success marker and first-attempt insert for the same learner/question.
create or replace function bioscope_private.set_first_attempt_independence()
returns trigger
language plpgsql
security definer
set search_path = ''
as $bioscope_first_attempt_independence$
begin
  if auth.uid() is not null and auth.uid() <> new.user_id then
    raise exception 'A learner can only save their own first attempt';
  end if;

  perform pg_catalog.pg_advisory_xact_lock(
    pg_catalog.hashtextextended(new.user_id::text || ':' || new.question_id, 0)
  );

  new.independent := not exists (
    select 1
    from bioscope_private.learner_ai_question_usage usage
    where usage.user_id = new.user_id
      and usage.question_id = new.question_id
  );

  return new;
end;
$bioscope_first_attempt_independence$;

revoke all on function bioscope_private.set_first_attempt_independence() from public, anon, authenticated;
drop trigger if exists bioscope_first_attempt_ai_independence on public.bioscope_learner_first_attempts;
create trigger bioscope_first_attempt_ai_independence
  before insert on public.bioscope_learner_first_attempts
  for each row execute function bioscope_private.set_first_attempt_independence();

create or replace function bioscope_private.record_bioscope_ai_assistance(p_user_id uuid, p_question_id text)
returns boolean
language plpgsql
security definer
set search_path = ''
as $bioscope_record_ai_assistance$
declare
  v_user_id uuid := p_user_id;
  v_has_first_attempt boolean;
begin
  -- Only the trusted Cloudflare Worker may record completed model responses.
  -- Learner JWTs cannot call this operation directly to alter their index.
  if (auth.jwt()->>'role') is distinct from 'service_role' then
    raise exception 'Trusted AI backend required';
  end if;

  if v_user_id is null then
    raise exception 'A valid learner ID is required';
  end if;

  if p_question_id is null
     or p_question_id !~ '^(havo|vwo)-20[0-9]{2}-t[0-9]{1,2}-q[0-9]{1,2}$' then
    raise exception 'A valid published biology exam question is required';
  end if;

  if not exists (
    select 1 from public.bioscope_learner_profiles profile
    where profile.user_id = v_user_id
  ) then
    raise exception 'A learner profile is required';
  end if;

  if exists (
    select 1 from auth.users account
    where account.id = v_user_id
      and coalesce(account.raw_app_meta_data->>'role', '') in ('admin', 'teacher')
  ) then
    raise exception 'A learner account is required';
  end if;

  perform pg_catalog.pg_advisory_xact_lock(
    pg_catalog.hashtextextended(v_user_id::text || ':' || p_question_id, 0)
  );

  v_has_first_attempt := exists (
    select 1
    from public.bioscope_learner_first_attempts attempt
    where attempt.user_id = v_user_id
      and attempt.question_id = p_question_id
  );

  insert into bioscope_private.learner_ai_question_usage (
    user_id, question_id
  )
  values (v_user_id, p_question_id)
  on conflict (user_id, question_id) do update
    set last_successful_at = pg_catalog.now(),
        successful_response_count = bioscope_private.learner_ai_question_usage.successful_response_count + 1;

  -- True means the first scored attempt has not yet been saved. The insert trigger
  -- will then mark the eventual first attempt as non-independent.
  return not v_has_first_attempt;
end;
$bioscope_record_ai_assistance$;

revoke all on function bioscope_private.record_bioscope_ai_assistance(uuid, text) from public, anon, authenticated, service_role;
grant usage on schema bioscope_private to service_role;
grant execute on function bioscope_private.record_bioscope_ai_assistance(uuid, text) to service_role;

-- Public PostgREST entry point is SECURITY INVOKER and service-role only.
-- The service-role key is stored as a Cloudflare Worker secret and never sent to browsers.
create or replace function public.record_bioscope_ai_assistance(p_user_id uuid, p_question_id text)
returns boolean
language sql
volatile
security invoker
set search_path = ''
as $bioscope_public_record_ai_assistance$
  select bioscope_private.record_bioscope_ai_assistance(p_user_id, p_question_id);
$bioscope_public_record_ai_assistance$;

revoke all on function public.record_bioscope_ai_assistance(uuid, text) from public, anon, authenticated, service_role;
grant execute on function public.record_bioscope_ai_assistance(uuid, text) to service_role;

-- Rebuild aggregate statistics. AI-assisted scored attempts are excluded from both
-- sides of the independent points ratio. Percentile eligibility
-- depends on at least 10 independent first attempts.
drop function public.get_bioscope_learner_stats();
drop function bioscope_private.get_bioscope_learner_stats();

create function bioscope_private.get_bioscope_learner_stats()
returns table (
  questions_made bigint,
  scored_questions bigint,
  independent_questions bigint,
  assisted_questions bigint,
  earned_points numeric,
  possible_points numeric,
  score_percentage numeric,
  percentile numeric,
  comparison_count bigint
)
language plpgsql
stable
security definer
set search_path = ''
as $bioscope_learner_stats$
declare
  v_user_id uuid := auth.uid();
begin
  if v_user_id is null
     or coalesce(((auth.jwt())->>'is_anonymous')::boolean, true)
     or coalesce((auth.jwt())->'app_metadata'->>'role', '') in ('admin', 'teacher') then
    raise exception 'A permanent learner session is required';
  end if;

  if not exists (
    select 1 from public.bioscope_learner_profiles profile
    where profile.user_id = v_user_id
  ) then
    raise exception 'A learner profile is required';
  end if;

  return query
  with answered_questions as (
    select distinct progress.user_id, progress.question_id
    from public.bioscope_learner_progress progress
    where
      nullif(pg_catalog.btrim(progress.answer->>'choice'), '') is not null
      or (
        pg_catalog.jsonb_typeof(progress.answer->'response') = 'string'
        and nullif(pg_catalog.btrim(progress.answer->>'response'), '') is not null
      )
      or (
        pg_catalog.jsonb_typeof(progress.answer->'response') = 'array'
        and pg_catalog.jsonb_array_length(progress.answer->'response') > 0
        and not exists (
          select 1
          from pg_catalog.jsonb_array_elements_text(
            case
              when pg_catalog.jsonb_typeof(progress.answer->'response') = 'array'
              then progress.answer->'response'
              else '[]'::jsonb
            end
          ) as response_item(value)
          where coalesce(pg_catalog.btrim(response_item.value), '') = ''
        )
      )
  ),
  progress_counts as (
    select answered_questions.user_id, pg_catalog.count(*)::bigint as questions_made
    from answered_questions
    group by answered_questions.user_id
  ),
  score_counts as (
    select
      attempts.user_id,
      pg_catalog.count(*)::bigint as scored_questions,
      pg_catalog.count(*) filter (where attempts.independent)::bigint as independent_questions,
      pg_catalog.count(*) filter (where not attempts.independent)::bigint as assisted_questions,
      coalesce(
        pg_catalog.sum(case when attempts.independent then attempts.earned_points else 0 end),
        0
      )::numeric as earned_points,
      coalesce(pg_catalog.sum(attempts.max_points) filter (where attempts.independent), 0)::numeric as possible_points,
      pg_catalog.sum(case when attempts.independent then attempts.earned_points else 0 end)
        / nullif(pg_catalog.sum(attempts.max_points) filter (where attempts.independent), 0) * 100.0 as score_percentage
    from public.bioscope_learner_first_attempts attempts
    group by attempts.user_id
  ),
  per_learner as (
    select
      profile.user_id,
      profile.benchmark_eligible,
      coalesce(progress_counts.questions_made, 0)::bigint as questions_made,
      coalesce(score_counts.scored_questions, 0)::bigint as scored_questions,
      coalesce(score_counts.independent_questions, 0)::bigint as independent_questions,
      coalesce(score_counts.assisted_questions, 0)::bigint as assisted_questions,
      coalesce(score_counts.earned_points, 0)::numeric as earned_points,
      coalesce(score_counts.possible_points, 0)::numeric as possible_points,
      score_counts.score_percentage
    from public.bioscope_learner_profiles profile
    left join progress_counts on progress_counts.user_id = profile.user_id
    left join score_counts on score_counts.user_id = profile.user_id
  ),
  mine as (
    select * from per_learner where user_id = v_user_id
  ),
  peers as (
    select peer.*
    from per_learner peer
    where peer.user_id <> v_user_id
      and peer.benchmark_eligible = true
      and peer.independent_questions >= 10
  ),
  peer_summary as (
    select
      pg_catalog.count(*)::bigint as peer_count,
      pg_catalog.count(*) filter (where peers.score_percentage < mine.score_percentage)::bigint as below_count,
      pg_catalog.count(*) filter (where peers.score_percentage = mine.score_percentage)::bigint as equal_count
    from peers
    cross join mine
  )
  select
    mine.questions_made,
    mine.scored_questions,
    mine.independent_questions,
    mine.assisted_questions,
    mine.earned_points,
    mine.possible_points,
    mine.score_percentage,
    case
      when mine.independent_questions >= 10 and peer_summary.peer_count >= 10
      then pg_catalog.round(
        100.0 * (peer_summary.below_count + 0.5 * peer_summary.equal_count) / peer_summary.peer_count,
        1
      )
      else null
    end as percentile,
    peer_summary.peer_count as comparison_count
  from mine
  cross join peer_summary;
end;
$bioscope_learner_stats$;

revoke all on function bioscope_private.get_bioscope_learner_stats() from public, anon, authenticated;
grant execute on function bioscope_private.get_bioscope_learner_stats() to authenticated;

create function public.get_bioscope_learner_stats()
returns table (
  questions_made bigint,
  scored_questions bigint,
  independent_questions bigint,
  assisted_questions bigint,
  earned_points numeric,
  possible_points numeric,
  score_percentage numeric,
  percentile numeric,
  comparison_count bigint
)
language sql
stable
security invoker
set search_path = ''
as $bioscope_public_learner_stats$
  select * from bioscope_private.get_bioscope_learner_stats();
$bioscope_public_learner_stats$;

revoke all on function public.get_bioscope_learner_stats() from public, anon, authenticated;
grant execute on function public.get_bioscope_learner_stats() to authenticated;
