-- BioScope: beveiligde docenttoetsen en leerlingafname
create table if not exists public.teacher_assessments (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references auth.users(id) on delete cascade,
  title text not null check (char_length(title) between 1 and 180),
  instructions text not null default '',
  status text not null default 'draft' check (status in ('draft','published','archived')),
  access_code text unique,
  settings jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  published_at timestamptz,
  check ((status = 'draft' and access_code is null) or (status <> 'draft' and access_code is not null))
);

create table if not exists public.teacher_assessment_items (
  id uuid primary key default gen_random_uuid(),
  assessment_id uuid not null references public.teacher_assessments(id) on delete cascade,
  position integer not null check (position > 0),
  question_id text not null,
  question_snapshot jsonb not null,
  answer_key jsonb not null default '{}'::jsonb,
  max_points numeric(7,2) not null default 0 check (max_points >= 0),
  unique (assessment_id, position),
  unique (assessment_id, question_id)
);

create table if not exists public.teacher_assessment_attempts (
  id uuid primary key default gen_random_uuid(),
  assessment_id uuid not null references public.teacher_assessments(id) on delete cascade,
  participant_name text not null check (char_length(participant_name) between 1 and 80),
  answers jsonb not null default '{}'::jsonb,
  automatic_points numeric(7,2) not null default 0,
  max_automatic_points numeric(7,2) not null default 0,
  max_points numeric(7,2) not null default 0,
  manual_points numeric(7,2) not null default 0 check (manual_points >= 0),
  teacher_feedback text not null default '',
  reviewed_at timestamptz,
  submitted_at timestamptz not null default now(),
  started_at timestamptz not null default now()
);
create index if not exists teacher_assessments_owner_updated_idx on public.teacher_assessments(owner_id, updated_at desc);
create index if not exists teacher_assessment_items_assessment_position_idx on public.teacher_assessment_items(assessment_id, position);
create index if not exists teacher_assessment_attempts_assessment_submitted_idx on public.teacher_assessment_attempts(assessment_id, submitted_at desc);

alter table public.teacher_assessments enable row level security;
alter table public.teacher_assessment_items enable row level security;
alter table public.teacher_assessment_attempts enable row level security;

create or replace function public.is_bioscope_teacher()
returns boolean
language sql stable set search_path = public, pg_temp
as $$
  select coalesce((auth.jwt() -> 'app_metadata' ->> 'role') in ('admin','teacher'), false);
$$;
revoke all on function public.is_bioscope_teacher() from public, anon;
grant execute on function public.is_bioscope_teacher() to authenticated;
drop policy if exists "Teachers manage their own assessments" on public.teacher_assessments;
create policy "Teachers manage their own assessments" on public.teacher_assessments
  for all to authenticated using (owner_id = auth.uid() and public.is_bioscope_teacher()) with check (owner_id = auth.uid() and public.is_bioscope_teacher());

drop policy if exists "Teachers read their own assessment items" on public.teacher_assessment_items;
create policy "Teachers read their own assessment items" on public.teacher_assessment_items
  for select to authenticated using (
    exists (select 1 from public.teacher_assessments a where a.id = assessment_id and a.owner_id = auth.uid() and public.is_bioscope_teacher())
  );
drop policy if exists "Teachers manage items in their own drafts" on public.teacher_assessment_items;
create policy "Teachers manage items in their own drafts" on public.teacher_assessment_items
  for all to authenticated using (
    exists (select 1 from public.teacher_assessments a where a.id = assessment_id and a.owner_id = auth.uid() and public.is_bioscope_teacher() and a.status = 'draft')
  ) with check (
    exists (select 1 from public.teacher_assessments a where a.id = assessment_id and a.owner_id = auth.uid() and public.is_bioscope_teacher() and a.status = 'draft')
  );

drop policy if exists "Teachers read attempts for their assessments" on public.teacher_assessment_attempts;
create policy "Teachers read attempts for their assessments" on public.teacher_assessment_attempts
  for select to authenticated using (
    exists (select 1 from public.teacher_assessments a where a.id = assessment_id and a.owner_id = auth.uid() and public.is_bioscope_teacher())
  );
drop policy if exists "Teachers grade attempts for their assessments" on public.teacher_assessment_attempts;
create policy "Teachers grade attempts for their assessments" on public.teacher_assessment_attempts
  for update to authenticated using (
    exists (select 1 from public.teacher_assessments a where a.id = assessment_id and a.owner_id = auth.uid() and public.is_bioscope_teacher())
  ) with check (
    exists (select 1 from public.teacher_assessments a where a.id = assessment_id and a.owner_id = auth.uid() and public.is_bioscope_teacher())
    and manual_points <= max_points - max_automatic_points
  );

create or replace function public.create_teacher_assessment(
  p_title text, p_instructions text, p_settings jsonb, p_items jsonb
) returns jsonb
language plpgsql security definer set search_path = public, pg_temp
as $$
declare
  v_owner uuid := auth.uid();
  v_id uuid;
  v_item jsonb;
  v_position integer := 0;
  v_count integer := 0;
