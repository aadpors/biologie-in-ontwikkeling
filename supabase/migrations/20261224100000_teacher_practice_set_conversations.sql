-- BioScope: vraaggebonden gesprekken tussen leerling en docent.
-- Deze migratie wordt eerst in de previewbranch getest; niet automatisch op productie toegepast.

create table if not exists bioscope_private.teacher_practice_set_conversations (
 id uuid primary key default gen_random_uuid(),
 practice_set_id uuid not null,
 learner_id uuid not null,
 question_id text not null,
 created_at timestamptz not null default now(),
 last_message_at timestamptz not null default now(),
 unique(practice_set_id,learner_id,question_id),
 foreign key(practice_set_id,learner_id)
  references bioscope_private.teacher_practice_set_participants(practice_set_id,user_id) on delete cascade,
 foreign key(practice_set_id,question_id)
  references public.teacher_practice_set_items(practice_set_id,question_id) on delete cascade
);

create table if not exists bioscope_private.teacher_practice_set_messages (
 id uuid primary key default gen_random_uuid(),
 conversation_id uuid not null references bioscope_private.teacher_practice_set_conversations(id) on delete cascade,
 sender_id uuid not null references auth.users(id) on delete cascade,
 sender_role text not null check(sender_role in ('teacher','learner')),
 body text not null check(char_length(body) between 1 and 3000),
 created_at timestamptz not null default now(),
 read_at timestamptz,
 notification_claimed_at timestamptz,
 notification_sent_at timestamptz
);

create index if not exists teacher_practice_set_conversations_set_question_idx
 on bioscope_private.teacher_practice_set_conversations(practice_set_id,question_id);
create index if not exists teacher_practice_set_conversations_learner_idx
 on bioscope_private.teacher_practice_set_conversations(learner_id,last_message_at desc);
create index if not exists teacher_practice_set_messages_conversation_idx
 on bioscope_private.teacher_practice_set_messages(conversation_id,created_at);
create index if not exists teacher_practice_set_messages_unread_idx
 on bioscope_private.teacher_practice_set_messages(conversation_id,sender_role,read_at);

alter table bioscope_private.teacher_practice_set_conversations enable row level security;
alter table bioscope_private.teacher_practice_set_messages enable row level security;
revoke all on bioscope_private.teacher_practice_set_conversations,bioscope_private.teacher_practice_set_messages
 from public,anon,authenticated,service_role;

create or replace function bioscope_private.get_teacher_practice_set_thread(
 p_practice_set_id uuid,
 p_question_id text default null,
 p_conversation_id uuid default null
)
returns jsonb
language plpgsql
volatile
security definer
set search_path=''
as $fn$
declare
 v_user uuid:=auth.uid();
 v_is_teacher boolean:=public.is_bioscope_teacher();
 v_question_id text:=p_question_id;
 v_conversation_id uuid:=p_conversation_id;
 v_learner_id uuid;
 v_set public.teacher_practice_sets%rowtype;
 v_result jsonb;
