-- ID-based teacher practice sets and private, set-scoped learner reporting.
-- Existing snapshot columns/data remain for backwards compatibility, but are no longer read or written.

alter table public.teacher_practice_set_items
  alter column question_snapshot drop not null;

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
  values(v_id,v_pos,v_item->>'question_id',case when v_item ? 'question' then v_item->'question' else null end,coalesce(v_item->'feedback','{}'::jsonb));
  v_count:=v_count+1;
 end loop;
 return jsonb_build_object('id',v_id,'status','draft','question_count',v_count);
end; $fn$;

create or replace function public.update_teacher_practice_set(
 p_practice_set_id uuid,p_title text,p_instructions text,p_settings jsonb,p_items jsonb
)
returns jsonb language plpgsql security definer set search_path='' as $fn$
declare
 v_owner uuid:=auth.uid();
 v_item jsonb;
 v_pos integer:=0;
 v_count integer:=0;
 v_status text;
 v_has_participants boolean:=false;
 v_existing_ids jsonb;
 v_requested_ids jsonb;
begin
 if v_owner is null or not public.is_bioscope_teacher() then
  raise exception 'Een bevoegd BioScope-docentenaccount is vereist';
 end if;
 if coalesce(char_length(trim(p_title)),0) not between 1 and 180 then
  raise exception 'Geef de oefenset een naam';
 end if;
 if jsonb_typeof(p_items) is distinct from 'array' then
  raise exception 'Een oefenset bevat minimaal 1 en maximaal 100 vragen';
 end if;
 if jsonb_array_length(p_items) not between 1 and 100 then
  raise exception 'Een oefenset bevat minimaal 1 en maximaal 100 vragen';
 end if;
 if exists (
  select 1
  from jsonb_array_elements(p_items) as submitted(item)
  where coalesce(submitted.item->>'question_id','')=''
 ) then
  raise exception 'Vraag zonder ID';
 end if;

 select exists (
  select 1 from bioscope_private.teacher_practice_set_participants p
  where p.practice_set_id=p_practice_set_id
 ) into v_has_participants;

 -- Once a learner has started, keep the exact ordered question list immutable.
 -- This preserves progress and first attempts when teachers edit title/instructions.
 if v_has_participants then
  select coalesce(jsonb_agg(i.question_id order by i.position),'[]'::jsonb)
   into v_existing_ids
  from public.teacher_practice_set_items i
  where i.practice_set_id=p_practice_set_id;

  select coalesce(jsonb_agg(submitted.item->>'question_id' order by submitted.ordinality),'[]'::jsonb)
   into v_requested_ids
  from jsonb_array_elements(p_items) with ordinality as submitted(item,ordinality);

  if v_existing_ids is distinct from v_requested_ids then
   raise exception 'Leerlingen zijn al gestart. De vraagselectie en volgorde kunnen niet meer worden aangepast; titel en instructie wel.';
  end if;
 end if;

 update public.teacher_practice_sets
 set title=trim(p_title),
     instructions=coalesce(p_instructions,''),
     settings=coalesce(p_settings,'{}'::jsonb),
     updated_at=now()
 where id=p_practice_set_id
   and owner_id=v_owner
   and status in ('draft','published')
 returning status into v_status;
 if not found then
  raise exception 'Oefenset niet gevonden of niet meer bewerkbaar';
 end if;

 -- Preserve item rows (and their reporting references) once students have started.
 if not v_has_participants then
  delete from public.teacher_practice_set_items where practice_set_id=p_practice_set_id;
  for v_item in select value from jsonb_array_elements(p_items) loop
   v_pos:=v_pos+1;
   insert into public.teacher_practice_set_items(
    practice_set_id,position,question_id,question_snapshot,feedback
   )
   values(
    p_practice_set_id,v_pos,v_item->>'question_id',
    case when v_item ? 'question' then v_item->'question' else null end,
    coalesce(v_item->'feedback','{}'::jsonb)
   );
   v_count:=v_count+1;
  end loop;
 else
  select count(*) into v_count
  from public.teacher_practice_set_items i
  where i.practice_set_id=p_practice_set_id;
 end if;

 return jsonb_build_object('id',p_practice_set_id,'status',v_status,'question_count',v_count);
end; $fn$;

