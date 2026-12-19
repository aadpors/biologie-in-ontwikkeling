-- BioScope leerlingprofielen en persoonlijke voortgang.
-- Alleen permanente leerlingaccounts krijgen toegang; anonieme oefensessies blijven lokaal.
create schema if not exists bioscope_private;
-- Behoud bestaande schema-privileges: bioscope_private bevat ook de publieke docent-oefensetfunctie.
grant usage on schema bioscope_private to service_role;

create table if not exists bioscope_private.learner_signup_attempts (
  id bigint generated always as identity primary key,
  ip_hash text not null,
  created_at timestamptz not null default now()
);
create index if not exists learner_signup_attempts_ip_created_idx
  on bioscope_private.learner_signup_attempts(ip_hash, created_at desc);
-- The hourly signup RPC prunes expired rows on every request; support that global cleanup efficiently.
create index if not exists learner_signup_attempts_created_at_idx
  on bioscope_private.learner_signup_attempts(created_at);
revoke all on bioscope_private.learner_signup_attempts from public, anon, authenticated;
grant select, insert, delete on bioscope_private.learner_signup_attempts to service_role;
grant usage, select on sequence bioscope_private.learner_signup_attempts_id_seq to service_role;

create or replace function public.consume_bioscope_learner_signup_slot(p_ip_hash text)
returns boolean
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_count integer;
begin
  if p_ip_hash is null or length(p_ip_hash) <> 64 or p_ip_hash !~ '^[0-9a-f]{64}$' then
    return false;
  end if;
  perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(p_ip_hash, 0));
  delete from bioscope_private.learner_signup_attempts
   where created_at < now() - interval '24 hours';
  select count(*) into v_count
    from bioscope_private.learner_signup_attempts
   where ip_hash = p_ip_hash and created_at > now() - interval '1 hour';
  if v_count >= 100 then
    return false;
  end if;
  insert into bioscope_private.learner_signup_attempts(ip_hash) values (p_ip_hash);
  return true;
end;
$$;
revoke all on function public.consume_bioscope_learner_signup_slot(text) from public, anon, authenticated;
grant execute on function public.consume_bioscope_learner_signup_slot(text) to service_role;

-- Brute-force protection for learner code + PIN login.
-- Store only an HMAC of the client IP and normalized learner code; never the raw values.
create table if not exists bioscope_private.learner_login_attempts (
  id bigint generated always as identity primary key,
  login_hash text not null,
  created_at timestamptz not null default now()
);
create index if not exists learner_login_attempts_hash_created_idx
  on bioscope_private.learner_login_attempts(login_hash, created_at desc);
create index if not exists learner_login_attempts_created_at_idx
  on bioscope_private.learner_login_attempts(created_at);
revoke all on bioscope_private.learner_login_attempts from public, anon, authenticated;
grant select, insert, delete on bioscope_private.learner_login_attempts to service_role;
grant usage, select on sequence bioscope_private.learner_login_attempts_id_seq to service_role;

create or replace function public.consume_bioscope_learner_login_slot(p_login_hash text)
returns boolean
language plpgsql
security definer
set search_path = ''
as $
declare
  v_count integer;
begin
  if p_login_hash is null or length(p_login_hash) <> 64 or p_login_hash !~ '^[0-9a-f]{64}
  user_id uuid primary key references auth.users(id) on delete cascade,
  created_at timestamptz not null default now()
);
create table if not exists public.bioscope_learner_progress (
  user_id uuid not null references auth.users(id) on delete cascade,
  question_id text not null check (char_length(question_id) between 1 and 180),
  answer jsonb not null default '{}'::jsonb check (pg_catalog.jsonb_typeof(answer) = 'object' and pg_catalog.octet_length(answer::text) <= 16384),
  self_score smallint check (self_score is null or self_score between 0 and 100),
  answer_model_revealed boolean not null default false,
  updated_at timestamptz not null default now(),
  primary key(user_id, question_id)
);
create index if not exists bioscope_learner_progress_updated_idx
  on public.bioscope_learner_progress(user_id, updated_at desc);

create or replace function bioscope_private.touch_learner_progress_updated_at()
returns trigger
language plpgsql
set search_path = ''
as $learner_progress_timestamp$
begin
  new.updated_at := pg_catalog.now();
  return new;
end;
$learner_progress_timestamp$;
revoke all on function bioscope_private.touch_learner_progress_updated_at() from public, anon, authenticated;
drop trigger if exists bioscope_learner_progress_touch_updated_at on public.bioscope_learner_progress;
create trigger bioscope_learner_progress_touch_updated_at
  before insert or update on public.bioscope_learner_progress
  for each row execute function bioscope_private.touch_learner_progress_updated_at();

grant all on public.bioscope_learner_profiles, public.bioscope_learner_progress to service_role;

