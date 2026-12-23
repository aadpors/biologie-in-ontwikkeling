-- Maak publicatiestemmen accountgebonden voor BioScope-docenten.
-- Historische anonieme rijen blijven bestaan en blijven meetellen in totalen.
-- Er wordt geen bestaande stem verwijderd of aan een account toegewezen.

alter table public.publication_feedback enable row level security;

revoke all on table public.publication_feedback from public, anon;
grant select, insert, update, delete on table public.publication_feedback to authenticated;

-- The checked-in bootstrap migration predates audience-scoped voting, while
-- production already has this three-column key. Align clean local databases
-- with production without rebuilding an already-correct production primary key.
do $migration$
declare
  v_primary_key_name text;
  v_primary_key_definition text;
begin
  select conname, pg_get_constraintdef(oid)
    into v_primary_key_name, v_primary_key_definition
  from pg_constraint
  where conrelid = 'public.publication_feedback'::regclass
    and contype = 'p';

  if v_primary_key_definition is distinct from
     'PRIMARY KEY (user_id, publication_id, audience)' then
    if v_primary_key_name is not null then
      execute format(
        'alter table public.publication_feedback drop constraint %I',
        v_primary_key_name
      );
    end if;

    alter table public.publication_feedback
      add constraint publication_feedback_pkey
      primary key (user_id, publication_id, audience);
  end if;
end
$migration$;

drop policy if exists "Users can read their own feedback" on public.publication_feedback;
drop policy if exists "Users can insert their own feedback" on public.publication_feedback;
drop policy if exists "Users can update their own feedback" on public.publication_feedback;
drop policy if exists "Users can delete their own feedback" on public.publication_feedback;

drop policy if exists "Teachers can read their own publication feedback" on public.publication_feedback;
create policy "Teachers can read their own publication feedback"
on public.publication_feedback
for select
to authenticated
using (
  (select auth.uid()) = user_id
  and (select auth.jwt()) -> 'app_metadata' ->> 'role' in ('teacher', 'admin')
  and coalesce(((select auth.jwt()) ->> 'is_anonymous')::boolean, false) = false
);

drop policy if exists "Teachers can insert their own publication feedback" on public.publication_feedback;
create policy "Teachers can insert their own publication feedback"
on public.publication_feedback
for insert
to authenticated
with check (
  (select auth.uid()) = user_id
  and (select auth.jwt()) -> 'app_metadata' ->> 'role' in ('teacher', 'admin')
  and coalesce(((select auth.jwt()) ->> 'is_anonymous')::boolean, false) = false
);

drop policy if exists "Teachers can update their own publication feedback" on public.publication_feedback;
create policy "Teachers can update their own publication feedback"
on public.publication_feedback
for update
to authenticated
using (
  (select auth.uid()) = user_id
  and (select auth.jwt()) -> 'app_metadata' ->> 'role' in ('teacher', 'admin')
  and coalesce(((select auth.jwt()) ->> 'is_anonymous')::boolean, false) = false
)
with check (
  (select auth.uid()) = user_id
  and (select auth.jwt()) -> 'app_metadata' ->> 'role' in ('teacher', 'admin')
  and coalesce(((select auth.jwt()) ->> 'is_anonymous')::boolean, false) = false
);

drop policy if exists "Teachers can delete their own publication feedback" on public.publication_feedback;
create policy "Teachers can delete their own publication feedback"
on public.publication_feedback
for delete
to authenticated
using (
  (select auth.uid()) = user_id
  and (select auth.jwt()) -> 'app_metadata' ->> 'role' in ('teacher', 'admin')
  and coalesce(((select auth.jwt()) ->> 'is_anonymous')::boolean, false) = false
);

-- De gezamenlijke cijfers zijn geaggregeerd en bevatten geen account-ID's.
-- Ze blijven beschikbaar op de openbare bibliotheek. De SECURITY DEFINER-helper
-- levert uitsluitend aantallen per publicatie en doelgroep terug.
create or replace function private.publication_feedback_totals()
returns table (
  publication_id text,
  audience text,
  interesting_count bigint,
  not_interesting_count bigint
)
language sql
stable
security definer
set search_path = ''
as $function$
  select
    f.publication_id,
    f.audience,
    count(*) filter (where f.rating = 'interesting') as interesting_count,
    count(*) filter (where f.rating = 'not') as not_interesting_count
  from public.publication_feedback f
  group by f.publication_id, f.audience;
$function$;

revoke all on function private.publication_feedback_totals() from public, anon, authenticated;
grant usage on schema private to anon, authenticated;
grant execute on function private.publication_feedback_totals() to anon, authenticated;

-- De publieke wrapper geeft uitsluitend geaggregeerde totalen terug.
-- Geen individuele stemmen of identifiers worden via deze RPC blootgesteld.
create or replace function public.publication_feedback_totals()
returns table (
  publication_id text,
  audience text,
  interesting_count bigint,
  not_interesting_count bigint
)
language sql
stable
security invoker
set search_path = ''
as $function$
  select * from private.publication_feedback_totals();
$function$;

revoke all on function public.publication_feedback_totals() from public, anon, authenticated;
grant execute on function public.publication_feedback_totals() to anon, authenticated;

comment on function public.publication_feedback_totals() is
  'Public, aggregate-only publication feedback totals. Exposes counts per publication and audience, never individual rows or user identifiers.';
