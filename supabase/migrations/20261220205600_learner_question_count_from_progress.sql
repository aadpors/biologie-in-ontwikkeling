-- Count questions with a stored learner answer separately from scored first attempts.
-- Open answers can count as made before the student assigns a self-score.
-- Points and percentiles continue to use only the immutable first scored attempt.
drop function public.get_bioscope_learner_stats();
drop function bioscope_private.get_bioscope_learner_stats();

create function bioscope_private.get_bioscope_learner_stats()
returns table (
  questions_made bigint,
  scored_questions bigint,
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
    select 1 from public.bioscope_learner_profiles p
    where p.user_id = v_user_id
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
      pg_catalog.sum(attempts.earned_points)::numeric as earned_points,
      pg_catalog.sum(attempts.max_points)::numeric as possible_points,
      pg_catalog.sum(attempts.earned_points)
        / nullif(pg_catalog.sum(attempts.max_points), 0) * 100.0 as score_percentage
    from public.bioscope_learner_first_attempts attempts
    group by attempts.user_id
  ),
  per_learner as (
    select
      profile.user_id,
      profile.benchmark_eligible,
      coalesce(progress_counts.questions_made, 0)::bigint as questions_made,
      coalesce(score_counts.scored_questions, 0)::bigint as scored_questions,
      coalesce(score_counts.earned_points, 0)::numeric as earned_points,
      coalesce(score_counts.possible_points, 0)::numeric as possible_points,
      score_counts.score_percentage
    from public.bioscope_learner_profiles profile
    left join progress_counts on progress_counts.user_id = profile.user_id
    left join score_counts on score_counts.user_id = profile.user_id
  ),
  mine as (
    select *
    from per_learner
    where user_id = v_user_id
  ),
  peers as (
    select peer.*
    from per_learner peer
    where peer.user_id <> v_user_id
      and peer.benchmark_eligible = true
      and peer.scored_questions >= 10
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
    mine.earned_points,
    mine.possible_points,
    mine.score_percentage,
    case
      when mine.scored_questions >= 10 and peer_summary.peer_count >= 10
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
grant usage on schema bioscope_private to authenticated;
grant execute on function bioscope_private.get_bioscope_learner_stats() to authenticated;

create function public.get_bioscope_learner_stats()
returns table (
  questions_made bigint,
  scored_questions bigint,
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
