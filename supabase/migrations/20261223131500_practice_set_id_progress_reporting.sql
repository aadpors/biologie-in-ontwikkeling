-- BioScope: ID-only practice sets, participant progress, immutable first attempts and set-scoped AI-use reporting.
-- The legacy snapshot columns remain for compatibility, but are cleared and no longer populated or returned.

create or replace function public.create_teacher_practice_set(
 p_title text,p_instructions text,p_settings jsonb,p_items jsonb
)
returns jsonb language plpgsql security definer set search_path='' as $fn$
declare v_owner uuid:=auth.uid();v_id uuid;v_item jsonb;v_pos integer:=0;v_count integer:=0;
begin
 if v_owner is null or not public.is_bioscope_teacher() then raise exception 'Een bevoegd BioScope-docentenaccount is vereist'; end if;
 if coalesce(char_length(trim(p_title)),0) not between 1 and 180 then raise exception 'Geef de oefenset een naam'; end if;
 if jsonb_typeof(p_items) is distinct from 'array' then raise exception 'Een oefenset bevat minimaal 1 en maximaal 100 vragen'; end if;
 if jsonb_array_length(p_items) not between 1 and 100 then raise exception 'Een oefenset bevat minimaal 1 en maximaal 100 vragen'; end if;
 insert into public.teacher_practice_sets(owner_id,title,instructions,settings)
 values(v_owner,trim(p_title),coalesce(p_instructions,''),coalesce(p_settings,'{}'::jsonb)) returning id into v_id;
 for v_item in select value from jsonb_array_elements(p_items) loop
  v_pos:=v_pos+1;
  if coalesce(v_item->>'question_id','')='' then raise exception 'Vraag zonder ID'; end if;
  insert into public.teacher_practice_set_items(practice_set_id,position,question_id,question_snapshot,feedback)
  values(v_id,v_pos,v_item->>'question_id','{}'::jsonb,'{}'::jsonb);
  v_count:=v_count+1;
 end loop;
 return jsonb_build_object('id',v_id,'status','draft','question_count',v_count);
end; $fn$;

create or replace function public.update_teacher_practice_set(
 p_practice_set_id uuid,p_title text,p_instructions text,p_settings jsonb,p_items jsonb
)
returns jsonb language plpgsql security definer set search_path='' as $fn$
declare v_owner uuid:=auth.uid();v_item jsonb;v_pos integer:=0;v_count integer:=0;v_status text;
begin
 if v_owner is null or not public.is_bioscope_teacher() then raise exception 'Een bevoegd BioScope-docentenaccount is vereist'; end if;
 if coalesce(char_length(trim(p_title)),0) not between 1 and 180 then raise exception 'Geef de oefenset een naam'; end if;
 if jsonb_typeof(p_items) is distinct from 'array' or jsonb_array_length(p_items) not between 1 and 100 then raise exception 'Een oefenset bevat minimaal 1 en maximaal 100 vragen'; end if;
 update public.teacher_practice_sets
 set title=trim(p_title),instructions=coalesce(p_instructions,''),settings=coalesce(p_settings,'{}'::jsonb),updated_at=now()
 where id=p_practice_set_id and owner_id=v_owner and status in ('draft','published')
 returning status into v_status;
 if not found then raise exception 'Oefenset niet gevonden of niet meer bewerkbaar'; end if;
 delete from public.teacher_practice_set_items where practice_set_id=p_practice_set_id;
 for v_item in select value from jsonb_array_elements(p_items) loop
  v_pos:=v_pos+1;
  if coalesce(v_item->>'question_id','')='' then raise exception 'Vraag zonder ID'; end if;
  insert into public.teacher_practice_set_items(practice_set_id,position,question_id,question_snapshot,feedback)
  values(p_practice_set_id,v_pos,v_item->>'question_id','{}'::jsonb,'{}'::jsonb);
  v_count:=v_count+1;
 end loop;
 return jsonb_build_object('id',p_practice_set_id,'status',v_status,'question_count',v_count);
end; $fn$;

-- Er worden voortaan uitsluitend vraag-ID's bewaard. De oude kolommen blijven leeg
-- zodat bestaande clients en historische schema-afhankelijkheden niet breken.
update public.teacher_practice_set_items
set question_snapshot='{}'::jsonb, feedback='{}'::jsonb
where question_snapshot <> '{}'::jsonb or feedback <> '{}'::jsonb;