alter table public.bioscope_learner_profiles enable row level security;
alter table public.bioscope_learner_progress enable row level security;
revoke all on public.bioscope_learner_profiles, public.bioscope_learner_progress from public, anon;
grant select on public.bioscope_learner_profiles to authenticated;
grant select, insert, update, delete on public.bioscope_learner_progress to authenticated;

drop policy if exists "Learners read their own profile" on public.bioscope_learner_profiles;
create policy "Learners read their own profile"
  on public.bioscope_learner_profiles for select to authenticated
  using (
    user_id = (select auth.uid())
    and coalesce(((select auth.jwt())->>'is_anonymous')::boolean, true) = false
    and coalesce((select auth.jwt())->'app_metadata'->>'role','') not in ('admin','teacher')
  );

drop policy if exists "Learners manage their own progress" on public.bioscope_learner_progress;
create policy "Learners manage their own progress"
  on public.bioscope_learner_progress for all to authenticated
  using (
    user_id = (select auth.uid())
    and exists (select 1 from public.bioscope_learner_profiles p where p.user_id = (select auth.uid()))
    and coalesce(((select auth.jwt())->>'is_anonymous')::boolean, true) = false
    and coalesce((select auth.jwt())->'app_metadata'->>'role','') not in ('admin','teacher')
  )
  with check (
    user_id = (select auth.uid())
    and exists (select 1 from public.bioscope_learner_profiles p where p.user_id = (select auth.uid()))
    and coalesce(((select auth.jwt())->>'is_anonymous')::boolean, true) = false
    and coalesce((select auth.jwt())->'app_metadata'->>'role','') not in ('admin','teacher')
  );

-- Profielrecords worden uitsluitend door de account-Edge Function met service_role aangemaakt.
revoke insert, update, delete on public.bioscope_learner_profiles from authenticated;
 then
    return false;
  end if;
  perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(p_login_hash, 0));
  delete from bioscope_private.learner_login_attempts
   where created_at < now() - interval '24 hours';
  select count(*) into v_count
    from bioscope_private.learner_login_attempts
   where login_hash = p_login_hash and created_at > now() - interval '15 minutes';
  if v_count >= 10 then
    return false;
  end if;
  insert into bioscope_private.learner_login_attempts(login_hash) values (p_login_hash);
  return true;
end;
$;
revoke all on function public.consume_bioscope_learner_login_slot(text) from public, anon, authenticated;
grant execute on function public.consume_bioscope_learner_login_slot(text) to service_role;

create or replace function public.clear_bioscope_learner_login_slots(p_login_hash text)
returns void
language plpgsql
security definer
set search_path = ''
as $
begin
  if p_login_hash is null or length(p_login_hash) <> 64 or p_login_hash !~ '^[0-9a-f]{64}
  user_id uuid primary key references auth.users(id) on delete cascade,
  created_at timestamptz not null default now()
);
create table if not exists public.bioscope_learner_progress (
  user_id uuid not null references auth.users(id) on delete cascade,
  question_id text not null check (char_length(question_id) between 1 and 180),
  answer jsonb not null default '{}'::jsonb check (pg_catalog.jsonb_typeof(answer) = 'object' and pg_catalog.octet_length(answer::text) <= 16384),
  self_score smallint check (self_score is null or self_score between 0 and 100),
  answer_model_revealed boolean not null default false,
  updated_at timestamptz not null default now(),
  primary key(user_id, question_id)
);
create index if not exists bioscope_learner_progress_updated_idx
  on public.bioscope_learner_progress(user_id, updated_at desc);

create or replace function bioscope_private.touch_learner_progress_updated_at()
returns trigger
language plpgsql
set search_path = ''
as $learner_progress_timestamp$
begin
  new.updated_at := pg_catalog.now();
  return new;
end;
$learner_progress_timestamp$;
revoke all on function bioscope_private.touch_learner_progress_updated_at() from public, anon, authenticated;
drop trigger if exists bioscope_learner_progress_touch_updated_at on public.bioscope_learner_progress;
create trigger bioscope_learner_progress_touch_updated_at
  before insert or update on public.bioscope_learner_progress
  for each row execute function bioscope_private.touch_learner_progress_updated_at();

grant all on public.bioscope_learner_profiles, public.bioscope_learner_progress to service_role;

alter table public.bioscope_learner_profiles enable row level security;
alter table public.bioscope_learner_progress enable row level security;
revoke all on public.bioscope_learner_profiles, public.bioscope_learner_progress from public, anon;
grant select on public.bioscope_learner_profiles to authenticated;
grant select, insert, update, delete on public.bioscope_learner_progress to authenticated;

drop policy if exists "Learners read their own profile" on public.bioscope_learner_profiles;
create policy "Learners read their own profile"
  on public.bioscope_learner_profiles for select to authenticated
  using (
    user_id = (select auth.uid())
    and coalesce(((select auth.jwt())->>'is_anonymous')::boolean, true) = false
    and coalesce((select auth.jwt())->'app_metadata'->>'role','') not in ('admin','teacher')
  );