revoke all on function public.create_teacher_practice_set(text,text,jsonb,jsonb) from public,anon;
grant execute on function public.create_teacher_practice_set(text,text,jsonb,jsonb) to authenticated;
revoke all on function public.update_teacher_practice_set(uuid,text,text,jsonb,jsonb) from public,anon;
grant execute on function public.update_teacher_practice_set(uuid,text,text,jsonb,jsonb) to authenticated;

create or replace function bioscope_private.get_public_teacher_practice_set(p_access_code text)
returns jsonb language plpgsql stable security definer set search_path='' as $fn$
declare v_result jsonb;
begin
 if auth.uid() is null then raise exception 'Een actieve leerling- of docentsessie is vereist'; end if;
 select jsonb_build_object(
  'id',s.id,'title',s.title,'instructions',s.instructions,'settings',s.settings,
  'items',coalesce((select jsonb_agg(
    jsonb_build_object('question_id',i.question_id,'position',i.position) ||
    case when i.question_snapshot is not null then jsonb_build_object('question',i.question_snapshot,'feedback',i.feedback) else '{}'::jsonb end
    order by i.position)
    from public.teacher_practice_set_items i where i.practice_set_id=s.id),'[]'::jsonb))
 into v_result
 from public.teacher_practice_sets s
 where s.access_code=upper(trim(p_access_code)) and s.status='published'
 limit 1;
 return v_result;
end; $fn$;
revoke all on function bioscope_private.get_public_teacher_practice_set(text) from public;
grant execute on function bioscope_private.get_public_teacher_practice_set(text) to anon,authenticated;

create table if not exists bioscope_private.teacher_practice_set_participants (
 practice_set_id uuid not null references public.teacher_practice_sets(id) on delete cascade,
 user_id uuid not null references auth.users(id) on delete cascade,
 started_at timestamptz not null default now(),
 last_active_at timestamptz not null default now(),
 primary key(practice_set_id,user_id)
);
create table if not exists bioscope_private.teacher_practice_set_progress (
 practice_set_id uuid not null,
 user_id uuid not null,
 question_id text not null,
 answer jsonb not null default '{}'::jsonb,
 answered boolean not null default true,
 self_score integer,
 answer_model_revealed boolean not null default false,
 first_answered_at timestamptz not null default now(),
 updated_at timestamptz not null default now(),
 primary key(practice_set_id,user_id,question_id),
 foreign key(practice_set_id,user_id) references bioscope_private.teacher_practice_set_participants(practice_set_id,user_id) on delete cascade
);
create table if not exists bioscope_private.teacher_practice_set_first_attempts (
 practice_set_id uuid not null,
 user_id uuid not null,
 question_id text not null,
 answer jsonb not null,
 earned_points numeric not null check(earned_points>=0),
 max_points numeric not null check(max_points>0 and earned_points<=max_points),
 attempted_at timestamptz not null default now(),
 ai_used_before_attempt boolean not null default false,
 primary key(practice_set_id,user_id,question_id),
 foreign key(practice_set_id,user_id) references bioscope_private.teacher_practice_set_participants(practice_set_id,user_id) on delete cascade
);
create table if not exists bioscope_private.teacher_practice_set_ai_usage (
 practice_set_id uuid not null,
 user_id uuid not null references auth.users(id) on delete cascade,
 question_id text not null,
 first_successful_at timestamptz not null default now(),
 last_successful_at timestamptz not null default now(),
 successful_response_count integer not null default 1 check(successful_response_count>0),
 primary key(practice_set_id,user_id,question_id),
 foreign key(practice_set_id) references public.teacher_practice_sets(id) on delete cascade
);
create index if not exists teacher_practice_set_participants_last_active_idx
 on bioscope_private.teacher_practice_set_participants(practice_set_id,last_active_at desc);
create index if not exists teacher_practice_set_progress_set_user_idx
 on bioscope_private.teacher_practice_set_progress(practice_set_id,user_id);
create index if not exists teacher_practice_set_first_attempts_set_user_idx
 on bioscope_private.teacher_practice_set_first_attempts(practice_set_id,user_id);
alter table bioscope_private.teacher_practice_set_participants enable row level security;
alter table bioscope_private.teacher_practice_set_progress enable row level security;
alter table bioscope_private.teacher_practice_set_first_attempts enable row level security;
alter table bioscope_private.teacher_practice_set_ai_usage enable row level security;
revoke all on bioscope_private.teacher_practice_set_participants,bioscope_private.teacher_practice_set_progress,
 bioscope_private.teacher_practice_set_first_attempts,bioscope_private.teacher_practice_set_ai_usage
 from public,anon,authenticated,service_role;

