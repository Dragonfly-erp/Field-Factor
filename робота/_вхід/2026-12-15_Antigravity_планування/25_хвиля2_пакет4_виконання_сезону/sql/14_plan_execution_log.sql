-- 14 · Журнал виконання сезону (План ↔ Факт) · 18.12.2026
-- Окрема additive-таблиця: не чіпає `intake_operation_facts` (історія імпорту) та `brain_run`.
-- RLS/GRANT доопрацьовано Claude Code за зразком чинних plan_approval / plan_decision (18.12).

create table if not exists public.plan_execution_log (
  id                uuid primary key default gen_random_uuid(),
  organization_id   uuid not null,
  season            integer not null check (season between 2024 and 2040),
  field_id          text not null,  -- text, як у plan_decision.field_id
  plan_approval_ref text not null,
  snapshot_sha256   text not null default '',
  step              text not null check (step in ('ротація','посів','живлення','захист','обробіток','збирання','бюджет')),
  task_ref          text not null,
  status            text not null check (status in ('за_планом','зі_змінами','не_виконано','скасовано')),
  fact              jsonb not null default '{}'::jsonb,
  date_event        date not null,
  date_known        timestamptz not null default now(),
  source            text not null check (source in ('клік','excel','форма')),
  notes             text,
  created_at        timestamptz not null default now(),
  updated_at        timestamptz not null default now()
);

comment on table public.plan_execution_log is 'Факт виконання затвердженого плану сезону (План ≠ Виконання ≠ Результат). Прив''язано до plan_approval.snapshot_sha256. Excel-журнали імпортуються сюди із source=''excel''.';

create index if not exists idx_plan_execution_log_org_season_field
  on public.plan_execution_log (organization_id, season, field_id);

create index if not exists idx_plan_execution_log_org_season_task
  on public.plan_execution_log (organization_id, season, task_ref);

alter table public.plan_execution_log enable row level security;

-- Права: без anon, без TRUNCATE і DELETE (журнал; виправлення — UPDATE або новий запис).
revoke all on public.plan_execution_log from anon, authenticated;
grant select, insert, update on public.plan_execution_log to authenticated;

-- Політики за зразком чинної "Plan approval farm access" (private.farm_resources_allowed).
create policy "Plan execution log select" on public.plan_execution_log
  for select to authenticated
  using ((select private.farm_resources_allowed(plan_execution_log.organization_id)));
create policy "Plan execution log insert" on public.plan_execution_log
  for insert to authenticated
  with check ((select private.farm_resources_allowed(plan_execution_log.organization_id)));
create policy "Plan execution log update" on public.plan_execution_log
  for update to authenticated
  using ((select private.farm_resources_allowed(plan_execution_log.organization_id)))
  with check ((select private.farm_resources_allowed(plan_execution_log.organization_id)));

create or replace function public.plan_execution_log_touch() returns trigger
language plpgsql set search_path = '' as $$
begin new.updated_at := now(); return new; end $$;
revoke all on function public.plan_execution_log_touch() from public, anon, authenticated;

create trigger trg_plan_execution_log_touch before update on public.plan_execution_log
  for each row execute function public.plan_execution_log_touch();
