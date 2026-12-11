-- Run in the Supabase SQL editor. Preserve anonymous profiles without assigning unverified ownership.
begin;
do $legacy$
begin
  if exists (select from information_schema.columns where table_schema = 'public'
             and table_name = 'profiles' and column_name = 'code') then
    create schema if not exists kw_legacy;
    revoke all on schema kw_legacy from public, anon, authenticated;
    alter table public.profiles set schema kw_legacy;
    alter table public.appliances set schema kw_legacy;
    alter table public.bill_history set schema kw_legacy;
    alter table kw_legacy.profiles enable row level security;
    alter table kw_legacy.appliances enable row level security;
    alter table kw_legacy.bill_history enable row level security;
    revoke all on all tables in schema kw_legacy from public, anon, authenticated;
    revoke all on all sequences in schema kw_legacy from public, anon, authenticated;
  end if;
end
$legacy$;

create table if not exists public.profiles (
  user_id uuid primary key references auth.users(id) on delete cascade,
  rate numeric not null default 13,
  updated_at timestamptz not null default now()
);

create table if not exists public.appliances (
  id bigint generated always as identity primary key,
  user_id uuid not null references auth.users(id) on delete cascade,
  name text not null,
  watts numeric not null,
  qty integer not null default 1,
  hours numeric not null
);

create index if not exists appliances_user_id_idx on public.appliances (user_id, id);

create table if not exists public.bill_history (
  user_id uuid not null references auth.users(id) on delete cascade,
  year integer not null check (year between 2000 and 2100),
  month integer not null check (month between 1 and 12),
  days integer not null default 30 check (days between 1 and 60),
  kwh numeric not null,
  bill numeric not null,
  position integer not null default 0,
  primary key (user_id, year, month)
);

-- A single owner policy covers reading, writing, and changes to the owner column.
do $policies$
declare
  tbl text;
begin
  foreach tbl in array array['profiles','appliances','bill_history'] loop
    execute format('alter table public.%I enable row level security', tbl);
    execute format('revoke all on public.%I from public, anon, authenticated', tbl);
    execute format('grant select, insert, update, delete on public.%I to authenticated', tbl);
    execute format('drop policy if exists household_owner on public.%I', tbl);
    execute format(
      'create policy household_owner on public.%I for all to authenticated
       using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id)', tbl);
  end loop;
end
$policies$;

-- Read the settings and both ordered lists from the same database snapshot.
create or replace function public.kw_load_household()
returns jsonb language sql stable security invoker set search_path = '' as $$
  select jsonb_build_object(
    'rate', p.rate,
    'appliances', coalesce((select jsonb_agg(jsonb_build_object(
        'name', a.name, 'watts', a.watts, 'qty', a.qty, 'hours', a.hours) order by a.id)
      from public.appliances a where a.user_id = p.user_id), '[]'::jsonb),
    'history', coalesce((select jsonb_agg(jsonb_build_object(
        'year', h.year, 'month', h.month, 'days', h.days, 'kwh', h.kwh, 'bill', h.bill) order by h.year, h.month)
      from public.bill_history h where h.user_id = p.user_id), '[]'::jsonb)
  ) from public.profiles p where p.user_id = (select auth.uid());
$$;

-- The upsert locks this user's profile until both lists are saved. Errors roll back the whole save.
create or replace function public.kw_save_household(p_rate numeric, p_appliances jsonb, p_history jsonb)
returns void language plpgsql security invoker set search_path = '' as $$
declare
  owner_id uuid := auth.uid();
begin
  if owner_id is null then
    raise exception 'Sign in to save your household' using errcode = '42501';
  end if;
  insert into public.profiles(user_id, rate) values (owner_id, p_rate)
    on conflict (user_id) do update set rate = excluded.rate, updated_at = now();

  delete from public.appliances where user_id = owner_id;
  insert into public.appliances(user_id, name, watts, qty, hours)
    select owner_id, item->>'name', (item->>'watts')::numeric,
           (item->>'qty')::integer, (item->>'hours')::numeric
    from jsonb_array_elements(p_appliances) with ordinality as a(item, position)
    order by position;

  delete from public.bill_history where user_id = owner_id;
  insert into public.bill_history(user_id, year, month, days, kwh, bill, position)
    select owner_id, (item->>'year')::integer, (item->>'month')::integer, coalesce((item->>'days')::integer,30), (item->>'kwh')::numeric,
           (item->>'bill')::numeric, (position-1)::integer
    from jsonb_array_elements(p_history) with ordinality as h(item, position);
end;
$$;

revoke all on function public.kw_load_household(), public.kw_save_household(numeric,jsonb,jsonb) from public, anon;
grant execute on function public.kw_load_household(), public.kw_save_household(numeric,jsonb,jsonb) to authenticated;

notify pgrst, 'reload schema';
commit;