create or replace function bioscope_private.assert_teacher_practice_set_learner(p_practice_set_id uuid)
returns uuid language plpgsql stable security definer set search_path='' as $fn$
declare v_user uuid:=auth.uid();
begin
 if v_user is null or coalesce((auth.jwt()->>'is_anonymous')::boolean,true)
   or coalesce(auth.jwt()->'app_metadata'->>'role','') in ('admin','teacher') then
  raise exception 'Log in met een permanent BioScope-leerlingprofiel om deze oefenset te maken';
 end if;
 if not exists(select 1 from public.bioscope_learner_profiles p where p.user_id=v_user) then
  raise exception 'Een permanent BioScope-leerlingprofiel is vereist voor deze oefenset';
 end if;
 if not exists(select 1 from public.teacher_practice_sets s where s.id=p_practice_set_id and s.status='published') then
  raise exception 'Deze gedeelde oefenset is niet (meer) beschikbaar';
 end if;
 return v_user;
end; $fn$;
revoke all on function bioscope_private.assert_teacher_practice_set_learner(uuid) from public,anon;
grant execute on function bioscope_private.assert_teacher_practice_set_learner(uuid) to authenticated;

create or replace function bioscope_private.start_teacher_practice_set(p_practice_set_id uuid)
returns jsonb language plpgsql security definer set search_path='' as $fn$
declare v_user uuid;
begin
 v_user:=bioscope_private.assert_teacher_practice_set_learner(p_practice_set_id);
 insert into bioscope_private.teacher_practice_set_participants(practice_set_id,user_id)
 values(p_practice_set_id,v_user)
 on conflict(practice_set_id,user_id) do update set last_active_at=now();
 return jsonb_build_object('started',true);
end; $fn$;
revoke all on function bioscope_private.start_teacher_practice_set(uuid) from public,anon;
grant execute on function bioscope_private.start_teacher_practice_set(uuid) to authenticated;
create or replace function public.start_teacher_practice_set(p_practice_set_id uuid)
returns jsonb language sql volatile security invoker set search_path='' as $fn$
 select bioscope_private.start_teacher_practice_set($1);
$fn$;
revoke all on function public.start_teacher_practice_set(uuid) from public,anon;
grant execute on function public.start_teacher_practice_set(uuid) to authenticated;

create or replace function bioscope_private.get_my_teacher_practice_set_progress(p_practice_set_id uuid)
returns jsonb language plpgsql stable security definer set search_path='' as $fn$
declare v_user uuid;v_result jsonb;
begin
 v_user:=bioscope_private.assert_teacher_practice_set_learner(p_practice_set_id);
 if not exists(select 1 from bioscope_private.teacher_practice_set_participants p where p.practice_set_id=p_practice_set_id and p.user_id=v_user) then
  raise exception 'Deze leerling is niet aangemeld voor deze oefenset';
 end if;
 select coalesce(jsonb_agg(jsonb_build_object(
  'question_id',p.question_id,'answer',p.answer,'self_score',p.self_score,
  'answered',p.answered,'answer_model_revealed',p.answer_model_revealed,'updated_at',p.updated_at,
  'first_attempted',exists(select 1 from bioscope_private.teacher_practice_set_first_attempts a where a.practice_set_id=p.practice_set_id and a.user_id=p.user_id and a.question_id=p.question_id)
 ) order by i.position),'[]'::jsonb)
 into v_result
 from bioscope_private.teacher_practice_set_progress p
 join public.teacher_practice_set_items i on i.practice_set_id=p.practice_set_id and i.question_id=p.question_id
 where p.practice_set_id=p_practice_set_id and p.user_id=v_user;
 return v_result;
end; $fn$;
revoke all on function bioscope_private.get_my_teacher_practice_set_progress(uuid) from public,anon;
grant execute on function bioscope_private.get_my_teacher_practice_set_progress(uuid) to authenticated;
create or replace function public.get_my_teacher_practice_set_progress(p_practice_set_id uuid)
returns jsonb language sql stable security invoker set search_path='' as $fn$
 select bioscope_private.get_my_teacher_practice_set_progress($1);
