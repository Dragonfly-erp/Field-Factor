-- 15 · Колії Tracks і журнал видач VRA · 18.12.2026 (Claude Code; за РЕЦЕНЗІЯ_аудиту_W3B.md)
-- Additive: нові таблиці; plan_* і plan_execution_log не чіпає.

create table if not exists public.field_tracks_plan (
  id                 uuid primary key default gen_random_uuid(),
  organization_id    uuid not null references public.organizations(id) on delete cascade,
  field_id           text not null,
  season             integer not null check (season between 2024 and 2040),
  title              text not null check (char_length(trim(title)) >= 1),
  mode               text not null default '',
  equipment_snapshot jsonb not null default '{}'::jsonb,
  plan_payload       jsonb not null default '{}'::jsonb,
  geometry_sha256    text not null default '',  -- лише довідково (рахує браузер)
  created_at         timestamptz not null default now(),
  updated_at         timestamptz not null default now(),
  constraint field_tracks_plan_payload_size check (octet_length(plan_payload::text) <= 2097152),
  constraint field_tracks_plan_equipment_size check (octet_length(equipment_snapshot::text) <= 262144)
);
create index if not exists idx_field_tracks_plan_org_season_field on public.field_tracks_plan (organization_id, season, field_id);
alter table public.field_tracks_plan enable row level security;
revoke all on public.field_tracks_plan from anon, authenticated;
grant select, insert, update, delete on public.field_tracks_plan to authenticated;
create policy "Field tracks plan select" on public.field_tracks_plan for select to authenticated
  using ((select private.farm_resources_allowed(field_tracks_plan.organization_id)));
create policy "Field tracks plan insert" on public.field_tracks_plan for insert to authenticated
  with check ((select private.farm_resources_allowed(field_tracks_plan.organization_id)));
create policy "Field tracks plan update" on public.field_tracks_plan for update to authenticated
  using ((select private.farm_resources_allowed(field_tracks_plan.organization_id)))
  with check ((select private.farm_resources_allowed(field_tracks_plan.organization_id)));
create policy "Field tracks plan delete" on public.field_tracks_plan for delete to authenticated
  using ((select private.farm_resources_allowed(field_tracks_plan.organization_id)));

create or replace function public.field_tracks_plan_touch() returns trigger
language plpgsql set search_path = '' as $$
begin new.updated_at := now(); return new; end $$;
revoke all on function public.field_tracks_plan_touch() from public, anon, authenticated;
create trigger trg_field_tracks_plan_touch before update on public.field_tracks_plan
  for each row execute function public.field_tracks_plan_touch();

create table if not exists public.field_vra_export (
  id              uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id) on delete cascade,
  field_id        text not null,
  season          integer not null check (season between 2024 and 2040),
  step            text not null check (step in ('ротація','посів','живлення','захист','обробіток','збирання','бюджет')),
  snapshot_sha256 text not null check (char_length(snapshot_sha256) > 0),
  zone_rates      jsonb not null default '{}'::jsonb,
  format          text not null check (format in ('shp','isoxml','geojson','csv')),
  file_sha256     text not null default '',  -- лише довідково (рахує браузер)
  created_at      timestamptz not null default now(),
  constraint field_vra_export_rates_size check (octet_length(zone_rates::text) <= 1048576)
);
create index if not exists idx_field_vra_export_org_season_field on public.field_vra_export (organization_id, season, field_id);
alter table public.field_vra_export enable row level security;
revoke all on public.field_vra_export from anon, authenticated;
grant select, insert on public.field_vra_export to authenticated;   -- append-only: без UPDATE/DELETE/TRUNCATE
create policy "Field vra export select" on public.field_vra_export for select to authenticated
  using ((select private.farm_resources_allowed(field_vra_export.organization_id)));
create policy "Field vra export insert" on public.field_vra_export for insert to authenticated
  with check ((select private.farm_resources_allowed(field_vra_export.organization_id)));

-- Видача лише за затвердженим планом: (organization_id, season, step, snapshot_sha256) має існувати в plan_approval.
create or replace function public.field_vra_export_check() returns trigger
language plpgsql security invoker set search_path = '' as $$
begin
  if not exists (
    select 1 from public.plan_approval a
    where a.organization_id = new.organization_id and a.season = new.season
      and a.step = new.step and a.snapshot_sha256 is not null and a.snapshot_sha256 = new.snapshot_sha256
  ) then
    raise exception 'VRA-видача можлива лише за затвердженим планом (organization_id, season, step, snapshot_sha256 не знайдено в plan_approval)'
      using errcode = 'check_violation';
  end if;
  return new;
end $$;
revoke all on function public.field_vra_export_check() from public, anon, authenticated;
create trigger trg_field_vra_export_check before insert on public.field_vra_export
  for each row execute function public.field_vra_export_check();
