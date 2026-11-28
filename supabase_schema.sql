-- Run this once in Supabase: SQL Editor > New query > paste > Run.

create table if not exists profiles (
  code        text primary key,
  rate        numeric not null default 13,
  updated_at  timestamptz not null default now()
);

create table if not exists appliances (
  id            bigint generated always as identity primary key,
  profile_code  text not null references profiles(code) on delete cascade,
  name          text not null,
  watts         numeric not null,
  qty           integer not null default 1,
  hours         numeric not null
);

create table if not exists bill_history (
  profile_code  text not null references profiles(code) on delete cascade,
  month         integer not null check (month between 1 and 12),
  kwh           numeric not null,
  bill          numeric not null,
  position      integer not null default 0,
  primary key (profile_code, month)
);

-- Simple school-project setup: the app talks to these tables with the anon key.
-- (No personal data is stored: only a nickname-style profile code, appliances and bills.)
alter table profiles      disable row level security;
alter table appliances    disable row level security;
alter table bill_history  disable row level security;
