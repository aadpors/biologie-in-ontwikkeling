-- Store the immutable first scored attempt per learner and question.
create table if not exists public.bioscope_learner_first_attempts (
  user_id uuid not null references auth.users(id) on delete cascade,
  question_id text not null check (char_length(question_id) between 1 and 180),
  earned_points numeric(7,3) not null check (earned_points >= 0),
  max_points numeric(7,3) not null check (max_points > 0),
  attempted_at timestamptz not null default pg_catalog.now(),
  primary key (user_id, question_id),
  check (earned_points <= max_points)
);

comment on table public.bioscope_learner_first_attempts is
  'Immutable first scored attempt per learner and question; stores only awarded and possible points, not answer text.';

alter table public.bioscope_learner_first_attempts enable row level security;
revoke all on public.bioscope_learner_first_attempts from public, anon, authenticated;
grant select, insert on public.bioscope_learner_first_attempts to authenticated;
grant all on public.bioscope_learner_first_attempts to service_role;

drop policy if exists "Learners read their own first attempts" on public.bioscope_learner_first_attempts;
create policy "Learners read their own first attempts"
  on public.bioscope_learner_first_attempts for select to authenticated
  using (
    user_id = (select auth.uid())
    and exists (
      select 1 from public.bioscope_learner_profiles p
      where p.user_id = (select auth.uid())
    )
    and coalesce(((select auth.jwt())->>'is_anonymous')::boolean, true) = false
    and coalesce((select auth.jwt())->'app_metadata'->>'role', '') not in ('admin', 'teacher')
  );

drop policy if exists "Learners insert their own first attempts" on public.bioscope_learner_first_attempts;
create policy "Learners insert their own first attempts"
  on public.bioscope_learner_first_attempts for insert to authenticated
  with check (
    user_id = (select auth.uid())
    and exists (
      select 1 from public.bioscope_learner_profiles p
      where p.user_id = (select auth.uid())
    )
    and coalesce(((select auth.jwt())->>'is_anonymous')::boolean, true) = false
    and coalesce((select auth.jwt())->'app_metadata'->>'role', '') not in ('admin', 'teacher')
  );

-- Aggregate-only RPC: no user_id argument and no peer-level data leaves the database.
create or replace function public.get_bioscope_learner_stats()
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

revoke all on function public.get_bioscope_learner_stats() from public, anon, authenticated;
grant execute on function public.get_bioscope_learner_stats() to authenticated;
