-- Keep the elevated aggregate query in the non-exposed bioscope_private schema.
-- The public PostgREST function is an invoker-only wrapper; API clients cannot
-- call the definer function directly because bioscope_private is not an exposed API schema.
create or replace function bioscope_private.get_bioscope_learner_stats()
returns table (
  questions_made bigint,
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
  with per_learner as (
    select
      a.user_id,
      pg_catalog.count(*)::bigint as questions_made,
      pg_catalog.sum(a.earned_points)::numeric as earned_points,
      pg_catalog.sum(a.max_points)::numeric as possible_points,
      pg_catalog.sum(a.earned_points) / nullif(pg_catalog.sum(a.max_points), 0) * 100.0 as score_percentage
    from public.bioscope_learner_first_attempts a
    join public.bioscope_learner_profiles p on p.user_id = a.user_id
    group by a.user_id
  ),
  mine as (
    select
      coalesce(p.questions_made, 0)::bigint as questions_made,
      coalesce(p.earned_points, 0)::numeric as earned_points,
      coalesce(p.possible_points, 0)::numeric as possible_points,
      p.score_percentage
    from (select 1) seed
    left join per_learner p on p.user_id = v_user_id
  ),
  peers as (
    select p.*
    from per_learner p
    where p.user_id <> v_user_id
      and p.questions_made >= 10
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
    mine.earned_points,
    mine.possible_points,
    mine.score_percentage,
    case
      when mine.questions_made >= 10 and peer_summary.peer_count >= 10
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

drop function public.get_bioscope_learner_stats();
create function public.get_bioscope_learner_stats()
returns table (
  questions_made bigint,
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