begin
 if v_user is null then raise exception 'Log in om dit gesprek te bekijken'; end if;

 select * into v_set
 from public.teacher_practice_sets s
 where s.id=p_practice_set_id and s.status in ('published','archived');
 if not found then raise exception 'De oefenset is niet (meer) beschikbaar'; end if;

 if v_is_teacher then
  if v_set.owner_id<>v_user then raise exception 'Dit gesprek hoort niet bij jouw oefenset'; end if;
  if v_conversation_id is null then raise exception 'Een bestaand gesprek is vereist'; end if;
  select c.question_id,c.learner_id into v_question_id,v_learner_id
  from bioscope_private.teacher_practice_set_conversations c
  where c.id=v_conversation_id and c.practice_set_id=p_practice_set_id;
  if not found then raise exception 'Gesprek niet gevonden'; end if;
  if p_question_id is not null and p_question_id<>v_question_id then raise exception 'De vraag komt niet overeen met het gesprek'; end if;
 else
  if (v_set.status<>'published' and p_conversation_id is null)
    or coalesce((auth.jwt()->>'is_anonymous')::boolean,true)
    or coalesce(auth.jwt()->'app_metadata'->>'role','') in ('admin','teacher')
    or not exists(select 1 from public.bioscope_learner_profiles p where p.user_id=v_user) then
   raise exception 'Log in met je BioScope-leerlingprofiel om dit gesprek te bekijken';
  end if;
  if not exists(select 1 from bioscope_private.teacher_practice_set_participants p
    where p.practice_set_id=p_practice_set_id and p.user_id=v_user) then
   raise exception 'Je bent niet gestart met deze oefenset';
  end if;
  if coalesce(v_question_id,'')='' or not exists(select 1 from public.teacher_practice_set_items i
    where i.practice_set_id=p_practice_set_id and i.question_id=v_question_id) then
   raise exception 'Deze vraag hoort niet bij de oefenset';
  end if;
  v_learner_id:=v_user;
  if v_conversation_id is not null then
   if not exists(select 1 from bioscope_private.teacher_practice_set_conversations c
     where c.id=v_conversation_id and c.practice_set_id=p_practice_set_id
       and c.learner_id=v_user and c.question_id=v_question_id) then
    raise exception 'Dit gesprek is niet beschikbaar voor jouw leerlingprofiel';
   end if;
  else
   select c.id into v_conversation_id
   from bioscope_private.teacher_practice_set_conversations c
   where c.practice_set_id=p_practice_set_id and c.learner_id=v_user and c.question_id=v_question_id;
   if v_conversation_id is null and coalesce((v_set.settings->>'allow_teacher_questions')::boolean,false) is not true then
    raise exception 'Je docent heeft vragen stellen bij deze oefenset niet ingeschakeld';
   end if;
  end if;
 end if;

 if v_conversation_id is not null then
  update bioscope_private.teacher_practice_set_messages
  set read_at=pg_catalog.clock_timestamp()
  where conversation_id=v_conversation_id and sender_id<>v_user and read_at is null;
 end if;

 select jsonb_build_object(
  'set',jsonb_build_object('id',v_set.id,'title',v_set.title,'instructions',v_set.instructions,
    'settings',v_set.settings),
  'conversation_id',v_conversation_id,
  'question_id',v_question_id,
  'learner_code',upper(split_part(u.email,'@',1)),
  'learner_answer',coalesce((
    select jsonb_build_object('answer',p.answer,'self_score',p.self_score,'answered',p.answered,'updated_at',p.updated_at)
    from bioscope_private.teacher_practice_set_progress p
    where p.practice_set_id=p_practice_set_id and p.user_id=v_learner_id and p.question_id=v_question_id
  ),'{}'::jsonb),
  'can_send',v_is_teacher or v_conversation_id is not null or coalesce((v_set.settings->>'allow_teacher_questions')::boolean,false),
  'messages',coalesce((
    select jsonb_agg(jsonb_build_object(
      'id',m.id,'sender_role',m.sender_role,'body',m.body,'created_at',m.created_at,
      'is_mine',m.sender_id=v_user
    ) order by m.created_at,m.id)
    from bioscope_private.teacher_practice_set_messages m
    where m.conversation_id=v_conversation_id
  ),'[]'::jsonb)
 ) into v_result
 from auth.users u
 where u.id=v_learner_id;

 return coalesce(v_result,jsonb_build_object(
  'set',jsonb_build_object('id',v_set.id,'title',v_set.title,'instructions',v_set.instructions,'settings',v_set.settings),
  'conversation_id',v_conversation_id,'question_id',v_question_id,'learner_code',null,
  'learner_answer','{}'::jsonb,'can_send',false,'messages','[]'::jsonb
 ));
end; $fn$;
revoke all on function bioscope_private.get_teacher_practice_set_thread(uuid,text,uuid) from public,anon;
grant execute on function bioscope_private.get_teacher_practice_set_thread(uuid,text,uuid) to authenticated;