begin
  if v_owner is null or not public.is_bioscope_teacher() then raise exception 'Een bevoegd BioScope-docentenaccount is vereist'; end if;
  if coalesce(char_length(trim(p_title)),0) not between 1 and 180 then raise exception 'Geef de toets een titel'; end if;
  if jsonb_typeof(p_items) <> 'array' or jsonb_array_length(p_items) not between 1 and 100 then
    raise exception 'Een toets bevat minimaal 1 en maximaal 100 vragen';
  end if;
  insert into public.teacher_assessments(owner_id,title,instructions,settings)
  values(v_owner,trim(p_title),coalesce(p_instructions,''),coalesce(p_settings,'{}'::jsonb))
  returning id into v_id;
  for v_item in select value from jsonb_array_elements(p_items) loop
    v_position := v_position + 1;
    if coalesce(v_item->>'question_id','') = '' then raise exception 'Vraag zonder ID'; end if;
    insert into public.teacher_assessment_items(assessment_id,position,question_id,question_snapshot,answer_key,max_points)
    values(
      v_id,v_position,v_item->>'question_id',
      coalesce(v_item->'question','{}'::jsonb) - 'answerText' - 'correctAnswerLetter' - 'cvMaxPoints' - 'opgavenMaxPoints',
      coalesce(v_item->'answer_key','{}'::jsonb),
      greatest(0,coalesce((v_item->>'max_points')::numeric,0))
    );
    v_count := v_count + 1;
  end loop;
  return jsonb_build_object('id',v_id,'status','draft','question_count',v_count);
end;
$$;

create or replace function public.publish_teacher_assessment(p_assessment_id uuid)
returns jsonb
language plpgsql security definer set search_path = public, pg_temp
as $$
declare
  v_code text;
  v_count integer;
begin
  if auth.uid() is null or not public.is_bioscope_teacher() then raise exception 'Een bevoegd BioScope-docentenaccount is vereist'; end if;
  select count(*) into v_count from public.teacher_assessment_items i
  join public.teacher_assessments a on a.id=i.assessment_id
  where a.id=p_assessment_id and a.owner_id=auth.uid() and a.status='draft';
  if v_count < 1 then raise exception 'Toets niet gevonden of bevat geen vragen'; end if;
  v_code := upper(substr(encode(gen_random_bytes(8),'hex'),1,12));
  update public.teacher_assessments
  set status='published', access_code=v_code, published_at=now(), updated_at=now()
  where id=p_assessment_id and owner_id=auth.uid() and status='draft';
  if not found then raise exception 'Toets kan niet worden gepubliceerd'; end if;
  return jsonb_build_object('id',p_assessment_id,'access_code',v_code,'status','published');
end;
$$;

create or replace function public.get_public_teacher_assessment(p_access_code text)
returns jsonb
language sql stable security definer set search_path = public, pg_temp
as $$
  select jsonb_build_object(
    'id',a.id,'title',a.title,'instructions',a.instructions,'settings',a.settings,
    'items',coalesce((
      select jsonb_agg(jsonb_build_object('question_id',i.question_id,'position',i.position,'max_points',i.max_points,'question',i.question_snapshot) order by i.position)
      from public.teacher_assessment_items i where i.assessment_id=a.id
    ),'[]'::jsonb)
  )
  from public.teacher_assessments a
  where a.access_code=upper(trim(p_access_code)) and a.status='published'
  limit 1;
$$;

create or replace function public.submit_teacher_assessment(
  p_access_code text, p_participant_name text, p_answers jsonb
) returns jsonb
language plpgsql security definer set search_path = public, pg_temp
as $$
declare
  v_assessment_id uuid;
  v_attempt_id uuid;
  v_item record;
  v_answer text;
  v_auto numeric(7,2) := 0;
  v_max_auto numeric(7,2) := 0;
  v_total_max numeric(7,2) := 0;
  v_pending boolean := false;
begin
  if coalesce(char_length(trim(p_participant_name)),0) not between 1 and 80 then raise exception 'Vul een naam of herkenbare code in'; end if;
  if jsonb_typeof(p_answers) <> 'object' then raise exception 'Antwoorden ontbreken'; end if;
  select id into v_assessment_id from public.teacher_assessments
  where access_code=upper(trim(p_access_code)) and status='published';
  if v_assessment_id is null then raise exception 'Deze toetscode is ongeldig of niet meer actief'; end if;
  for v_item in
    select i.question_id,i.answer_key,i.max_points,i.question_snapshot
    from public.teacher_assessment_items i where i.assessment_id=v_assessment_id
  loop
    v_total_max := v_total_max + v_item.max_points;
    if coalesce(v_item.question_snapshot->>'interactionType','')='meerkeuze'
      and coalesce(v_item.answer_key->>'correctAnswerLetter','') <> '' then
      v_max_auto := v_max_auto + v_item.max_points;
      v_answer := upper(trim(coalesce(p_answers->>v_item.question_id,'')));
      if v_answer = upper(v_item.answer_key->>'correctAnswerLetter') then v_auto := v_auto + v_item.max_points; end if;
    elsif coalesce(p_answers->>v_item.question_id,'') <> '' then
      v_pending := true;
    end if;
  end loop;
  insert into public.teacher_assessment_attempts(assessment_id,participant_name,answers,automatic_points,max_automatic_points,max_points)
  values(v_assessment_id,trim(p_participant_name),p_answers,v_auto,v_max_auto,v_total_max)
  returning id into v_attempt_id;
  return jsonb_build_object('attempt_id',v_attempt_id,'automatic_points',v_auto,'max_automatic_points',v_max_auto,'max_points',v_total_max,'needs_teacher_review',v_pending);
end;
$$;

revoke all on function public.create_teacher_assessment(text,text,jsonb,jsonb) from public, anon;
revoke all on function public.publish_teacher_assessment(uuid) from public, anon;
revoke all on function public.get_public_teacher_assessment(text) from public;
revoke all on function public.submit_teacher_assessment(text,text,jsonb) from public;
grant execute on function public.create_teacher_assessment(text,text,jsonb,jsonb) to authenticated;
grant execute on function public.publish_teacher_assessment(uuid) to authenticated;
grant execute on function public.get_public_teacher_assessment(text) to anon, authenticated;
grant execute on function public.submit_teacher_assessment(text,text,jsonb) to anon, authenticated;
