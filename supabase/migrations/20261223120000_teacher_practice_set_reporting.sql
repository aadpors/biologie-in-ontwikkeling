-- Reportage van docentgestuurde oefensets.
-- Leerlingidentiteit is uitsluitend de bestaande pseudonieme BioScope-leerlingcode.
-- First attempts and AI usage are stored per set, separately from personal practice progress.

create table if not exists public.teacher_practice_set_participants (
  id uuid primary key default gen_random_uuid(),
  practice_set_id uuid not null references public.teacher_practice_sets(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  learner_code text not null check (learner_code ~ '^[23456789ABCDEFGHJKLMNPQRSTUVWXYZ]{10}$'),
  started_at timestamptz not null default pg_catalog.now(),
  last_activity_at timestamptz not null default pg_catalog.now(),
  completed_at timestamptz,
  unique (practice_set_id, user_id),
  unique (practice_set_id, id)
);
create index if not exists teacher_practice_set_participants_set_started_idx
  on public.teacher_practice_set_participants(practice_set_id, started_at);

create table if not exists public.teacher_practice_set_progress (
  practice_set_id uuid not null,
  participant_id uuid not null,
  question_id text not null,
  answer jsonb not null default '{}'::jsonb
    check (pg_catalog.jsonb_typeof(answer) = 'object'
      and pg_catalog.octet_length(answer::text) <= 16384),
  self_score smallint check (self_score is null or self_score between 0 and 100),
  answer_model_revealed boolean not null default false,
  updated_at timestamptz not null default pg_catalog.now(),
  primary key (participant_id, question_id),
  foreign key (practice_set_id, participant_id)
    references public.teacher_practice_set_participants(practice_set_id, id) on delete cascade,
  foreign key (practice_set_id, question_id)
    references public.teacher_practice_set_items(practice_set_id, question_id) on delete cascade
);
create index if not exists teacher_practice_set_progress_set_participant_idx
  on public.teacher_practice_set_progress(practice_set_id, participant_id);

create table if not exists public.teacher_practice_set_first_attempts (
  practice_set_id uuid not null,
  participant_id uuid not null,
  question_id text not null,
  first_answer jsonb not null
    check (pg_catalog.jsonb_typeof(first_answer) = 'object'
      and pg_catalog.octet_length(first_answer::text) <= 16384),
  earned_points numeric(7,3) not null check (earned_points >= 0),
  max_points numeric(7,3) not null check (max_points > 0),
  attempted_at timestamptz not null default pg_catalog.now(),
  primary key (participant_id, question_id),
  foreign key (practice_set_id, participant_id)
    references public.teacher_practice_set_participants(practice_set_id, id) on delete cascade,
  foreign key (practice_set_id, question_id)
    references public.teacher_practice_set_items(practice_set_id, question_id) on delete cascade,
  check (earned_points <= max_points)
);
create index if not exists teacher_practice_set_first_attempts_set_participant_idx
  on public.teacher_practice_set_first_attempts(practice_set_id, participant_id);

create table if not exists public.teacher_practice_set_ai_usage (
  practice_set_id uuid not null,
  participant_id uuid not null,
  question_id text not null,
  first_used_at timestamptz not null default pg_catalog.now(),
  primary key (participant_id, question_id),
  foreign key (practice_set_id, participant_id)
    references public.teacher_practice_set_participants(practice_set_id, id) on delete cascade,
  foreign key (practice_set_id, question_id)
    references public.teacher_practice_set_items(practice_set_id, question_id) on delete cascade
);
create index if not exists teacher_practice_set_ai_usage_set_participant_idx
  on public.teacher_practice_set_ai_usage(practice_set_id, participant_id);

alter table public.teacher_practice_set_participants enable row level security;
alter table public.teacher_practice_set_progress enable row level security;
alter table public.teacher_practice_set_first_attempts enable row level security;
alter table public.teacher_practice_set_ai_usage enable row level security;
revoke all on public.teacher_practice_set_participants,
  public.teacher_practice_set_progress,
  public.teacher_practice_set_first_attempts,
  public.teacher_practice_set_ai_usage from public, anon, authenticated;
grant all on public.teacher_practice_set_participants,
  public.teacher_practice_set_progress,
  public.teacher_practice_set_first_attempts,
  public.teacher_practice_set_ai_usage to service_role;
grant usage on schema bioscope_private to authenticated;

-- The canonical exam dataset in the learner module is the only question-content source.
-- Legacy question snapshots remain in the table for compatibility but are no longer returned.
create or replace function bioscope_private.get_public_teacher_practice_set(p_access_code text)
returns jsonb
language plpgsql
stable
security definer
set search_path = ''
as $function$
declare
  v_result jsonb;
begin
  if auth.uid() is null then
    raise exception 'Een actieve leerling- of docentsessie is vereist';
  end if;

  select jsonb_build_object(
    'id', s.id,
    'title', s.title,
    'instructions', s.instructions,
    'settings', s.settings,
    'items', coalesce((
      select jsonb_agg(
        jsonb_build_object('question_id', i.question_id, 'position', i.position)
        order by i.position
      )
      from public.teacher_practice_set_items i
      where i.practice_set_id = s.id
    ), '[]'::jsonb)
  )
  into v_result
  from public.teacher_practice_sets s
  where s.access_code = upper(trim(p_access_code))
    and s.status = 'published'
  limit 1;

  return v_result;
end;
$function$;
revoke all on function bioscope_private.get_public_teacher_practice_set(text) from public, anon, authenticated;
grant execute on function bioscope_private.get_public_teacher_practice_set(text) to authenticated;

create or replace function bioscope_private.start_teacher_practice_set(p_access_code text)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $function$
declare
  v_user_id uuid := auth.uid();
  v_role text := coalesce((auth.jwt())->'app_metadata'->>'role', '');
  v_learner_code text;
  v_set_id uuid;
  v_participant_id uuid;
  v_result jsonb;
begin
  if v_user_id is null
     or coalesce(((auth.jwt())->>'is_anonymous')::boolean, true)
     or v_role in ('admin', 'teacher')
     or not exists (
       select 1 from public.bioscope_learner_profiles p where p.user_id = v_user_id
     ) then
    raise exception 'Log in met je BioScope-leerlingprofiel om een docent-oefenset te starten';
  end if;

  select upper(pg_catalog.split_part(u.email, '@', 1))
    into v_learner_code
  from auth.users u
  where u.id = v_user_id;

  if v_learner_code is null
     or v_learner_code !~ '^[23456789ABCDEFGHJKLMNPQRSTUVWXYZ]{10}$' then
    raise exception 'De pseudonieme leerlingcode kon niet worden gecontroleerd';
  end if;

  select s.id into v_set_id
  from public.teacher_practice_sets s
  where s.access_code = upper(pg_catalog.btrim(p_access_code))
    and s.status = 'published'
  limit 1;

  if v_set_id is null then
    return null;
  end if;

  insert into public.teacher_practice_set_participants(
    practice_set_id, user_id, learner_code
  )
  values(v_set_id, v_user_id, v_learner_code)
  on conflict (practice_set_id, user_id)
  do update set last_activity_at = pg_catalog.now()
  returning id into v_participant_id;

  select jsonb_build_object(
    'id', s.id,
    'title', s.title,
    'instructions', s.instructions,
    'settings', s.settings,
    'learner_code', v_learner_code,
    'items', coalesce((
      select jsonb_agg(
        jsonb_build_object('question_id', i.question_id, 'position', i.position)
        order by i.position
      )
      from public.teacher_practice_set_items i
      where i.practice_set_id = s.id
    ), '[]'::jsonb)
  )
  into v_result
  from public.teacher_practice_sets s
  where s.id = v_set_id and s.status = 'published';

  return v_result;
end;
$function$;

create or replace function bioscope_private.record_teacher_practice_set_progress(
  p_practice_set_id uuid,
  p_question_id text,
  p_answer jsonb,
  p_self_score smallint,
  p_answer_model_revealed boolean
)
returns boolean
language plpgsql
security definer
set search_path = ''
as $function$
declare
  v_user_id uuid := auth.uid();
  v_participant_id uuid;
begin
  if v_user_id is null
     or coalesce(((auth.jwt())->>'is_anonymous')::boolean, true)
     or coalesce((auth.jwt())->'app_metadata'->>'role', '') in ('admin', 'teacher') then
    raise exception 'Een actief BioScope-leerlingprofiel is vereist';
  end if;
  if pg_catalog.jsonb_typeof(p_answer) is distinct from 'object'
     or pg_catalog.octet_length(p_answer::text) > 16384
     or (p_self_score is not null and p_self_score not between 0 and 100) then
    raise exception 'Ongeldige voortgang';
  end if;

  select p.id into v_participant_id
  from public.teacher_practice_set_participants p
  where p.practice_set_id = p_practice_set_id
    and p.user_id = v_user_id;

  if v_participant_id is null
     or not exists (
       select 1 from public.teacher_practice_set_items i
       where i.practice_set_id = p_practice_set_id
         and i.question_id = p_question_id
     ) then
    raise exception 'Oefenset of vraag niet beschikbaar voor deze leerling';
  end if;

  insert into public.teacher_practice_set_progress(
    practice_set_id, participant_id, question_id, answer, self_score, answer_model_revealed
  )
  values(
    p_practice_set_id, v_participant_id, p_question_id, p_answer,
    p_self_score, coalesce(p_answer_model_revealed, false)
  )
  on conflict (participant_id, question_id)
  do update set
    answer = excluded.answer,
    self_score = excluded.self_score,
    answer_model_revealed = excluded.answer_model_revealed,
    updated_at = pg_catalog.now();

  update public.teacher_practice_set_participants
  set
    last_activity_at = pg_catalog.now(),
    completed_at = case
      when (
        select count(*) from public.teacher_practice_set_items i
        where i.practice_set_id = p_practice_set_id
      ) > 0 and (
        select count(*) from public.teacher_practice_set_progress g
        where g.participant_id = v_participant_id
          and (
            nullif(pg_catalog.btrim(g.answer->>'choice'), '') is not null
            or (
              pg_catalog.jsonb_typeof(g.answer->'response') = 'string'
              and nullif(pg_catalog.btrim(g.answer->>'response'), '') is not null
            )
            or (
              pg_catalog.jsonb_typeof(g.answer->'response') = 'array'
              and pg_catalog.jsonb_array_length(g.answer->'response') > 0
              and not exists (
                select 1
                from pg_catalog.jsonb_array_elements_text(
                  case
                    when pg_catalog.jsonb_typeof(g.answer->'response') = 'array'
                    then g.answer->'response'
                    else '[]'::jsonb
                  end
                ) as response_item(value)
                where coalesce(pg_catalog.btrim(response_item.value), '') = ''
              )
            )
          )
      ) >= (
        select count(*) from public.teacher_practice_set_items i
        where i.practice_set_id = p_practice_set_id
      )
      then coalesce(completed_at, pg_catalog.now())
      else completed_at
    end
  where id = v_participant_id;

  return true;
end;
$function$;

create or replace function bioscope_private.record_teacher_practice_set_attempt(
  p_practice_set_id uuid,
  p_question_id text,
  p_answer jsonb,
  p_earned_points numeric,
  p_max_points numeric
)
returns boolean
language plpgsql
security definer
set search_path = ''
as $function$
declare
  v_user_id uuid := auth.uid();
  v_participant_id uuid;
  v_inserted integer := 0;
  v_question_count integer;
  v_attempt_count integer;
begin
  if v_user_id is null
     or coalesce(((auth.jwt())->>'is_anonymous')::boolean, true)
     or coalesce((auth.jwt())->'app_metadata'->>'role', '') in ('admin', 'teacher') then
    raise exception 'Een actief BioScope-leerlingprofiel is vereist';
  end if;
  if pg_catalog.jsonb_typeof(p_answer) is distinct from 'object'
     or pg_catalog.octet_length(p_answer::text) > 16384
     or p_earned_points is null or p_max_points is null
     or p_max_points <= 0 or p_earned_points < 0 or p_earned_points > p_max_points then
    raise exception 'Ongeldige eerste poging';
  end if;

  select p.id into v_participant_id
  from public.teacher_practice_set_participants p
  where p.practice_set_id = p_practice_set_id
    and p.user_id = v_user_id;

  if v_participant_id is null
     or not exists (
       select 1 from public.teacher_practice_set_items i
       where i.practice_set_id = p_practice_set_id
         and i.question_id = p_question_id
     ) then
    raise exception 'Oefenset of vraag niet beschikbaar voor deze leerling';
  end if;

  insert into public.teacher_practice_set_first_attempts(
    practice_set_id, participant_id, question_id, first_answer,
    earned_points, max_points
  )
  values(
    p_practice_set_id, v_participant_id, p_question_id, p_answer,
    p_earned_points, p_max_points
  )
  on conflict (participant_id, question_id) do nothing;
  get diagnostics v_inserted = row_count;

  update public.teacher_practice_set_participants
  set last_activity_at = pg_catalog.now()
  where id = v_participant_id;

  select count(*) into v_question_count
  from public.teacher_practice_set_items i
  where i.practice_set_id = p_practice_set_id;

  select count(*) into v_attempt_count
  from public.teacher_practice_set_first_attempts a
  where a.participant_id = v_participant_id;

  if v_question_count > 0 and v_attempt_count >= v_question_count then
    update public.teacher_practice_set_participants
    set completed_at = coalesce(completed_at, pg_catalog.now())
    where id = v_participant_id;
  end if;

  return v_inserted > 0;
end;
$function$;

create or replace function bioscope_private.record_teacher_practice_set_ai_use(
  p_practice_set_id uuid,
  p_question_id text
)
returns boolean
language plpgsql
security definer
set search_path = ''
as $function$
declare
  v_user_id uuid := auth.uid();
  v_participant_id uuid;
  v_inserted integer := 0;
begin
  if v_user_id is null
     or coalesce(((auth.jwt())->>'is_anonymous')::boolean, true)
     or coalesce((auth.jwt())->'app_metadata'->>'role', '') in ('admin', 'teacher') then
    raise exception 'Een actief BioScope-leerlingprofiel is vereist';
  end if;

  select p.id into v_participant_id
  from public.teacher_practice_set_participants p
  where p.practice_set_id = p_practice_set_id
    and p.user_id = v_user_id;

  if v_participant_id is null
     or not exists (
       select 1 from public.teacher_practice_set_items i
       where i.practice_set_id = p_practice_set_id
         and i.question_id = p_question_id
     ) then
    raise exception 'Oefenset of vraag niet beschikbaar voor deze leerling';
  end if;

  insert into public.teacher_practice_set_ai_usage(
    practice_set_id, participant_id, question_id
  )
  values(p_practice_set_id, v_participant_id, p_question_id)
  on conflict (participant_id, question_id) do nothing;
  get diagnostics v_inserted = row_count;

  update public.teacher_practice_set_participants
  set last_activity_at = pg_catalog.now()
  where id = v_participant_id;

  return v_inserted > 0;
end;
$function$;

create or replace function bioscope_private.get_teacher_practice_set_report(p_practice_set_id uuid)
returns jsonb
language plpgsql
stable
security definer
set search_path = ''
as $function$
declare
  v_result jsonb;
begin
  if auth.uid() is null or not public.is_bioscope_teacher() then
    raise exception 'Een bevoegd BioScope-docentenaccount is vereist';
  end if;

  if not exists (
    select 1 from public.teacher_practice_sets s
    where s.id = p_practice_set_id
      and s.owner_id = auth.uid()
      and s.status = 'published'
  ) then
    raise exception 'Oefenset niet gevonden of geen toegang';
  end if;

  select jsonb_build_object(
    'set', jsonb_build_object(
      'id', s.id,
      'title', s.title,
      'instructions', s.instructions,
      'question_count', (
        select count(*) from public.teacher_practice_set_items i
        where i.practice_set_id = s.id
      ),
      'questions', coalesce((
        select jsonb_agg(
          jsonb_build_object('question_id', i.question_id, 'position', i.position)
          order by i.position
        )
        from public.teacher_practice_set_items i
        where i.practice_set_id = s.id
      ), '[]'::jsonb)
    ),
    'participants', coalesce((
      select jsonb_agg(jsonb_build_object(
        'learner_code', p.learner_code,
        'started_at', p.started_at,
        'last_activity_at', p.last_activity_at,
        'completed_at', p.completed_at,
        'answered_count', (
          select count(*) from public.teacher_practice_set_progress g
          where g.participant_id = p.id and (
            nullif(pg_catalog.btrim(g.answer->>'choice'), '') is not null
            or (
              pg_catalog.jsonb_typeof(g.answer->'response') = 'string'
              and nullif(pg_catalog.btrim(g.answer->>'response'), '') is not null
            )
            or (
              pg_catalog.jsonb_typeof(g.answer->'response') = 'array'
              and pg_catalog.jsonb_array_length(g.answer->'response') > 0
              and not exists (
                select 1
                from pg_catalog.jsonb_array_elements_text(
                  case
                    when pg_catalog.jsonb_typeof(g.answer->'response') = 'array'
                    then g.answer->'response'
                    else '[]'::jsonb
                  end
                ) as response_item(value)
                where coalesce(pg_catalog.btrim(response_item.value), '') = ''
              )
            )
          )
        ),
        'attempted_count', (
          select count(*) from public.teacher_practice_set_first_attempts a
          where a.participant_id = p.id
        ),
        'ai_used_count', (
          select count(*) from public.teacher_practice_set_ai_usage u
          where u.participant_id = p.id
        ),
        'earned_points', coalesce((
          select sum(a.earned_points) from public.teacher_practice_set_first_attempts a
          where a.participant_id = p.id
        ), 0),
        'possible_points', coalesce((
          select sum(a.max_points) from public.teacher_practice_set_first_attempts a
          where a.participant_id = p.id
        ), 0),
        'attempts', coalesce((
          select jsonb_agg(jsonb_build_object(
            'question_id', a.question_id,
            'answer', a.first_answer,
            'earned_points', a.earned_points,
            'max_points', a.max_points,
            'attempted_at', a.attempted_at,
            'ai_used_at', u.first_used_at,
            'ai_used_before_first_attempt', coalesce(u.first_used_at < a.attempted_at, false)
          ) order by i.position)
          from public.teacher_practice_set_first_attempts a
          join public.teacher_practice_set_items i
            on i.practice_set_id = a.practice_set_id and i.question_id = a.question_id
          left join public.teacher_practice_set_ai_usage u
            on u.practice_set_id = a.practice_set_id
            and u.participant_id = a.participant_id
            and u.question_id = a.question_id
          where a.participant_id = p.id
        ), '[]'::jsonb),
        'ai_uses', coalesce((
          select jsonb_agg(jsonb_build_object(
            'question_id', u.question_id,
            'first_used_at', u.first_used_at,
            'used_before_first_attempt', coalesce(
              a.attempted_at is null or u.first_used_at < a.attempted_at, true
            )
          ) order by i.position)
          from public.teacher_practice_set_ai_usage u
          join public.teacher_practice_set_items i
            on i.practice_set_id = u.practice_set_id and i.question_id = u.question_id
          left join public.teacher_practice_set_first_attempts a
            on a.practice_set_id = u.practice_set_id
            and a.participant_id = u.participant_id
            and a.question_id = u.question_id
          where u.participant_id = p.id
        ), '[]'::jsonb)
      ) order by p.started_at)
      from public.teacher_practice_set_participants p
      where p.practice_set_id = s.id
    ), '[]'::jsonb)
  )
  into v_result
  from public.teacher_practice_sets s
  where s.id = p_practice_set_id
    and s.owner_id = auth.uid()
    and s.status = 'published';

  return v_result;
end;
$function$;

revoke all on function bioscope_private.start_teacher_practice_set(text) from public, anon, authenticated;
revoke all on function bioscope_private.record_teacher_practice_set_progress(uuid, text, jsonb, smallint, boolean) from public, anon, authenticated;
revoke all on function bioscope_private.record_teacher_practice_set_attempt(uuid, text, jsonb, numeric, numeric) from public, anon, authenticated;
revoke all on function bioscope_private.record_teacher_practice_set_ai_use(uuid, text) from public, anon, authenticated;
revoke all on function bioscope_private.get_teacher_practice_set_report(uuid) from public, anon, authenticated;
grant execute on function bioscope_private.start_teacher_practice_set(text) to authenticated;
grant execute on function bioscope_private.record_teacher_practice_set_progress(uuid, text, jsonb, smallint, boolean) to authenticated;
grant execute on function bioscope_private.record_teacher_practice_set_attempt(uuid, text, jsonb, numeric, numeric) to authenticated;
grant execute on function bioscope_private.record_teacher_practice_set_ai_use(uuid, text) to authenticated;
grant execute on function bioscope_private.get_teacher_practice_set_report(uuid) to authenticated;

create or replace function public.start_teacher_practice_set(p_access_code text)
returns jsonb
language sql
security invoker
set search_path = ''
as $function$
  select bioscope_private.start_teacher_practice_set($1);
$function$;
create or replace function public.record_teacher_practice_set_progress(
  p_practice_set_id uuid, p_question_id text, p_answer jsonb,
  p_self_score smallint, p_answer_model_revealed boolean
)
returns boolean
language sql
security invoker
set search_path = ''
as $function$
  select bioscope_private.record_teacher_practice_set_progress(
    $1, $2, $3, $4, $5
  );
$function$;
create or replace function public.record_teacher_practice_set_attempt(
  p_practice_set_id uuid, p_question_id text, p_answer jsonb,
  p_earned_points numeric, p_max_points numeric
)
returns boolean
language sql
security invoker
set search_path = ''
as $function$
  select bioscope_private.record_teacher_practice_set_attempt(
    $1, $2, $3, $4, $5
  );
$function$;
create or replace function public.record_teacher_practice_set_ai_use(
  p_practice_set_id uuid, p_question_id text
)
returns boolean
language sql
security invoker
set search_path = ''
as $function$
  select bioscope_private.record_teacher_practice_set_ai_use($1, $2);
$function$;
create or replace function public.get_teacher_practice_set_report(p_practice_set_id uuid)
returns jsonb
language sql
stable
security invoker
set search_path = ''
as $function$
  select bioscope_private.get_teacher_practice_set_report($1);
$function$;

revoke all on function public.start_teacher_practice_set(text) from public, anon;
revoke all on function public.record_teacher_practice_set_progress(uuid, text, jsonb, smallint, boolean) from public, anon;
revoke all on function public.record_teacher_practice_set_attempt(uuid, text, jsonb, numeric, numeric) from public, anon;
revoke all on function public.record_teacher_practice_set_ai_use(uuid, text) from public, anon;
revoke all on function public.get_teacher_practice_set_report(uuid) from public, anon;
grant execute on function public.start_teacher_practice_set(text) to authenticated;
grant execute on function public.record_teacher_practice_set_progress(uuid, text, jsonb, smallint, boolean) to authenticated;
grant execute on function public.record_teacher_practice_set_attempt(uuid, text, jsonb, numeric, numeric) to authenticated;
grant execute on function public.record_teacher_practice_set_ai_use(uuid, text) to authenticated;
grant execute on function public.get_teacher_practice_set_report(uuid) to authenticated;