create or replace function bioscope_private.send_teacher_practice_set_message(
 p_practice_set_id uuid,
 p_question_id text,
 p_conversation_id uuid,
 p_body text
)
returns jsonb
language plpgsql
security definer
set search_path=''
as $fn$
declare
 v_user uuid:=auth.uid();
 v_is_teacher boolean:=public.is_bioscope_teacher();
 v_learner_id uuid;
 v_conversation_id uuid:=p_conversation_id;
 v_message_id uuid;
 v_question_id text:=p_question_id;
 v_set public.teacher_practice_sets%rowtype;
 v_role text;
 v_count integer;
begin
 if v_user is null then raise exception 'Log in om een bericht te versturen'; end if;
 if coalesce(char_length(pg_catalog.btrim(p_body)),0)=0 or char_length(p_body)>3000 then
  raise exception 'Een bericht moet 1 tot 3000 tekens bevatten';
 end if;
 select * into v_set from public.teacher_practice_sets s
 where s.id=p_practice_set_id and s.status in ('published','archived');
 if not found then raise exception 'De oefenset is niet (meer) beschikbaar'; end if;

 if v_is_teacher then
  if v_set.owner_id<>v_user then raise exception 'Dit gesprek hoort niet bij jouw oefenset'; end if;
  if v_conversation_id is null then raise exception 'Een docent kan alleen reageren op een bestaand leerlinggesprek'; end if;
  select c.learner_id,c.question_id into v_learner_id,v_question_id
  from bioscope_private.teacher_practice_set_conversations c
  where c.id=v_conversation_id and c.practice_set_id=p_practice_set_id;
  if not found then raise exception 'Gesprek niet gevonden'; end if;
  v_role:='teacher';
 else
  if (v_set.status<>'published' and v_conversation_id is null)
    or coalesce((auth.jwt()->>'is_anonymous')::boolean,true)
    or coalesce(auth.jwt()->'app_metadata'->>'role','') in ('admin','teacher')
    or not exists(select 1 from public.bioscope_learner_profiles p where p.user_id=v_user) then
   raise exception 'Log in met je BioScope-leerlingprofiel om een bericht te sturen';
  end if;
  if not exists(select 1 from bioscope_private.teacher_practice_set_participants p
    where p.practice_set_id=p_practice_set_id and p.user_id=v_user) then
   raise exception 'Je bent niet gestart met deze oefenset';
  end if;
  if coalesce(v_question_id,'')='' or not exists(select 1 from public.teacher_practice_set_items i
    where i.practice_set_id=p_practice_set_id and i.question_id=v_question_id) then
   raise exception 'Deze vraag hoort niet bij de oefenset';
  end if;
  v_learner_id:=v_user;
  v_role:='learner';
  if v_conversation_id is null then
   if coalesce((v_set.settings->>'allow_teacher_questions')::boolean,false) is not true then
    raise exception 'Je docent heeft vragen stellen bij deze oefenset niet ingeschakeld';
   end if;
   insert into bioscope_private.teacher_practice_set_conversations(practice_set_id,learner_id,question_id)
   values(p_practice_set_id,v_user,v_question_id)
   on conflict(practice_set_id,learner_id,question_id) do nothing;
   select c.id into v_conversation_id from bioscope_private.teacher_practice_set_conversations c
    where c.practice_set_id=p_practice_set_id and c.learner_id=v_user and c.question_id=v_question_id;
  else
   if not exists(select 1 from bioscope_private.teacher_practice_set_conversations c
     where c.id=v_conversation_id and c.practice_set_id=p_practice_set_id
       and c.learner_id=v_user and c.question_id=v_question_id) then
    raise exception 'Dit gesprek is niet beschikbaar voor jouw leerlingprofiel';
   end if;
  end if;
 end if;

 perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(v_conversation_id::text,0));
 select count(*) into v_count from bioscope_private.teacher_practice_set_messages m
 where m.conversation_id=v_conversation_id and m.sender_id=v_user
   and m.created_at>pg_catalog.clock_timestamp()-interval '5 minutes';
 if v_count>=12 then raise exception 'Je hebt in korte tijd veel berichten verstuurd. Probeer het over enkele minuten opnieuw'; end if;

 insert into bioscope_private.teacher_practice_set_messages(conversation_id,sender_id,sender_role,body)
 values(v_conversation_id,v_user,v_role,pg_catalog.btrim(p_body))
 returning id into v_message_id;
 update bioscope_private.teacher_practice_set_conversations
 set last_message_at=pg_catalog.clock_timestamp()
 where id=v_conversation_id;
 update bioscope_private.teacher_practice_set_participants
 set last_active_at=pg_catalog.clock_timestamp()
 where practice_set_id=p_practice_set_id and user_id=v_learner_id;

 return jsonb_build_object('conversation_id',v_conversation_id,'message_id',v_message_id,'sender_role',v_role);