$fn$;
revoke all on function public.get_my_teacher_practice_set_progress(uuid) from public,anon;
grant execute on function public.get_my_teacher_practice_set_progress(uuid) to authenticated;

create or replace function bioscope_private.record_teacher_practice_set_progress(
 p_practice_set_id uuid,p_question_id text,p_answer jsonb,p_self_score integer,p_answer_model_revealed boolean,p_answered boolean
)
returns boolean language plpgsql security definer set search_path='' as $fn$
declare v_user uuid;
begin
 v_user:=bioscope_private.assert_teacher_practice_set_learner(p_practice_set_id);
 if coalesce(p_question_id,'')='' or pg_catalog.pg_column_size(coalesce(p_answer,'{}'::jsonb))>16384
   or length(coalesce(p_answer->>'response',''))>4000 then raise exception 'Antwoordgegevens zijn ongeldig of te groot'; end if;
 if not exists(select 1 from public.teacher_practice_set_items i where i.practice_set_id=p_practice_set_id and i.question_id=p_question_id) then
  raise exception 'Deze vraag hoort niet bij de oefenset';
 end if;
 if not exists(select 1 from bioscope_private.teacher_practice_set_participants
   where practice_set_id=p_practice_set_id and user_id=v_user) then
  raise exception 'Start deze oefenset via de gedeelde leerlinglink';
 end if;
 update bioscope_private.teacher_practice_set_participants
 set last_active_at=now()
 where practice_set_id=p_practice_set_id and user_id=v_user;
 insert into bioscope_private.teacher_practice_set_progress(
  practice_set_id,user_id,question_id,answer,answered,self_score,answer_model_revealed
 ) values(p_practice_set_id,v_user,p_question_id,coalesce(p_answer,'{}'::jsonb),coalesce(p_answered,false),p_self_score,coalesce(p_answer_model_revealed,false))
 on conflict(practice_set_id,user_id,question_id) do update set
  answer=excluded.answer,answered=excluded.answered,self_score=excluded.self_score,answer_model_revealed=excluded.answer_model_revealed,updated_at=now();
 return true;
end; $fn$;
revoke all on function bioscope_private.record_teacher_practice_set_progress(uuid,text,jsonb,integer,boolean,boolean) from public,anon;
grant execute on function bioscope_private.record_teacher_practice_set_progress(uuid,text,jsonb,integer,boolean,boolean) to authenticated;
create or replace function public.record_teacher_practice_set_progress(
 p_practice_set_id uuid,p_question_id text,p_answer jsonb,p_self_score integer,p_answer_model_revealed boolean,p_answered boolean
)
returns boolean language sql volatile security invoker set search_path='' as $fn$
 select bioscope_private.record_teacher_practice_set_progress($1,$2,$3,$4,$5,$6);
$fn$;
revoke all on function public.record_teacher_practice_set_progress(uuid,text,jsonb,integer,boolean,boolean) from public,anon;
grant execute on function public.record_teacher_practice_set_progress(uuid,text,jsonb,integer,boolean,boolean) to authenticated;

create or replace function bioscope_private.record_teacher_practice_set_first_attempt(
 p_practice_set_id uuid,p_question_id text,p_answer jsonb,p_earned_points numeric,p_max_points numeric,p_attempted_at timestamptz
)
returns boolean language plpgsql security definer set search_path='' as $fn$
declare v_user uuid;v_ai_used boolean;
begin
 v_user:=bioscope_private.assert_teacher_practice_set_learner(p_practice_set_id);
 if coalesce(p_question_id,'')='' or pg_catalog.pg_column_size(coalesce(p_answer,'{}'::jsonb))>16384
   or length(coalesce(p_answer->>'response',''))>4000
   or p_earned_points is null or p_max_points is null or p_max_points<=0
   or p_earned_points<0 or p_earned_points>p_max_points then raise exception 'Eerste poging is ongeldig'; end if;
 if not exists(select 1 from public.teacher_practice_set_items i where i.practice_set_id=p_practice_set_id and i.question_id=p_question_id) then
  raise exception 'Deze vraag hoort niet bij de oefenset';
 end if;
 if not exists(select 1 from bioscope_private.teacher_practice_set_participants
   where practice_set_id=p_practice_set_id and user_id=v_user) then
  raise exception 'Start deze oefenset via de gedeelde leerlinglink';
 end if;
 perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(v_user::text||':'||p_question_id,0));
 select exists(select 1 from bioscope_private.teacher_practice_set_ai_usage a
  where a.practice_set_id=p_practice_set_id and a.user_id=v_user and a.question_id=p_question_id
    and a.first_successful_at <= pg_catalog.clock_timestamp()) into v_ai_used;
 insert into bioscope_private.teacher_practice_set_first_attempts(
  practice_set_id,user_id,question_id,answer,earned_points,max_points,attempted_at,ai_used_before_attempt
 ) values(p_practice_set_id,v_user,p_question_id,coalesce(p_answer,'{}'::jsonb),p_earned_points,p_max_points,pg_catalog.clock_timestamp(),v_ai_used)
 on conflict(practice_set_id,user_id,question_id) do nothing;
 return true;
