-- Persist user-entered time-of-use bands and appliance scheduling preferences.
begin;
alter table public.profiles add column if not exists tou_bands jsonb not null default '[]'::jsonb;
alter table public.appliances add column if not exists shiftable boolean not null default false;
alter table public.appliances add column if not exists start_hour numeric not null default 18;

create or replace function public.kw_load_household()
returns jsonb language sql stable security invoker set search_path = '' as $$
  select jsonb_build_object(
    'rate', p.rate,
    'tou_bands', p.tou_bands,
    'appliances', coalesce((select jsonb_agg(jsonb_build_object(
        'name', a.name, 'watts', a.watts, 'qty', a.qty, 'hours', a.hours,
        'shiftable', a.shiftable, 'start_hour', a.start_hour) order by a.id)
      from public.appliances a where a.user_id = p.user_id), '[]'::jsonb),
    'history', coalesce((select jsonb_agg(jsonb_build_object(
        'year', h.year, 'month', h.month, 'days', h.days, 'kwh', h.kwh, 'bill', h.bill) order by h.year, h.month)
      from public.bill_history h where h.user_id = p.user_id), '[]'::jsonb)
  ) from public.profiles p where p.user_id = (select auth.uid());
$$;

drop function if exists public.kw_save_household(numeric, jsonb, jsonb);
create or replace function public.kw_save_household(p_rate numeric, p_appliances jsonb, p_history jsonb, p_tou_bands jsonb)
returns void language plpgsql security invoker set search_path = '' as $$
declare owner_id uuid := auth.uid();
begin
  if owner_id is null then raise exception 'Sign in to save your household' using errcode = '42501'; end if;
  insert into public.profiles(user_id, rate, tou_bands) values (owner_id, p_rate, coalesce(p_tou_bands, '[]'::jsonb))
    on conflict (user_id) do update set rate = excluded.rate, tou_bands = excluded.tou_bands, updated_at = now();
  delete from public.appliances where user_id = owner_id;
  insert into public.appliances(user_id, name, watts, qty, hours, shiftable, start_hour)
    select owner_id, item->>'name', (item->>'watts')::numeric, (item->>'qty')::integer, (item->>'hours')::numeric,
           coalesce((item->>'shiftable')::boolean, false), coalesce((item->>'start_hour')::numeric, 18)
    from jsonb_array_elements(p_appliances) with ordinality as a(item, position) order by position;
  delete from public.bill_history where user_id = owner_id;
  insert into public.bill_history(user_id, year, month, days, kwh, bill, position)
    select owner_id, (item->>'year')::integer, (item->>'month')::integer, coalesce((item->>'days')::integer,30),
           (item->>'kwh')::numeric, (item->>'bill')::numeric, position
    from jsonb_array_elements(p_history) with ordinality as h(item, position) order by position;
end;
$$;
revoke all on function public.kw_load_household(), public.kw_save_household(numeric,jsonb,jsonb,jsonb) from public, anon;
grant execute on function public.kw_load_household(), public.kw_save_household(numeric,jsonb,jsonb,jsonb) to authenticated;
notify pgrst, 'reload schema';
commit;
