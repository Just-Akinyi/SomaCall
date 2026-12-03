-- Run this in Supabase SQL Editor before starting the app.
create extension if not exists pgcrypto;

create table if not exists public.admin_users (
  user_id uuid primary key references auth.users(id) on delete cascade,
  created_at timestamptz not null default now()
);

create table if not exists public.learners (
  id uuid primary key default gen_random_uuid(),
  display_name text,
  phone_number text,
  grade_level text,
  preferred_language text default 'English',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.call_logs (
  id uuid primary key default gen_random_uuid(),
  call_id text not null unique,
  room_name text,
  learner_id uuid references public.learners(id) on delete set null,
  phone_number text,
  direction text not null default 'inbound',
  status text not null default 'started',
  started_at timestamptz not null default now(),
  ended_at timestamptz,
  duration_seconds integer not null default 0 check (duration_seconds >= 0),
  subject text,
  grade_level text,
  summary text,
  error text,
  created_at timestamptz not null default now()
);

create table if not exists public.tutor_events (
  id uuid primary key default gen_random_uuid(),
  event_type text not null,
  phone_number text,
  call_id text,
  room_name text,
  details text,
  created_at timestamptz not null default now()
);

create index if not exists call_logs_started_at_idx on public.call_logs(started_at desc);
create index if not exists call_logs_phone_idx on public.call_logs(phone_number);
create index if not exists tutor_events_created_at_idx on public.tutor_events(created_at desc);

alter table public.admin_users enable row level security;
alter table public.learners enable row level security;
alter table public.call_logs enable row level security;
alter table public.tutor_events enable row level security;

-- SECURITY DEFINER avoids recursive RLS evaluation when checking admin_users.
create or replace function public.is_homework_buddy_admin()
returns boolean
language sql
stable
security definer
set search_path = public
as $$
  select exists (select 1 from public.admin_users where user_id = auth.uid());
$$;
revoke all on function public.is_homework_buddy_admin() from public;
grant execute on function public.is_homework_buddy_admin() to authenticated;

-- Only authenticated, explicitly allow-listed admins can read dashboard data.
create policy "admins can read admin list" on public.admin_users
for select to authenticated using (public.is_homework_buddy_admin());
create policy "admins can read learners" on public.learners
for select to authenticated using (public.is_homework_buddy_admin());
create policy "admins can read calls" on public.call_logs
for select to authenticated using (public.is_homework_buddy_admin());
create policy "admins can read events" on public.tutor_events
for select to authenticated using (public.is_homework_buddy_admin());

-- Agent writes use the server-side service-role key, which bypasses RLS.
-- Do not expose that key in Streamlit/browser code or commit it to Git.