end; $fn$;
revoke all on function bioscope_private.record_teacher_practice_set_first_attempt(uuid,text,jsonb,numeric,numeric,timestamptz) from public,anon;
grant execute on function bioscope_private.record_teacher_practice_set_first_attempt(uuid,text,jsonb,numeric,numeric,timestamptz) to authenticated;
create or replace function public.record_teacher_practice_set_first_attempt(
 p_practice_set_id uuid,p_question_id text,p_answer jsonb,p_earned_points numeric,p_max_points numeric,p_attempted_at timestamptz
)
returns boolean language sql volatile security invoker set search_path='' as $fn$
 select bioscope_private.record_teacher_practice_set_first_attempt($1,$2,$3,$4,$5,$6);
$fn$;
revoke all on function public.record_teacher_practice_set_first_attempt(uuid,text,jsonb,numeric,numeric,timestamptz) from public,anon;
grant execute on function public.record_teacher_practice_set_first_attempt(uuid,text,jsonb,numeric,numeric,timestamptz) to authenticated;

-- Called only by the trusted Cloudflare Worker with a service-role JWT.
create or replace function bioscope_private.record_bioscope_ai_assistance(
 p_user_id uuid,p_question_id text,p_practice_set_id uuid
)
returns boolean language plpgsql security definer set search_path='' as $fn$
declare v_has_first_attempt boolean;
begin
 if (auth.jwt()->>'role') is distinct from 'service_role' then raise exception 'Trusted AI backend required'; end if;
 if p_user_id is null or p_question_id is null or char_length(p_question_id) not between 1 and 180 then raise exception 'A valid learner and question are required'; end if;
 if not exists(select 1 from public.bioscope_learner_profiles p where p.user_id=p_user_id) then raise exception 'A learner profile is required'; end if;
 if exists(select 1 from auth.users u where u.id=p_user_id and coalesce(u.raw_app_meta_data->>'role','') in ('admin','teacher')) then raise exception 'A learner account is required'; end if;
 if p_practice_set_id is not null and not exists(
  select 1 from public.teacher_practice_sets s
  join public.teacher_practice_set_items i on i.practice_set_id=s.id
  join bioscope_private.teacher_practice_set_participants participant
    on participant.practice_set_id=s.id and participant.user_id=p_user_id
  where s.id=p_practice_set_id and s.status='published' and i.question_id=p_question_id
 ) then raise exception 'The learner has not started this published practice set or the question is not part of it'; end if;
 perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(p_user_id::text||':'||p_question_id,0));
 if p_practice_set_id is null then
  v_has_first_attempt:=exists(
   select 1 from public.bioscope_learner_first_attempts a
   where a.user_id=p_user_id and a.question_id=p_question_id
  );
 else
  v_has_first_attempt:=exists(
   select 1 from bioscope_private.teacher_practice_set_first_attempts a
   where a.practice_set_id=p_practice_set_id
     and a.user_id=p_user_id and a.question_id=p_question_id
  );
 end if;
 insert into bioscope_private.learner_ai_question_usage(
  user_id,question_id,first_successful_at,last_successful_at
 )
 values(p_user_id,p_question_id,pg_catalog.clock_timestamp(),pg_catalog.clock_timestamp())
 on conflict(user_id,question_id) do update
  set last_successful_at=pg_catalog.clock_timestamp(),
      successful_response_count=bioscope_private.learner_ai_question_usage.successful_response_count+1;
 if p_practice_set_id is not null then
  perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(p_user_id::text||':'||p_practice_set_id::text||':'||p_question_id,0));
  insert into bioscope_private.teacher_practice_set_ai_usage(
   practice_set_id,user_id,question_id,first_successful_at,last_successful_at
  )
  values(p_practice_set_id,p_user_id,p_question_id,pg_catalog.clock_timestamp(),pg_catalog.clock_timestamp())
  on conflict(practice_set_id,user_id,question_id) do update
   set last_successful_at=pg_catalog.clock_timestamp(),
       successful_response_count=bioscope_private.teacher_practice_set_ai_usage.successful_response_count+1;
 end if;
 return not v_has_first_attempt;
