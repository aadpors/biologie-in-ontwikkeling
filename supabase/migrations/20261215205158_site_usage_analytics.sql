-- Privacyvriendelijke, geaggregeerde gebruiksstatistieken voor het BioScope-dashboard.
-- De eventtabel slaat geen account-, sessie-, IP-, cookie- of apparaatidentificatie op.

create table if not exists public.site_usage_events (
  id bigint generated always as identity primary key,
  event_type text not null check (event_type in (
    'page_view',
    'module_open',
    'context_navigate',
    'answer_model_open',
    'library_tab_open'
  )),
  page_key text not null check (page_key in ('home','practice','library')),
  created_at timestamptz not null default now()
);

create index if not exists site_usage_events_created_at_idx
  on public.site_usage_events (created_at desc);
create index if not exists site_usage_events_page_created_idx
  on public.site_usage_events (page_key, created_at desc);

alter table public.site_usage_events enable row level security;

revoke all on table public.site_usage_events from public, anon, authenticated;
revoke all on sequence public.site_usage_events_id_seq from public, anon, authenticated;
grant usage on sequence public.site_usage_events_id_seq to anon, authenticated;
grant insert (event_type, page_key) on public.site_usage_events to anon, authenticated;
grant select on public.site_usage_events to authenticated;

drop policy if exists "Public can record approved BioScope usage events" on public.site_usage_events;
create policy "Public can record approved BioScope usage events"
  on public.site_usage_events
  for insert
  to anon, authenticated
  with check (
    event_type in ('page_view','module_open','context_navigate','answer_model_open','library_tab_open')
    and page_key in ('home','practice','library')
  );

drop policy if exists "Permanent BioScope admins can read usage events" on public.site_usage_events;
create policy "Permanent BioScope admins can read usage events"
  on public.site_usage_events
  for select
  to authenticated
  using (
    (select auth.jwt()) -> 'app_metadata' ->> 'role' = 'admin'
    and coalesce(((select auth.jwt()) ->> 'is_anonymous')::boolean, false) = false
  );
