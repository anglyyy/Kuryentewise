-- Apply after the original schema or auth migration.
begin;
alter table public.bill_history add column if not exists year integer;
alter table public.bill_history add column if not exists days integer;
with ordered as (
 select user_id,ctid,month,position,
  sum(case when previous_month is not null and month < previous_month then 1 else 0 end)
    over(partition by user_id order by position,month rows between unbounded preceding and current row) as wraps,
  max(case when previous_month is not null and month < previous_month then 1 else 0 end)
    over(partition by user_id) as total_wraps,
  first_value(month) over(partition by user_id order by position desc,month desc) as newest_month
 from (select user_id,ctid,month,position,lag(month) over(partition by user_id order by position,month) previous_month from public.bill_history) ordered_months
), assigned as (
 select *, (extract(year from current_date)::integer - case when newest_month > extract(month from current_date)::integer then 1 else 0 end) as newest_year from ordered
)
update public.bill_history b
set year=coalesce(b.year, a.newest_year - (a.total_wraps-a.wraps)), days=coalesce(b.days,30)
from assigned a where b.ctid=a.ctid;

alter table public.bill_history alter column year set not null;
alter table public.bill_history alter column days set default 30;
alter table public.bill_history alter column days set not null;
alter table public.bill_history drop constraint if exists bill_history_pkey;
alter table public.bill_history add constraint bill_history_pkey primary key(user_id,year,month);
alter table public.bill_history drop constraint if exists bill_history_days_check;
alter table public.bill_history drop constraint if exists bill_history_year_check;
alter table public.bill_history add constraint bill_history_days_check check(days between 1 and 60);
alter table public.bill_history add constraint bill_history_year_check check(year between 2000 and 2100);
create or replace function public.kw_load_household() returns jsonb language sql stable security invoker set search_path='' as $$
 select jsonb_build_object('rate',p.rate,'appliances',coalesce((select jsonb_agg(jsonb_build_object('name',a.name,'watts',a.watts,'qty',a.qty,'hours',a.hours) order by a.id) from public.appliances a where a.user_id=p.user_id),'[]'::jsonb),'history',coalesce((select jsonb_agg(jsonb_build_object('year',h.year,'month',h.month,'days',h.days,'kwh',h.kwh,'bill',h.bill) order by h.year,h.month) from public.bill_history h where h.user_id=p.user_id),'[]'::jsonb)) from public.profiles p where p.user_id=(select auth.uid());
$$;
create or replace function public.kw_save_household(p_rate numeric,p_appliances jsonb,p_history jsonb) returns void language plpgsql security invoker set search_path='' as $$
declare owner_id uuid:=auth.uid();
begin
 if owner_id is null then raise exception 'Sign in to save your household' using errcode='42501'; end if;
 insert into public.profiles(user_id,rate) values(owner_id,p_rate) on conflict(user_id) do update set rate=excluded.rate,updated_at=now();
 delete from public.appliances where user_id=owner_id;
 insert into public.appliances(user_id,name,watts,qty,hours) select owner_id,item->>'name',(item->>'watts')::numeric,(item->>'qty')::integer,(item->>'hours')::numeric from jsonb_array_elements(p_appliances) with ordinality as a(item,position) order by position;
 delete from public.bill_history where user_id=owner_id;
 insert into public.bill_history(user_id,year,month,days,kwh,bill,position) select owner_id,(item->>'year')::integer,(item->>'month')::integer,coalesce((item->>'days')::integer,30),(item->>'kwh')::numeric,(item->>'bill')::numeric,(position-1)::integer from jsonb_array_elements(p_history) with ordinality as h(item,position);
end; $$;
notify pgrst,'reload schema';
commit;
