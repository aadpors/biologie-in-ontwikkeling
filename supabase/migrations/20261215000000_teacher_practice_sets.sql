-- BioScope: docent maakt en deelt oefensets; leerlingen oefenen zonder inlevering of cijfer.
create table if not exists public.teacher_practice_sets (
 id uuid primary key default gen_random_uuid(),
 owner_id uuid not null references auth.users(id) on delete cascade,
 title text not null check(char_length(title) between 1 and 180),
 instructions text not null default '',
 status text not null default 'draft' check(status in ('draft','published','archived')),
 access_code text unique,
 settings jsonb not null default '{}'::jsonb,
 created_at timestamptz not null default now(),
 updated_at timestamptz not null default now(),
 published_at timestamptz,
 check((status='draft' and access_code is null) or (status<>'draft' and access_code is not null))
);
create table if not exists public.teacher_practice_set_items (
 id uuid primary key default gen_random_uuid(),
 practice_set_id uuid not null references public.teacher_practice_sets(id) on delete cascade,
 position integer not null check(position>0),
 question_id text not null,
 question_snapshot jsonb not null,
 feedback jsonb not null default '{}'::jsonb,
 unique(practice_set_id,position),
 unique(practice_set_id,question_id)
);
create index if not exists teacher_practice_sets_owner_updated_idx on public.teacher_practice_sets(owner_id,updated_at desc);
create index if not exists teacher_practice_items_set_position_idx on public.teacher_practice_set_items(practice_set_id,position);
alter table public.teacher_practice_sets enable row level security;
alter table public.teacher_practice_set_items enable row level security;

create or replace function public.is_bioscope_teacher()
returns boolean language sql stable security invoker set search_path=''
as $fn$ select coalesce((auth.jwt()->'app_metadata'->>'role') in ('admin','teacher'),false); $fn$;
revoke all on function public.is_bioscope_teacher() from public,anon;
grant execute on function public.is_bioscope_teacher() to authenticated;

drop policy if exists "Teachers manage their own practice sets" on public.teacher_practice_sets;
create policy "Teachers manage their own practice sets" on public.teacher_practice_sets
 for all to authenticated
 using(owner_id=auth.uid() and public.is_bioscope_teacher())
 with check(owner_id=auth.uid() and public.is_bioscope_teacher());

drop policy if exists "Teachers read their own practice set items" on public.teacher_practice_set_items;
create policy "Teachers read their own practice set items" on public.teacher_practice_set_items
 for select to authenticated
 using(exists(select 1 from public.teacher_practice_sets s where s.id=practice_set_id and s.owner_id=auth.uid() and public.is_bioscope_teacher()));

drop policy if exists "Teachers manage their own draft practice items" on public.teacher_practice_set_items;
create policy "Teachers manage their own draft practice items" on public.teacher_practice_set_items
 for all to authenticated
 using(exists(select 1 from public.teacher_practice_sets s where s.id=practice_set_id and s.owner_id=auth.uid() and public.is_bioscope_teacher() and s.status='draft'))
 with check(exists(select 1 from public.teacher_practice_sets s where s.id=practice_set_id and s.owner_id=auth.uid() and public.is_bioscope_teacher() and s.status='draft'));

revoke all on public.teacher_practice_sets,public.teacher_practice_set_items from anon,public;
revoke insert,update,delete on public.teacher_practice_sets,public.teacher_practice_set_items from authenticated;
grant select on public.teacher_practice_sets,public.teacher_practice_set_items to authenticated;

create or replace function public.create_teacher_practice_set(p_title text,p_instructions text,p_settings jsonb,p_items jsonb)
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
  values(v_id,v_pos,v_item->>'question_id',coalesce(v_item->'question','{}'::jsonb),coalesce(v_item->'feedback','{}'::jsonb));
  v_count:=v_count+1;
 end loop;
 return jsonb_build_object('id',v_id,'status','draft','question_count',v_count);
end; $fn$;