end; $fn$;
-- Retain the original two-argument API while the deployed Worker is rolled forward.
-- The old signature records ordinary (non-set) assistance. New Workers use the
-- three-argument overload to attribute successful assistance to a started set.
create or replace function bioscope_private.record_bioscope_ai_assistance(
 p_user_id uuid,p_question_id text
)
returns boolean language sql volatile security definer set search_path='' as $fn$
 select bioscope_private.record_bioscope_ai_assistance($1,$2,null::uuid);
$fn$;
revoke all on function bioscope_private.record_bioscope_ai_assistance(uuid,text) from public,anon,authenticated,service_role;
grant usage on schema bioscope_private to service_role;
grant execute on function bioscope_private.record_bioscope_ai_assistance(uuid,text) to service_role;
revoke all on function bioscope_private.record_bioscope_ai_assistance(uuid,text,uuid) from public,anon,authenticated,service_role;
grant usage on schema bioscope_private to service_role;
grant execute on function bioscope_private.record_bioscope_ai_assistance(uuid,text,uuid) to service_role;
create or replace function public.record_bioscope_ai_assistance(p_user_id uuid,p_question_id text,p_practice_set_id uuid)
returns boolean language sql volatile security invoker set search_path='' as $fn$
 select bioscope_private.record_bioscope_ai_assistance($1,$2,$3);
$fn$;
revoke all on function public.record_bioscope_ai_assistance(uuid,text,uuid) from public,anon,authenticated,service_role;
grant execute on function public.record_bioscope_ai_assistance(uuid,text,uuid) to service_role;
create or replace function public.record_bioscope_ai_assistance(p_user_id uuid,p_question_id text)
returns boolean language sql volatile security invoker set search_path='' as $fn$
 select bioscope_private.record_bioscope_ai_assistance($1,$2);
$fn$;
revoke all on function public.record_bioscope_ai_assistance(uuid,text) from public,anon,authenticated,service_role;
grant execute on function public.record_bioscope_ai_assistance(uuid,text) to service_role;