end; $fn$;
revoke all on function bioscope_private.send_teacher_practice_set_message(uuid,text,uuid,text) from public,anon;
grant execute on function bioscope_private.send_teacher_practice_set_message(uuid,text,uuid,text) to authenticated;

create or replace function bioscope_private.get_my_teacher_practice_set_conversations(p_practice_set_id uuid)
returns jsonb
language plpgsql
stable
security definer
set search_path=''
as $fn$
declare
 v_user uuid:=auth.uid();
 v_result jsonb;
begin
 if v_user is null or coalesce((auth.jwt()->>'is_anonymous')::boolean,true)
   or coalesce(auth.jwt()->'app_metadata'->>'role','') in ('admin','teacher')
   or not exists(select 1 from public.bioscope_learner_profiles p where p.user_id=v_user) then
  raise exception 'Een actief BioScope-leerlingprofiel is vereist';
 end if;
 if not exists(select 1 from bioscope_private.teacher_practice_set_participants p
  where p.practice_set_id=p_practice_set_id and p.user_id=v_user) then
  raise exception 'Je bent niet gestart met deze oefenset';
 end if;
 select coalesce(jsonb_agg(jsonb_build_object(
  'conversation_id',c.id,'question_id',c.question_id,'last_message_at',c.last_message_at,
  'last_sender_role',(select m.sender_role from bioscope_private.teacher_practice_set_messages m where m.conversation_id=c.id order by m.created_at desc,m.id desc limit 1),
  'message_count',(select count(*) from bioscope_private.teacher_practice_set_messages m where m.conversation_id=c.id),
  'unread_for_learner_count',(select count(*) from bioscope_private.teacher_practice_set_messages m where m.conversation_id=c.id and m.sender_role='teacher' and m.read_at is null)
 ) order by c.last_message_at desc),'[]'::jsonb)
 into v_result
 from bioscope_private.teacher_practice_set_conversations c
 where c.practice_set_id=p_practice_set_id and c.learner_id=v_user;
 return v_result;
end; $fn$;
revoke all on function bioscope_private.get_my_teacher_practice_set_conversations(uuid) from public,anon;
grant execute on function bioscope_private.get_my_teacher_practice_set_conversations(uuid) to authenticated;

create or replace function bioscope_private.get_teacher_practice_set_conversation_report(p_practice_set_id uuid)
returns jsonb
language plpgsql
stable
security definer
set search_path=''
as $fn$
declare
 v_user uuid:=auth.uid();
 v_result jsonb;
