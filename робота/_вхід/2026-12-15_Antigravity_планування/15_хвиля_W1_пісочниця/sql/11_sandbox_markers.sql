-- Міграція 11 (Хвиля W1 · Ізольована пісочниця 10 полів Агроінвесту, 17.12.2026)
-- Готує: Antigravity · Перевіряє, робить бекап таблиць і застосовує: Claude Code.
--
-- ПРИНЦИП БЕЗПЕКИ (узгоджено Власником і Claude Code 16.12):
--   • ТІЛЬКИ додавання нових колонок із безпечним DEFAULT; ЖОДНОГО перейменування,
--     видалення чи зміни існуючих даних або RLS-політик живого сайту!
--   • Живий код field-factor.com НЕ змінюється.
--   • Господарство-пісочниця (`is_sandbox = true`) не прив'язується до жодного живого користувача
--     в `organization_members` / `farm_intake_access` (доступ лише адміністратору / тестовому обліку).
--   • Перед застосуванням Claude Code робить бекап змінюваних таблиць (правило 9).
--   • Повторний запуск міграції — повністю ідемпотентний (`if not exists`).

begin;

-- 1. Прапорець господарства-пісочниці у `public.organizations`
alter table public.organizations
  add column if not exists is_sandbox boolean not null default false;

comment on column public.organizations.is_sandbox is
  'W1 (17.12.2026): true лише для ізольованих тестових господарств-пісочниць без прив''язки до живих користувачів.';

-- 2. Позначка походження запису (`real` | `real_copy` | `sandbox_model`) у таблицях ресурсів і тарифів
alter table public.farm_resource
  add column if not exists data_origin text not null default 'real',
  add column if not exists sandbox_note text null;

alter table public.farm_resource
  drop constraint if exists farm_resource_data_origin_check;
alter table public.farm_resource
  add constraint farm_resource_data_origin_check
  check (data_origin in ('real', 'real_copy', 'sandbox_model'));

alter table public.farm_machine
  add column if not exists data_origin text not null default 'real',
  add column if not exists sandbox_note text null;

alter table public.farm_machine
  drop constraint if exists farm_machine_data_origin_check;
alter table public.farm_machine
  add constraint farm_machine_data_origin_check
  check (data_origin in ('real', 'real_copy', 'sandbox_model'));

alter table public.farm_operation_rate
  add column if not exists data_origin text not null default 'real',
  add column if not exists sandbox_note text null;

alter table public.farm_operation_rate
  drop constraint if exists farm_operation_rate_data_origin_check;
alter table public.farm_operation_rate
  add constraint farm_operation_rate_data_origin_check
  check (data_origin in ('real', 'real_copy', 'sandbox_model'));

-- 3. Опційно: якщо існує `public.farm_cost_item` (статті загальних витрат у resources.php), додаємо ті самі мітки
do $$
begin
  if to_regclass('public.farm_cost_item') is not null then
    execute 'alter table public.farm_cost_item add column if not exists data_origin text not null default ''real''';
    execute 'alter table public.farm_cost_item add column if not exists sandbox_note text null';
    execute 'alter table public.farm_cost_item drop constraint if exists farm_cost_item_data_origin_check';
    execute 'alter table public.farm_cost_item add constraint farm_cost_item_data_origin_check check (data_origin in (''real'', ''real_copy'', ''sandbox_model''))';
  end if;
end $$;

-- 4. Індекси для швидкої перевірки й гарантованого контролю ізоляції
create index if not exists idx_organizations_is_sandbox
  on public.organizations (is_sandbox) where is_sandbox = true;

create index if not exists idx_farm_resource_data_origin
  on public.farm_resource (organization_id, data_origin) where data_origin <> 'real';

create index if not exists idx_farm_machine_data_origin
  on public.farm_machine (organization_id, data_origin) where data_origin <> 'real';

create index if not exists idx_farm_operation_rate_data_origin
  on public.farm_operation_rate (organization_id, data_origin) where data_origin <> 'real';

commit;
