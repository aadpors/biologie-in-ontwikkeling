-- Grant the teacher role to newly registered, permanent email accounts.
-- Anonymous visitors, provisioned learner profiles, and existing admins are excluded.
-- The role is stored in raw_app_meta_data and can never be set by browser code.

create or replace function bioscope_private.assign_teacher_role_on_signup()
returns trigger
language plpgsql
security definer
set search_path = ''
as $function$
declare
  v_app_metadata jsonb := coalesce(new.raw_app_meta_data, '{}'::jsonb);
begin
  -- Keep anonymous browsing sessions separate from teacher accounts.
  if new.is_anonymous is true then
    return new;
  end if;

  -- Learner accounts are provisioned server-side with this marker and a
  -- synthetic learners.bioscope.invalid address. Never promote them.
  if v_app_metadata ->> 'bioscope_account_type' = 'learner'
     or lower(coalesce(new.email, '')) like '%@learners.bioscope.invalid' then
    return new;
  end if;

  -- Only email-provider registrations are part of the public teacher flow.
  if v_app_metadata ->> 'provider' is distinct from 'email' then
    return new;
  end if;

  -- Preserve any explicitly assigned privileged role.
  if v_app_metadata ->> 'role' in ('admin', 'teacher') then
    return new;
  end if;

  update auth.users
     set raw_app_meta_data = coalesce(raw_app_meta_data, '{}'::jsonb)
                             || jsonb_build_object('role', 'teacher'),
         updated_at = now()
   where id = new.id;

  return new;
end;
$function$;

revoke all on function bioscope_private.assign_teacher_role_on_signup()
  from public, anon, authenticated, service_role;

drop trigger if exists bioscope_assign_teacher_role_after_signup on auth.users;

create trigger bioscope_assign_teacher_role_after_signup
after insert on auth.users
for each row
execute function bioscope_private.assign_teacher_role_on_signup();

comment on function bioscope_private.assign_teacher_role_on_signup() is
  'Assigns app_metadata.role=teacher to newly registered permanent email accounts. Excludes anonymous visitors, learner accounts, and existing privileged roles.';