create or replace function bioscope_private.get_teacher_practice_set_report(p_practice_set_id uuid)
returns jsonb language plpgsql stable security definer set search_path='' as $fn$
declare v_user uuid:=auth.uid();v_result jsonb;
begin
 if v_user is null or not public.is_bioscope_teacher() then raise exception 'Een bevoegd BioScope-docentenaccount is vereist'; end if;
 if not exists(select 1 from public.teacher_practice_sets s where s.id=p_practice_set_id and s.owner_id=v_user and s.status='published') then
  raise exception 'Oefenset niet gevonden of niet toegankelijk';
 end if;
 select jsonb_build_object(
  'set',jsonb_build_object('id',s.id,'title',s.title,'instructions',s.instructions,'access_code',s.access_code,
    'question_count',(select count(*) from public.teacher_practice_set_items i where i.practice_set_id=s.id)),
  'participants',coalesce((
   select jsonb_agg(jsonb_build_object(
    'learner_code',upper(split_part(u.email,'@',1)),
    'started_at',p.started_at,'last_active_at',p.last_active_at,
    'answered_count',(select count(*) from bioscope_private.teacher_practice_set_progress pr where pr.practice_set_id=s.id and pr.user_id=p.user_id and pr.answered and exists(select 1 from public.teacher_practice_set_items i where i.practice_set_id=s.id and i.question_id=pr.question_id)),
    'scored_count',(select count(*) from bioscope_private.teacher_practice_set_first_attempts a where a.practice_set_id=s.id and a.user_id=p.user_id and exists(select 1 from public.teacher_practice_set_items i where i.practice_set_id=s.id and i.question_id=a.question_id)),
    'ai_used_question_count',(select count(*) from bioscope_private.teacher_practice_set_ai_usage au where au.practice_set_id=s.id and au.user_id=p.user_id and exists(select 1 from public.teacher_practice_set_items i where i.practice_set_id=s.id and i.question_id=au.question_id)),
    'ai_response_count',(select coalesce(sum(au.successful_response_count),0) from bioscope_private.teacher_practice_set_ai_usage au where au.practice_set_id=s.id and au.user_id=p.user_id and exists(select 1 from public.teacher_practice_set_items i where i.practice_set_id=s.id and i.question_id=au.question_id)),
    'earned_points',(select coalesce(sum(a.earned_points),0) from bioscope_private.teacher_practice_set_first_attempts a where a.practice_set_id=s.id and a.user_id=p.user_id and exists(select 1 from public.teacher_practice_set_items i where i.practice_set_id=s.id and i.question_id=a.question_id)),
    'possible_points',(select coalesce(sum(a.max_points),0) from bioscope_private.teacher_practice_set_first_attempts a where a.practice_set_id=s.id and a.user_id=p.user_id and exists(select 1 from public.teacher_practice_set_items i where i.practice_set_id=s.id and i.question_id=a.question_id)),
    'independent_earned_points',(select coalesce(sum(a.earned_points),0) from bioscope_private.teacher_practice_set_first_attempts a where a.practice_set_id=s.id and a.user_id=p.user_id and not a.ai_used_before_attempt and exists(select 1 from public.teacher_practice_set_items i where i.practice_set_id=s.id and i.question_id=a.question_id)),
    'independent_possible_points',(select coalesce(sum(a.max_points),0) from bioscope_private.teacher_practice_set_first_attempts a where a.practice_set_id=s.id and a.user_id=p.user_id and not a.ai_used_before_attempt and exists(select 1 from public.teacher_practice_set_items i where i.practice_set_id=s.id and i.question_id=a.question_id)),
    'first_attempts',coalesce((
      select jsonb_agg(jsonb_build_object(
       'question_id',a.question_id,'answer',a.answer,'earned_points',a.earned_points,'max_points',a.max_points,
       'attempted_at',a.attempted_at,'ai_used_before_attempt',a.ai_used_before_attempt,
       'ai_used',exists(select 1 from bioscope_private.teacher_practice_set_ai_usage au where au.practice_set_id=s.id and au.user_id=p.user_id and au.question_id=a.question_id)
      ) order by i.position)
      from bioscope_private.teacher_practice_set_first_attempts a
      join public.teacher_practice_set_items i on i.practice_set_id=a.practice_set_id and i.question_id=a.question_id
      where a.practice_set_id=s.id and a.user_id=p.user_id
    ),'[]'::jsonb),
    'ai_uses',coalesce((
      select jsonb_agg(jsonb_build_object(
       'question_id',au.question_id,
       'first_used_at',au.first_successful_at,
       'successful_response_count',au.successful_response_count,
       'has_first_attempt',a.attempted_at is not null,
       'used_before_first_attempt',a.attempted_at is null or au.first_successful_at<a.attempted_at
      ) order by i.position)
      from bioscope_private.teacher_practice_set_ai_usage au
      join public.teacher_practice_set_items i
       on i.practice_set_id=au.practice_set_id and i.question_id=au.question_id
      left join bioscope_private.teacher_practice_set_first_attempts a
       on a.practice_set_id=au.practice_set_id and a.user_id=au.user_id and a.question_id=au.question_id
      where au.practice_set_id=s.id and au.user_id=p.user_id
    ),'[]'::jsonb)
   ) order by p.started_at desc)
   from bioscope_private.teacher_practice_set_participants p
   join auth.users u on u.id=p.user_id
   where p.practice_set_id=s.id
  ),'[]'::jsonb)
 ) into v_result
 from public.teacher_practice_sets s where s.id=p_practice_set_id;
 return v_result;
end; $fn$;
revoke all on function bioscope_private.get_teacher_practice_set_report(uuid) from public,anon;
grant execute on function bioscope_private.get_teacher_practice_set_report(uuid) to authenticated;
create or replace function public.get_teacher_practice_set_report(p_practice_set_id uuid)
returns jsonb language sql stable security invoker set search_path='' as $fn$
 select bioscope_private.get_teacher_practice_set_report($1);
$fn$;
revoke all on function public.get_teacher_practice_set_report(uuid) from public,anon;
grant execute on function public.get_teacher_practice_set_report(uuid) to authenticated;
