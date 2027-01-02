-- Keep the private exam inbox restricted to bounded PDF source files
-- and small JSON inventory manifests. ZIP extraction in Edge Functions is
-- disabled until a separately reviewed streaming implementation exists.
begin;

update storage.buckets
set
  public = false,
  file_size_limit = 16777216,
  allowed_mime_types = array['application/pdf', 'application/json']::text[]
where id = 'exam-inbox';

do $$
begin
  if not exists (
    select 1
    from storage.buckets
    where id = 'exam-inbox'
      and public = false
      and file_size_limit = 16777216
      and allowed_mime_types = array['application/pdf', 'application/json']::text[]
  ) then
    raise exception 'The private exam-inbox bucket could not be restricted as expected.';
  end if;
end
$$;

commit;
