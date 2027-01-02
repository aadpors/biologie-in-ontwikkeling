-- BioScope: gebruikers kunnen problemen melden; uitsluitend permanente admins kunnen meldingen lezen en afhandelen.
begin;

create table if not exists public.bioscope_problem_reports (
  id uuid primary key default gen_random_uuid(),
  category text not null check (category in (
    'content_error',
    'unclear_content',
    'technical_issue',
    'image_or_source',
    'other'
  )),
  description text not null check (
    char_length(btrim(description)) between 10 and 3000
  ),
  page_key text not null check (page_key in (
    'home',
    'practice',
    'teacher',
    'shared_practice',
    'teacher_report',
    'conversation',
    'other'
  )),
  page_path text not null check (
    char_length(page_path) between 1 and 240
    and position('?' in page_path) = 0
    and position('#' in page_path) = 0
  ),
  page_title text not null check (char_length(page_title) between 1 and 180),
  report_origin text not null check (report_origin in ('page', 'question')),
  question_id text check (question_id is null or char_length(question_id) between 1 and 180),
  question_number smallint check (question_number is null or question_number between 1 and 99),
  exam_level text check (exam_level is null or exam_level in ('havo', 'vwo')),
  exam_year smallint check (exam_year is null or exam_year between 2000 and 2100),
  exam_period smallint check (exam_period is null or exam_period between 1 and 3),
  context_label text check (context_label is null or char_length(context_label) <= 240),
  status text not null default 'new' check (status in ('new', 'in_progress', 'resolved')),
  admin_note text check (admin_note is null or char_length(admin_note) <= 1000),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  resolved_at timestamptz,
  constraint bioscope_problem_reports_origin_check check (
    (report_origin = 'page' and question_id is null)
    or (report_origin = 'question' and question_id is not null)
  )
);

create index if not exists bioscope_problem_reports_created_idx
  on public.bioscope_problem_reports (created_at desc);
create index if not exists bioscope_problem_reports_status_created_idx
  on public.bioscope_problem_reports (status, created_at desc);
create index if not exists bioscope_problem_reports_question_idx
  on public.bioscope_problem_reports (question_id, created_at desc)
  where question_id is not null;

alter table public.bioscope_problem_reports enable row level security;

revoke all on table public.bioscope_problem_reports from public, anon, authenticated;
grant select on public.bioscope_problem_reports to authenticated;
grant update (status, admin_note, updated_at, resolved_at)
  on public.bioscope_problem_reports to authenticated;
grant select on public.bioscope_problem_reports to service_role;
grant insert (
  category, description, page_key, page_path, page_title, report_origin,
  question_id, question_number, exam_level, exam_year, exam_period, context_label
) on public.bioscope_problem_reports to service_role;

drop policy if exists "Permanent BioScope admins can read problem reports" on public.bioscope_problem_reports;
create policy "Permanent BioScope admins can read problem reports"
  on public.bioscope_problem_reports
  for select
  to authenticated
  using (
    (select auth.jwt()) -> 'app_metadata' ->> 'role' = 'admin'
    and ((select auth.jwt()) ->> 'is_anonymous')::boolean = false
  );

drop policy if exists "Permanent BioScope admins can update problem reports" on public.bioscope_problem_reports;
create policy "Permanent BioScope admins can update problem reports"
  on public.bioscope_problem_reports
  for update
  to authenticated
  using (
    (select auth.jwt()) -> 'app_metadata' ->> 'role' = 'admin'
    and ((select auth.jwt()) ->> 'is_anonymous')::boolean = false
  )
  with check (
    (select auth.jwt()) -> 'app_metadata' ->> 'role' = 'admin'
    and ((select auth.jwt()) ->> 'is_anonymous')::boolean = false
  );

-- Auth MFA-factor records are intentionally not directly readable by browser roles.
-- This private SECURITY DEFINER helper reveals only whether the current caller has
-- a verified factor; it accepts no user ID and is not exposed through the Data API.
create or replace function bioscope_private.current_user_has_verified_mfa_factor()
returns boolean
language sql
stable
security definer
set search_path = ''
as $fn$
  select (select auth.uid()) is not null
    and exists (
      select 1
      from auth.mfa_factors factor
      where factor.user_id = (select auth.uid())
        and factor.status = 'verified'
    );
$fn$;

revoke all on function bioscope_private.current_user_has_verified_mfa_factor() from public, anon, authenticated;
grant usage on schema bioscope_private to authenticated;
grant execute on function bioscope_private.current_user_has_verified_mfa_factor() to authenticated;

-- A permanent admin role alone is insufficient for the sensitive report inbox.
-- These restrictive policies require a verified second factor (AAL2) in the JWT.
drop policy if exists "Problem reports require AAL2 for reading" on public.bioscope_problem_reports;
create policy "Problem reports require AAL2 for reading"
  on public.bioscope_problem_reports
  as restrictive
  for select
  to authenticated
  using (
    (select auth.jwt()) ->> 'aal' = 'aal2'
    and (select bioscope_private.current_user_has_verified_mfa_factor())
  );

drop policy if exists "Problem reports require AAL2 for updates" on public.bioscope_problem_reports;
create policy "Problem reports require AAL2 for updates"
  on public.bioscope_problem_reports
  as restrictive
  for update
  to authenticated
  using (
    (select auth.jwt()) ->> 'aal' = 'aal2'
    and (select bioscope_private.current_user_has_verified_mfa_factor())
  )
  with check (
    (select auth.jwt()) ->> 'aal' = 'aal2'
    and (select bioscope_private.current_user_has_verified_mfa_factor())
  );

comment on table public.bioscope_problem_reports is
  'Gebruikersmeldingen voor BioScope. Geen gebruikersidentificatie, leerlingantwoorden, IP-adressen of URL-queryparameters opslaan. Alleen permanente admins mogen lezen en afhandelen.';

commit;
