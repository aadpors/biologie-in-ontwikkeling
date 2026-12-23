

-- Supabase performance: evaluate the JWT claim once per statement, not per row.
drop policy if exists "Users can read their own feedback" on public.publication_feedback;
create policy "Users can read their own feedback"
on public.publication_feedback for select to authenticated
using ((select auth.uid()) = user_id and ((select auth.jwt()) ->> 'is_anonymous') = 'true');

drop policy if exists "Users can insert their own feedback" on public.publication_feedback;
create policy "Users can insert their own feedback"
on public.publication_feedback for insert to authenticated
with check ((select auth.uid()) = user_id and ((select auth.jwt()) ->> 'is_anonymous') = 'true');

drop policy if exists "Users can update their own feedback" on public.publication_feedback;
create policy "Users can update their own feedback"
on public.publication_feedback for update to authenticated
using ((select auth.uid()) = user_id and ((select auth.jwt()) ->> 'is_anonymous') = 'true')
with check ((select auth.uid()) = user_id and ((select auth.jwt()) ->> 'is_anonymous') = 'true');

drop policy if exists "Users can delete their own feedback" on public.publication_feedback;
create policy "Users can delete their own feedback"
on public.publication_feedback for delete to authenticated
using ((select auth.uid()) = user_id and ((select auth.jwt()) ->> 'is_anonymous') = 'true');
