-- Allow the owning BioScope teacher to edit published practice sets without rotating the share code.
-- SECURITY DEFINER and the explicit owner/role checks preserve the existing table/RLS boundary.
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

 delete from public.teacher_practice_set_items where practice_set_id=p_practice_set_id;
 for v_item in select value from jsonb_array_elements(p_items) loop
  v_pos:=v_pos+1;
  if coalesce(v_item->>'question_id','')='' then
   raise exception 'Vraag zonder ID';
  end if;
  insert into public.teacher_practice_set_items(practice_set_id,position,question_id,question_snapshot,feedback)
  values(p_practice_set_id,v_pos,v_item->>'question_id',coalesce(v_item->'question','{}'::jsonb),coalesce(v_item->'feedback','{}'::jsonb));
  v_count:=v_count+1;
 end loop;

 return jsonb_build_object('id',p_practice_set_id,'status',v_status,'question_count',v_count);
end; $fn$;

revoke all on function public.update_teacher_practice_set(uuid,text,text,jsonb,jsonb) from public,anon;
grant execute on function public.update_teacher_practice_set(uuid,text,text,jsonb,jsonb) to authenticated;