begin
 if v_user is null or not public.is_bioscope_teacher() then raise exception 'Een bevoegd BioScope-docentenaccount is vereist'; end if;
 if not exists(select 1 from public.teacher_practice_sets s
   where s.id=p_practice_set_id and s.owner_id=v_user and s.status in ('published','archived')) then
  raise exception 'Oefenset niet gevonden of niet toegankelijk';
 end if;
 select coalesce(jsonb_agg(jsonb_build_object(
  'conversation_id',c.id,'learner_id',c.learner_id,
  'learner_code',upper(split_part(u.email,'@',1)),
  'question_id',c.question_id,'last_message_at',c.last_message_at,
  'last_sender_role',(select m.sender_role from bioscope_private.teacher_practice_set_messages m where m.conversation_id=c.id order by m.created_at desc,m.id desc limit 1),
  'message_count',(select count(*) from bioscope_private.teacher_practice_set_messages m where m.conversation_id=c.id),
  'unread_for_teacher_count',(select count(*) from bioscope_private.teacher_practice_set_messages m where m.conversation_id=c.id and m.sender_role='learner' and m.read_at is null),
  'unread_for_learner_count',(select count(*) from bioscope_private.teacher_practice_set_messages m where m.conversation_id=c.id and m.sender_role='teacher' and m.read_at is null)
 ) order by c.last_message_at desc),'[]'::jsonb)
 into v_result
 from bioscope_private.teacher_practice_set_conversations c
 join auth.users u on u.id=c.learner_id
 where c.practice_set_id=p_practice_set_id;
 return v_result;
end; $fn$;
revoke all on function bioscope_private.get_teacher_practice_set_conversation_report(uuid) from public,anon;
grant execute on function bioscope_private.get_teacher_practice_set_conversation_report(uuid) to authenticated;

-- Alleen de Mailjet-notificatiefunctie met de service-role sleutel mag deze beperkte gegevens ophalen.
create or replace function bioscope_private.get_practice_set_message_notification(
 p_conversation_id uuid,p_message_id uuid,p_learner_id uuid
)
returns jsonb
language plpgsql
volatile
security definer
set search_path=''
as $fn$
declare
 v_result jsonb;
 v_claimed_at timestamptz;
 v_sent_at timestamptz;
begin
 if (auth.jwt()->>'role') is distinct from 'service_role' then raise exception 'Trusted notification backend required'; end if;

 -- Lock and claim the exact learner-authored message. A successful claim can be
 -- consumed once; a failed provider attempt may be retried after ten minutes.
 select m.notification_claimed_at,m.notification_sent_at
 into v_claimed_at,v_sent_at
 from bioscope_private.teacher_practice_set_conversations c
 join bioscope_private.teacher_practice_set_messages m on m.conversation_id=c.id
 join public.teacher_practice_sets s on s.id=c.practice_set_id
 where c.id=p_conversation_id and m.id=p_message_id
   and c.learner_id=p_learner_id and m.sender_id=p_learner_id
   and m.sender_role='learner' and s.status in ('published','archived')
 for update of m;

 if not found or v_sent_at is not null then return null; end if;
 if v_claimed_at is not null and v_claimed_at > pg_catalog.clock_timestamp() - interval '10 minutes' then
  return null;
 end if;

 update bioscope_private.teacher_practice_set_messages
 set notification_claimed_at=pg_catalog.clock_timestamp()
 where id=p_message_id and conversation_id=p_conversation_id
   and notification_sent_at is null;

 if not found then return null; end if;

 select jsonb_build_object(
  'teacher_email',teacher.email,
  'teacher_name',coalesce(teacher.raw_user_meta_data->>'full_name','BioScope-docent'),
  'learner_code',upper(split_part(learner.email,'@',1)),
  'set_title',s.title,
  'question_id',c.question_id,
  'message_body',m.body,
  'message_created_at',m.created_at,
  'conversation_id',c.id,'practice_set_id',c.practice_set_id
 ) into v_result
 from bioscope_private.teacher_practice_set_conversations c
 join bioscope_private.teacher_practice_set_messages m on m.conversation_id=c.id
 join public.teacher_practice_sets s on s.id=c.practice_set_id
 join auth.users learner on learner.id=c.learner_id
 join auth.users teacher on teacher.id=s.owner_id
 where c.id=p_conversation_id and m.id=p_message_id
   and c.learner_id=p_learner_id and m.sender_id=p_learner_id
   and m.sender_role='learner' and s.status in ('published','archived');

 return v_result;