create or replace function bioscope_private.get_public_teacher_practice_set(p_access_code text)
returns jsonb language plpgsql stable security definer set search_path='' as $fn$
declare v_result jsonb;
begin
 if auth.uid() is null then raise exception 'Een actieve leerling- of docentsessie is vereist'; end if;
 select jsonb_build_object(
  'id',s.id,'title',s.title,'instructions',s.instructions,'settings',s.settings,
  'items',coalesce((select jsonb_agg(jsonb_build_object('question_id',i.question_id,'position',i.position) order by i.position)
   from public.teacher_practice_set_items i where i.practice_set_id=s.id),'[]'::jsonb))
 into v_result
 from public.teacher_practice_sets s
 where s.access_code=upper(trim(p_access_code)) and s.status='published'
 limit 1;
 return v_result;
end; $fn$;
revoke all on function bioscope_private.get_public_teacher_practice_set(text) from public;
grant execute on function bioscope_private.get_public_teacher_practice_set(text) to anon,authenticated;

create table if not exists public.teacher_practice_set_participants (
 id uuid primary key default gen_random_uuid(),
 practice_set_id uuid not null references public.teacher_practice_sets(id) on delete cascade,
 participant_token uuid not null,
 user_id uuid not null references auth.users(id) on delete cascade,
 participant_code text not null,
 started_at timestamptz not null default now(),
 last_seen_at timestamptz not null default now(),
 completed_at timestamptz,
 unique(practice_set_id,participant_token),
 unique(practice_set_id,participant_code)
);
create index if not exists teacher_practice_set_participants_set_started_idx
 on public.teacher_practice_set_participants(practice_set_id,started_at);
create index if not exists teacher_practice_set_participants_user_idx
 on public.teacher_practice_set_participants(user_id,practice_set_id);

create table if not exists public.teacher_practice_set_question_metrics (
 participant_id uuid not null references public.teacher_practice_set_participants(id) on delete cascade,
 question_id text not null check(char_length(question_id) between 1 and 180),
 first_answer jsonb not null default '{}'::jsonb,
 first_attempt_at timestamptz,
 earned_points numeric(7,3),
 max_points numeric(7,3),
 ai_use_count integer not null default 0 check(ai_use_count>=0),
 first_ai_used_at timestamptz,
 last_ai_used_at timestamptz,
 primary key(participant_id,question_id),
 check(earned_points is null or earned_points>=0),
 check(max_points is null or max_points>0),
 check(earned_points is null or max_points is null or earned_points<=max_points)
);
create index if not exists teacher_practice_set_question_metrics_question_idx
 on public.teacher_practice_set_question_metrics(question_id,participant_id);

alter table public.teacher_practice_set_participants enable row level security;
alter table public.teacher_practice_set_question_metrics enable row level security;
revoke all on public.teacher_practice_set_participants,public.teacher_practice_set_question_metrics from public,anon,authenticated;
grant all on public.teacher_practice_set_participants,public.teacher_practice_set_question_metrics to service_role;

create or replace function bioscope_private.open_teacher_practice_set(p_access_code text,p_participant_token uuid)
returns jsonb language plpgsql security definer set search_path='' as $fn$
declare v_user uuid:=auth.uid();v_set public.teacher_practice_sets%rowtype;v_participant_id uuid;v_participant_code text;
begin
 if v_user is null then raise exception 'Een actieve leerlingaanmelding is vereist'; end if;
 if coalesce((auth.jwt()->'app_metadata'->>'role'),'') in ('admin','teacher') then raise exception 'Een leerlingaanmelding is vereist'; end if;
 if p_participant_token is null then raise exception 'Een geldige deelnemersessie is vereist'; end if;
 select * into v_set from public.teacher_practice_sets
 where access_code=upper(trim(coalesce(p_access_code,''))) and status='published' limit 1;
 if not found then return null; end if;
 insert into public.teacher_practice_set_participants(practice_set_id,participant_token,user_id,participant_code)
 values(v_set.id,p_participant_token,v_user,upper(substr(replace(gen_random_uuid()::text,'-',''),1,8)))
 on conflict(practice_set_id,participant_token) do update
 set user_id=excluded.user_id,last_seen_at=now()
 returning id,participant_code into v_participant_id,v_participant_code;
 return jsonb_build_object(
  'id',v_set.id,'title',v_set.title,'instructions',v_set.instructions,'settings',v_set.settings,
  'participant_code',v_participant_code,
  'question_ids',coalesce((select jsonb_agg(i.question_id order by i.position)
    from public.teacher_practice_set_items i where i.practice_set_id=v_set.id),'[]'::jsonb));
