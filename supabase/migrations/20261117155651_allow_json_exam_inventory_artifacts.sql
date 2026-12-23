update storage.buckets
set allowed_mime_types = (
  select array_agg(distinct mime)
  from unnest(coalesce(allowed_mime_types, '{}'::text[]) || array['application/json']::text[]) as mime
)
where id = 'exam-inbox';