end; $fn$;
revoke all on function bioscope_private.get_practice_set_message_notification(uuid,uuid,uuid) from public,anon,authenticated;
grant execute on function bioscope_private.get_practice_set_message_notification(uuid,uuid,uuid) to service_role;

create or replace function bioscope_private.mark_practice_set_message_notification_sent(
 p_conversation_id uuid,p_message_id uuid,p_learner_id uuid
)
returns boolean
language plpgsql
volatile
security definer
set search_path=''
as $fn$
begin
 if (auth.jwt()->>'role') is distinct from 'service_role' then raise exception 'Trusted notification backend required'; end if;
 update bioscope_private.teacher_practice_set_messages m
 set notification_sent_at=pg_catalog.clock_timestamp()
 from bioscope_private.teacher_practice_set_conversations c
 where m.id=p_message_id and m.conversation_id=p_conversation_id
   and c.id=m.conversation_id and c.learner_id=p_learner_id
   and m.sender_id=p_learner_id and m.sender_role='learner'
   and m.notification_claimed_at is not null
   and m.notification_sent_at is null;
 return found;
end; $fn$;
revoke all on function bioscope_private.mark_practice_set_message_notification_sent(uuid,uuid,uuid) from public,anon,authenticated;
grant execute on function bioscope_private.mark_practice_set_message_notification_sent(uuid,uuid,uuid) to service_role;

create or replace function public.get_teacher_practice_set_thread(
 p_practice_set_id uuid,p_question_id text default null,p_conversation_id uuid default null
)
returns jsonb language sql volatile security invoker set search_path='' as $fn$
 select bioscope_private.get_teacher_practice_set_thread($1,$2,$3);
$fn$;
revoke all on function public.get_teacher_practice_set_thread(uuid,text,uuid) from public,anon;
grant execute on function public.get_teacher_practice_set_thread(uuid,text,uuid) to authenticated;

create or replace function public.send_teacher_practice_set_message(
 p_practice_set_id uuid,p_question_id text,p_conversation_id uuid,p_body text
)
returns jsonb language sql volatile security invoker set search_path='' as $fn$
 select bioscope_private.send_teacher_practice_set_message($1,$2,$3,$4);
$fn$;
revoke all on function public.send_teacher_practice_set_message(uuid,text,uuid,text) from public,anon;
grant execute on function public.send_teacher_practice_set_message(uuid,text,uuid,text) to authenticated;

create or replace function public.get_my_teacher_practice_set_conversations(p_practice_set_id uuid)
returns jsonb language sql stable security invoker set search_path='' as $fn$
 select bioscope_private.get_my_teacher_practice_set_conversations($1);
$fn$;
revoke all on function public.get_my_teacher_practice_set_conversations(uuid) from public,anon;
grant execute on function public.get_my_teacher_practice_set_conversations(uuid) to authenticated;

create or replace function public.get_teacher_practice_set_conversation_report(p_practice_set_id uuid)
returns jsonb language sql stable security invoker set search_path='' as $fn$
 select bioscope_private.get_teacher_practice_set_conversation_report($1);
$fn$;
revoke all on function public.get_teacher_practice_set_conversation_report(uuid) from public,anon;
grant execute on function public.get_teacher_practice_set_conversation_report(uuid) to authenticated;

create or replace function public.get_practice_set_message_notification(
 p_conversation_id uuid,p_message_id uuid,p_learner_id uuid
)
returns jsonb language sql volatile security invoker set search_path='' as $fn$
 select bioscope_private.get_practice_set_message_notification($1,$2,$3);
$fn$;
revoke all on function public.get_practice_set_message_notification(uuid,uuid,uuid) from public,anon,authenticated;
grant execute on function public.get_practice_set_message_notification(uuid,uuid,uuid) to service_role;