end; $fn$;
revoke all on function bioscope_private.open_teacher_practice_set(text,uuid) from public,anon,authenticated;
grant usage on schema bioscope_private to authenticated;
grant execute on function bioscope_private.open_teacher_practice_set(text,uuid) to authenticated;

create or replace function bioscope_private.record_teacher_practice_set_attempt(
 p_practice_set_id uuid,p_participant_token uuid,p_question_id text,p_first_answer jsonb,p_earned_points numeric,p_max_points numeric
)
returns jsonb language plpgsql security definer set search_path='' as $fn$
declare v_user uuid:=auth.uid();v_participant_id uuid;v_answer jsonb;v_attempt_count integer;v_question_count integer;
begin
 if v_user is null or coalesce((auth.jwt()->'app_metadata'->>'role'),'') in ('admin','teacher') then
  raise exception 'Een leerlingaanmelding is vereist';
 end if;
 if p_practice_set_id is null or p_participant_token is null or coalesce(p_question_id,'')='' then
  raise exception 'Ongeldige oefensetpoging';
 end if;
 if p_max_points is null or p_max_points<=0 or p_max_points>100
   or (p_earned_points is not null and (p_earned_points<0 or p_earned_points>p_max_points)) then
  raise exception 'Ongeldige score';
 end if;
 select id into v_participant_id
 from public.teacher_practice_set_participants
 where practice_set_id=p_practice_set_id and participant_token=p_participant_token
 for update;
 if not found then raise exception 'Deelnemersessie niet gevonden'; end if;
 if not exists(select 1 from public.teacher_practice_sets s
   join public.teacher_practice_set_items i on i.practice_set_id=s.id
   where s.id=p_practice_set_id and s.status='published' and i.question_id=p_question_id) then
  raise exception 'Vraag hoort niet bij deze gedeelde oefenset';
 end if;
 -- Sla geen vrije antwoordtekst op. Alleen meerkeuze/gesloten keuzes of de constatering
 -- dat een open antwoord is ingevuld, komen in de docentrapportage terecht.
 if p_first_answer->>'type'='meerkeuze' and p_first_answer->>'choice' ~ '^[A-F]$' then
  v_answer:=jsonb_build_object('type','meerkeuze','choice',p_first_answer->>'choice');
 elsif p_first_answer->>'type'='gesloten' and jsonb_typeof(p_first_answer->'response')='array'
   and jsonb_array_length(p_first_answer->'response') between 1 and 20
   and not exists(select 1 from jsonb_array_elements(p_first_answer->'response') as item(value)
     where jsonb_typeof(item.value)<>'string' or char_length(item.value#>>'{}')>40) then
  v_answer:=jsonb_build_object('type','gesloten','response',p_first_answer->'response');
 else
  v_answer:=jsonb_build_object('type','open','answered',true);
 end if;
 update public.teacher_practice_set_participants
 set user_id=v_user,last_seen_at=now()
 where id=v_participant_id;
 insert into public.teacher_practice_set_question_metrics(
  participant_id,question_id,first_answer,first_attempt_at,earned_points,max_points
 ) values(v_participant_id,p_question_id,v_answer,now(),p_earned_points,p_max_points)
 on conflict(participant_id,question_id) do update
 set first_attempt_at=coalesce(public.teacher_practice_set_question_metrics.first_attempt_at,excluded.first_attempt_at),
     first_answer=case when public.teacher_practice_set_question_metrics.first_attempt_at is null then excluded.first_answer else public.teacher_practice_set_question_metrics.first_answer end,
     earned_points=coalesce(public.teacher_practice_set_question_metrics.earned_points,excluded.earned_points),
     max_points=coalesce(public.teacher_practice_set_question_metrics.max_points,excluded.max_points);
 select count(*) into v_attempt_count from public.teacher_practice_set_question_metrics
 where participant_id=v_participant_id and first_attempt_at is not null;
 select count(*) into v_question_count from public.teacher_practice_set_items
 where practice_set_id=p_practice_set_id;
 update public.teacher_practice_set_participants
 set completed_at=case when v_attempt_count>=v_question_count then coalesce(completed_at,now()) else null end,
     last_seen_at=now()
 where id=v_participant_id;
 return jsonb_build_object('saved',true,'attempted_questions',v_attempt_count,'question_count',v_question_count);
end; $fn$;
revoke all on function bioscope_private.record_teacher_practice_set_attempt(uuid,uuid,text,jsonb,numeric,numeric) from public,anon,authenticated;
grant execute on function bioscope_private.record_teacher_practice_set_attempt(uuid,uuid,text,jsonb,numeric,numeric) to authenticated;

create or replace function public.open_teacher_practice_set(p_access_code text,p_participant_token uuid)
returns jsonb language sql stable security invoker set search_path='' as $fn$
 select bioscope_private.open_teacher_practice_set($1,$2);
$fn$;
revoke all on function public.open_teacher_practice_set(text,uuid) from public,anon;
grant execute on function public.open_teacher_practice_set(text,uuid) to authenticated;

create or replace function public.record_teacher_practice_set_attempt(
 p_practice_set_id uuid,p_participant_token uuid,p_question_id text,p_first_answer jsonb,p_earned_points numeric,p_max_points numeric
)
returns jsonb language sql volatile security invoker set search_path='' as $fn$
 select bioscope_private.record_teacher_practice_set_attempt($1,$2,$3,$4,$5,$6);
$fn$;
revoke all on function public.record_teacher_practice_set_attempt(uuid,uuid,text,jsonb,numeric,numeric) from public,anon;
grant execute on function public.record_teacher_practice_set_attempt(uuid,uuid,text,jsonb,numeric,numeric) to authenticated;

create or replace function bioscope_private.record_bioscope_ai_assistance_in_set(
 p_user_id uuid,p_question_id text,p_practice_set_id uuid,p_participant_token uuid
)
returns boolean language plpgsql security definer set search_path='' as $fn$
declare v_before boolean;v_participant_id uuid;
begin
 if auth.role() is distinct from 'service_role' then raise exception 'Trusted AI backend required'; end if;
 if p_user_id is null or p_practice_set_id is null or p_participant_token is null then raise exception 'A valid set participant is required'; end if;
 select p.id into v_participant_id
 from public.teacher_practice_set_participants p
 join public.teacher_practice_sets s on s.id=p.practice_set_id
 join public.teacher_practice_set_items i on i.practice_set_id=s.id and i.question_id=p_question_id
 where p.practice_set_id=p_practice_set_id and p.participant_token=p_participant_token and s.status='published';
 if not found then raise exception 'Set participant or selected question not found'; end if;
 v_before:=bioscope_private.record_bioscope_ai_assistance(p_user_id,p_question_id);
 update public.teacher_practice_set_participants
 set user_id=p_user_id,last_seen_at=now()
 where id=v_participant_id;
 insert into public.teacher_practice_set_question_metrics(participant_id,question_id,ai_use_count,first_ai_used_at,last_ai_used_at)
 values(v_participant_id,p_question_id,1,now(),now())
 on conflict(participant_id,question_id) do update
 set ai_use_count=public.teacher_practice_set_question_metrics.ai_use_count+1,
     first_ai_used_at=coalesce(public.teacher_practice_set_question_metrics.first_ai_used_at,excluded.first_ai_used_at),
     last_ai_used_at=excluded.last_ai_used_at;
 return v_before;
end; $fn$;
revoke all on function bioscope_private.record_bioscope_ai_assistance_in_set(uuid,text,uuid,uuid) from public,anon,authenticated,service_role;
grant usage on schema bioscope_private to service_role;
grant execute on function bioscope_private.record_bioscope_ai_assistance_in_set(uuid,text,uuid,uuid) to service_role;

create or replace function public.record_bioscope_ai_assistance_in_set(
 p_user_id uuid,p_question_id text,p_practice_set_id uuid,p_participant_token uuid
)
returns boolean language sql volatile security invoker set search_path='' as $fn$
 select bioscope_private.record_bioscope_ai_assistance_in_set($1,$2,$3,$4);
$fn$;
revoke all on function public.record_bioscope_ai_assistance_in_set(uuid,text,uuid,uuid) from public,anon,authenticated,service_role;
grant execute on function public.record_bioscope_ai_assistance_in_set(uuid,text,uuid,uuid) to service_role;

create or replace function bioscope_private.get_teacher_practice_set_report(p_practice_set_id uuid)
returns jsonb language plpgsql stable security definer set search_path='' as $fn$
declare v_user uuid:=auth.uid();v_set public.teacher_practice_sets%rowtype;v_result jsonb;
begin
 if v_user is null or not public.is_bioscope_teacher() then raise exception 'Een bevoegd BioScope-docentenaccount is vereist'; end if;
 select * into v_set from public.teacher_practice_sets
 where id=p_practice_set_id and owner_id=v_user;
 if not found then raise exception 'Oefenset niet gevonden of niet toegankelijk'; end if;
 select jsonb_build_object(
  'id',v_set.id,'title',v_set.title,'instructions',v_set.instructions,'status',v_set.status,
  'question_count',(select count(*) from public.teacher_practice_set_items i where i.practice_set_id=v_set.id),
  'questions',coalesce((select jsonb_agg(jsonb_build_object('question_id',i.question_id,'position',i.position) order by i.position)
    from public.teacher_practice_set_items i where i.practice_set_id=v_set.id),'[]'::jsonb),
  'participants',coalesce((
   select jsonb_agg(jsonb_build_object(
    'participant_code',p.participant_code,'started_at',p.started_at,'last_seen_at',p.last_seen_at,'completed_at',p.completed_at,
    'attempted_count',(select count(*) from public.teacher_practice_set_question_metrics m where m.participant_id=p.id and m.first_attempt_at is not null),
    'scored_count',(select count(*) from public.teacher_practice_set_question_metrics m where m.participant_id=p.id and m.earned_points is not null),
    'earned_points',coalesce((select sum(m.earned_points) from public.teacher_practice_set_question_metrics m where m.participant_id=p.id and m.earned_points is not null),0),
    'possible_points',coalesce((select sum(m.max_points) from public.teacher_practice_set_question_metrics m where m.participant_id=p.id and m.earned_points is not null),0),
    'independent_earned_points',coalesce((select sum(m.earned_points) from public.teacher_practice_set_question_metrics m where m.participant_id=p.id and m.earned_points is not null and (m.first_ai_used_at is null or m.first_ai_used_at>m.first_attempt_at)),0),
    'independent_possible_points',coalesce((select sum(m.max_points) from public.teacher_practice_set_question_metrics m where m.participant_id=p.id and m.earned_points is not null and (m.first_ai_used_at is null or m.first_ai_used_at>m.first_attempt_at)),0),
    'ai_used_questions',(select count(*) from public.teacher_practice_set_question_metrics m where m.participant_id=p.id and m.ai_use_count>0),
    'ai_use_count',coalesce((select sum(m.ai_use_count) from public.teacher_practice_set_question_metrics m where m.participant_id=p.id),0),
    'questions',coalesce((
      select jsonb_agg(jsonb_build_object(
       'question_id',i.question_id,'first_attempt_at',m.first_attempt_at,'first_answer',coalesce(m.first_answer,'{}'::jsonb),
       'earned_points',m.earned_points,'max_points',m.max_points,'ai_use_count',coalesce(m.ai_use_count,0),
       'first_ai_used_at',m.first_ai_used_at,
       'ai_used_before_first_attempt',m.ai_use_count>0 and (m.first_attempt_at is null or m.first_ai_used_at<=m.first_attempt_at)
      ) order by i.position)
      from public.teacher_practice_set_items i
      left join public.teacher_practice_set_question_metrics m on m.participant_id=p.id and m.question_id=i.question_id
      where i.practice_set_id=v_set.id
    ),'[]'::jsonb)
   ) order by p.started_at,p.participant_code)
   from public.teacher_practice_set_participants p where p.practice_set_id=v_set.id
  ),'[]'::jsonb)
 ) into v_result;
 return v_result;
end; $fn$;
revoke all on function bioscope_private.get_teacher_practice_set_report(uuid) from public,anon,authenticated;
grant usage on schema bioscope_private to authenticated;
grant execute on function bioscope_private.get_teacher_practice_set_report(uuid) to authenticated;

create or replace function public.get_teacher_practice_set_report(p_practice_set_id uuid)
returns jsonb language sql stable security invoker set search_path='' as $fn$
 select bioscope_private.get_teacher_practice_set_report($1);
$fn$;
revoke all on function public.get_teacher_practice_set_report(uuid) from public,anon;
grant execute on function public.get_teacher_practice_set_report(uuid) to authenticated;

-- Publicly exposed tables stay inaccessible; only the owner-checked RPC can return report data.