create or replace function public.update_teacher_practice_set(p_practice_set_id uuid,p_title text,p_instructions text,p_settings jsonb,p_items jsonb)
returns jsonb language plpgsql security definer set search_path='' as $fn$
declare v_owner uuid:=auth.uid();v_item jsonb;v_pos integer:=0;v_count integer:=0;
begin
 if v_owner is null or not public.is_bioscope_teacher() then raise exception 'Een bevoegd BioScope-docentenaccount is vereist'; end if;
 if coalesce(char_length(trim(p_title)),0) not between 1 and 180 then raise exception 'Geef de oefenset een naam'; end if;
 if jsonb_typeof(p_items) is distinct from 'array' then raise exception 'Een oefenset bevat minimaal 1 en maximaal 100 vragen'; end if;
 if jsonb_array_length(p_items) not between 1 and 100 then raise exception 'Een oefenset bevat minimaal 1 en maximaal 100 vragen'; end if;
 update public.teacher_practice_sets
 set title=trim(p_title),instructions=coalesce(p_instructions,''),settings=coalesce(p_settings,'{}'::jsonb),updated_at=now()
 where id=p_practice_set_id and owner_id=v_owner and status='draft';
 if not found then raise exception 'Concept niet gevonden of niet meer bewerkbaar'; end if;
 delete from public.teacher_practice_set_items where practice_set_id=p_practice_set_id;
 for v_item in select value from jsonb_array_elements(p_items) loop
  v_pos:=v_pos+1;
  if coalesce(v_item->>'question_id','')='' then raise exception 'Vraag zonder ID'; end if;
  insert into public.teacher_practice_set_items(practice_set_id,position,question_id,question_snapshot,feedback)
  values(p_practice_set_id,v_pos,v_item->>'question_id',coalesce(v_item->'question','{}'::jsonb),coalesce(v_item->'feedback','{}'::jsonb));
  v_count:=v_count+1;
 end loop;
 return jsonb_build_object('id',p_practice_set_id,'status','draft','question_count',v_count);
end; $fn$;

create or replace function public.publish_teacher_practice_set(p_practice_set_id uuid)
returns jsonb language plpgsql security definer set search_path='' as $fn$
declare v_code text;v_count integer;
begin
 if auth.uid() is null or not public.is_bioscope_teacher() then raise exception 'Een bevoegd BioScope-docentenaccount is vereist'; end if;
 select count(*) into v_count from public.teacher_practice_set_items i
 join public.teacher_practice_sets s on s.id=i.practice_set_id
 where s.id=p_practice_set_id and s.owner_id=auth.uid() and s.status='draft';
 if v_count<1 then raise exception 'Oefenset niet gevonden of bevat geen vragen'; end if;
 v_code:=upper(substr(replace(gen_random_uuid()::text,'-',''),1,20));
 update public.teacher_practice_sets set status='published',access_code=v_code,published_at=now(),updated_at=now()
 where id=p_practice_set_id and owner_id=auth.uid() and status='draft';
 if not found then raise exception 'Oefenset kan niet worden gedeeld'; end if;
 return jsonb_build_object('id',p_practice_set_id,'access_code',v_code,'status','published');
end; $fn$;

create schema if not exists bioscope_private;
revoke all on schema bioscope_private from public;
grant usage on schema bioscope_private to anon,authenticated;

-- Alleen deze niet via PostgREST blootgestelde helper omzeilt RLS voor de
-- gepubliceerde, met een willekeurige deelcode ontsloten oefenset.
create or replace function bioscope_private.get_public_teacher_practice_set(p_access_code text)
returns jsonb language plpgsql stable security definer set search_path='' as $fn$
declare v_result jsonb;
begin
 if auth.uid() is null then raise exception 'Een actieve leerling- of docentsessie is vereist'; end if;
 select jsonb_build_object(
  'id',s.id,'title',s.title,'instructions',s.instructions,'settings',s.settings,
  'items',coalesce((select jsonb_agg(jsonb_build_object('question_id',i.question_id,'position',i.position,'question',i.question_snapshot,'feedback',i.feedback) order by i.position)
   from public.teacher_practice_set_items i where i.practice_set_id=s.id),'[]'::jsonb))
 into v_result
 from public.teacher_practice_sets s
 where s.access_code=upper(trim(p_access_code)) and s.status='published'
 limit 1;
 return v_result;
end; $fn$;
revoke all on function bioscope_private.get_public_teacher_practice_set(text) from public;
grant execute on function bioscope_private.get_public_teacher_practice_set(text) to anon,authenticated;

create or replace function public.get_public_teacher_practice_set(p_access_code text)
returns jsonb language sql stable security invoker set search_path='' as $fn$
 select bioscope_private.get_public_teacher_practice_set($1);
$fn$;
revoke all on function public.update_teacher_practice_set(uuid,text,text,jsonb,jsonb) from public,anon;
grant execute on function public.update_teacher_practice_set(uuid,text,text,jsonb,jsonb) to authenticated;
revoke all on function public.create_teacher_practice_set(text,text,jsonb,jsonb) from public,anon;
revoke all on function public.publish_teacher_practice_set(uuid) from public,anon;
revoke all on function public.get_public_teacher_practice_set(text) from public;
grant execute on function public.create_teacher_practice_set(text,text,jsonb,jsonb) to authenticated;
grant execute on function public.publish_teacher_practice_set(uuid) to authenticated;
grant execute on function public.get_public_teacher_practice_set(text) to anon,authenticated;
