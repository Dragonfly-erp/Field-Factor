-- Відкат міграції 11 (Хвиля W1 · 17.12.2026)
-- ВАЖЛИВО: перед відкатом колонок спершу виконайте `test_only/rollback_agroinvest_sandbox_2027.sql`,
-- щоб видалити тестове господарство-пісочницю і всі його рядки `sandbox_model` / `real_copy`.

begin;

drop index if exists public.idx_farm_operation_rate_data_origin;
drop index if exists public.idx_farm_machine_data_origin;
drop index if exists public.idx_farm_resource_data_origin;
drop index if exists public.idx_organizations_is_sandbox;

do $$
begin
  if to_regclass('public.farm_cost_item') is not null then
    execute 'alter table public.farm_cost_item drop constraint if exists farm_cost_item_data_origin_check';
    execute 'alter table public.farm_cost_item drop column if exists sandbox_note';
    execute 'alter table public.farm_cost_item drop column if exists data_origin';
  end if;
end $$;

alter table public.farm_operation_rate drop constraint if exists farm_operation_rate_data_origin_check;
alter table public.farm_operation_rate drop column if exists sandbox_note;
alter table public.farm_operation_rate drop column if exists data_origin;

alter table public.farm_machine drop constraint if exists farm_machine_data_origin_check;
alter table public.farm_machine drop column if exists sandbox_note;
alter table public.farm_machine drop column if exists data_origin;

alter table public.farm_resource drop constraint if exists farm_resource_data_origin_check;
alter table public.farm_resource drop column if exists sandbox_note;
alter table public.farm_resource drop column if exists data_origin;

alter table public.organizations drop column if exists is_sandbox;

commit;