create or replace function public.mark_practice_set_message_notification_sent(
 p_conversation_id uuid,p_message_id uuid,p_learner_id uuid
)
returns boolean language sql volatile security invoker set search_path='' as $fn$
 select bioscope_private.mark_practice_set_message_notification_sent($1,$2,$3);
$fn$;
revoke all on function public.mark_practice_set_message_notification_sent(uuid,uuid,uuid) from public,anon,authenticated;
grant execute on function public.mark_practice_set_message_notification_sent(uuid,uuid,uuid) to service_role;


-- Live updates use two private, set-scoped topics:
-- * owner topic: visible only to the owning teacher;
-- * learner topic: visible only to that learner for that set.
-- Each event carries identifiers and sender role only. Clients fetch the body using
-- the existing participant-checked RPC. This allows toasts and the report to update
-- even when a particular conversation window is minimized or closed.
create or replace function bioscope_private.can_receive_teacher_practice_set_broadcast()
returns boolean
language sql
stable
security definer
set search_path=''
as $fn$
 select
  exists(
   select 1
   from public.teacher_practice_sets s
   where (select realtime.topic())=('teacher-practice-set-owner:' || s.id::text)
     and public.is_bioscope_teacher()
     and s.owner_id=(select auth.uid())
  )
  or
  exists(
   select 1
   from bioscope_private.teacher_practice_set_conversations c
   join public.teacher_practice_sets s on s.id=c.practice_set_id
   where (select realtime.topic())=('teacher-practice-set-learner:' || c.learner_id::text || ':' || s.id::text)
     and c.learner_id=(select auth.uid())
     and not coalesce(((select auth.jwt())->>'is_anonymous')::boolean,true)
     and coalesce((select auth.jwt())->'app_metadata'->>'role','') not in ('admin','teacher')
     and exists(select 1 from public.bioscope_learner_profiles p where p.user_id=(select auth.uid()))
  );
$fn$;
revoke all on function bioscope_private.can_receive_teacher_practice_set_broadcast() from public,anon;
grant execute on function bioscope_private.can_receive_teacher_practice_set_broadcast() to authenticated;

drop policy if exists "BioScope conversation participants receive private broadcasts" on realtime.messages;
drop policy if exists "BioScope set participants receive private broadcasts" on realtime.messages;
create policy "BioScope set participants receive private broadcasts"
on realtime.messages
for select
to authenticated
using (
 extension='broadcast'
 and bioscope_private.can_receive_teacher_practice_set_broadcast()
);

create or replace function bioscope_private.broadcast_teacher_practice_set_message_insert()
returns trigger
language plpgsql
security definer
set search_path=''
as $fn$
declare
 v_set_id uuid;
 v_learner_id uuid;
 v_payload jsonb;
begin
 select c.practice_set_id,c.learner_id
 into v_set_id,v_learner_id
 from bioscope_private.teacher_practice_set_conversations c
 where c.id=new.conversation_id;
 if v_set_id is null or v_learner_id is null then return new; end if;

 v_payload:=jsonb_build_object(
  'practice_set_id',v_set_id,
  'conversation_id',new.conversation_id,
  'message_id',new.id,
  'question_id',(select c.question_id from bioscope_private.teacher_practice_set_conversations c where c.id=new.conversation_id),
  'sender_role',new.sender_role
 );

 perform realtime.send(
  v_payload,
  'message_created',
  'teacher-practice-set-owner:' || v_set_id::text,
  true
 );
 perform realtime.send(
  v_payload,
  'message_created',
  'teacher-practice-set-learner:' || v_learner_id::text || ':' || v_set_id::text,
  true
 );
 return new;
end; $fn$;
revoke all on function bioscope_private.broadcast_teacher_practice_set_message_insert() from public,anon,authenticated;

drop trigger if exists teacher_practice_set_message_realtime_broadcast
 on bioscope_private.teacher_practice_set_messages;
create trigger teacher_practice_set_message_realtime_broadcast
after insert on bioscope_private.teacher_practice_set_messages
for each row execute function bioscope_private.broadcast_teacher_practice_set_message_insert();
