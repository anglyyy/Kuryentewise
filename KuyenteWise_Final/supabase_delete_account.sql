-- Run once in the Supabase SQL editor. Lets a signed-in user delete only their own account.
-- Profiles, appliances and bills are removed with it (on delete cascade).
begin;
create or replace function public.kw_delete_account()
returns void language plpgsql security definer set search_path = '' as $$
begin
  if auth.uid() is null then
    raise exception 'Sign in to delete your account' using errcode = '42501';
  end if;
  delete from auth.users where id = auth.uid();
end;
$$;
revoke all on function public.kw_delete_account() from public, anon;
grant execute on function public.kw_delete_account() to authenticated;
notify pgrst, 'reload schema';
commit;