drop policy if exists "Learners manage their own progress" on public.bioscope_learner_progress;
create policy "Learners manage their own progress"
  on public.bioscope_learner_progress for all to authenticated
  using (
    user_id = (select auth.uid())
    and exists (select 1 from public.bioscope_learner_profiles p where p.user_id = (select auth.uid()))
    and coalesce(((select auth.jwt())->>'is_anonymous')::boolean, true) = false
    and coalesce((select auth.jwt())->'app_metadata'->>'role','') not in ('admin','teacher')
  )
  with check (
    user_id = (select auth.uid())
    and exists (select 1 from public.bioscope_learner_profiles p where p.user_id = (select auth.uid()))
    and coalesce(((select auth.jwt())->>'is_anonymous')::boolean, true) = false
    and coalesce((select auth.jwt())->'app_metadata'->>'role','') not in ('admin','teacher')
  );

-- Profielrecords worden uitsluitend door de account-Edge Function met service_role aangemaakt.
revoke insert, update, delete on public.bioscope_learner_profiles from authenticated;
 then
    return;
  end if;
  perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(p_login_hash, 0));
  delete from bioscope_private.learner_login_attempts where login_hash = p_login_hash;
end;
$;
revoke all on function public.clear_bioscope_learner_login_slots(text) from public, anon, authenticated;
grant execute on function public.clear_bioscope_learner_login_slots(text) to service_role;

create table if not exists public.bioscope_learner_profiles (
  user_id uuid primary key references auth.users(id) on delete cascade,
  created_at timestamptz not null default now()
);
create table if not exists public.bioscope_learner_progress (
  user_id uuid not null references auth.users(id) on delete cascade,
  question_id text not null check (char_length(question_id) between 1 and 180),
  answer jsonb not null default '{}'::jsonb check (pg_catalog.jsonb_typeof(answer) = 'object' and pg_catalog.octet_length(answer::text) <= 16384),
  self_score smallint check (self_score is null or self_score between 0 and 100),
  answer_model_revealed boolean not null default false,
  updated_at timestamptz not null default now(),
  primary key(user_id, question_id)
);
create index if not exists bioscope_learner_progress_updated_idx
  on public.bioscope_learner_progress(user_id, updated_at desc);

create or replace function bioscope_private.touch_learner_progress_updated_at()
returns trigger
language plpgsql
set search_path = ''
as $learner_progress_timestamp$
begin
  new.updated_at := pg_catalog.now();
  return new;
end;
$learner_progress_timestamp$;
revoke all on function bioscope_private.touch_learner_progress_updated_at() from public, anon, authenticated;
drop trigger if exists bioscope_learner_progress_touch_updated_at on public.bioscope_learner_progress;
create trigger bioscope_learner_progress_touch_updated_at
  before insert or update on public.bioscope_learner_progress
  for each row execute function bioscope_private.touch_learner_progress_updated_at();

grant all on public.bioscope_learner_profiles, public.bioscope_learner_progress to service_role;

alter table public.bioscope_learner_profiles enable row level security;
alter table public.bioscope_learner_progress enable row level security;
revoke all on public.bioscope_learner_profiles, public.bioscope_learner_progress from public, anon;
grant select on public.bioscope_learner_profiles to authenticated;
grant select, insert, update, delete on public.bioscope_learner_progress to authenticated;

drop policy if exists "Learners read their own profile" on public.bioscope_learner_profiles;
create policy "Learners read their own profile"
  on public.bioscope_learner_profiles for select to authenticated
  using (
    user_id = (select auth.uid())
    and coalesce(((select auth.jwt())->>'is_anonymous')::boolean, true) = false
    and coalesce((select auth.jwt())->'app_metadata'->>'role','') not in ('admin','teacher')
  );

drop policy if exists "Learners manage their own progress" on public.bioscope_learner_progress;
create policy "Learners manage their own progress"
  on public.bioscope_learner_progress for all to authenticated
  using (
    user_id = (select auth.uid())
    and exists (select 1 from public.bioscope_learner_profiles p where p.user_id = (select auth.uid()))
    and coalesce(((select auth.jwt())->>'is_anonymous')::boolean, true) = false
    and coalesce((select auth.jwt())->'app_metadata'->>'role','') not in ('admin','teacher')
  )
  with check (
    user_id = (select auth.uid())
    and exists (select 1 from public.bioscope_learner_profiles p where p.user_id = (select auth.uid()))
    and coalesce(((select auth.jwt())->>'is_anonymous')::boolean, true) = false
    and coalesce((select auth.jwt())->'app_metadata'->>'role','') not in ('admin','teacher')
  );

-- Profielrecords worden uitsluitend door de account-Edge Function met service_role aangemaakt.
revoke insert, update, delete on public.bioscope_learner_profiles from authenticated;
