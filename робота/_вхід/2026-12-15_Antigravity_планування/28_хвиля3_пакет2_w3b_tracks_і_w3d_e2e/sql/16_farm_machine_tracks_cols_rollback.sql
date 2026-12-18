-- Відкат 16 (видаляє лише нові колонки; дані в них будуть втрачені)
alter table public.farm_machine
  drop column if exists swath_m, drop column if exists gauge_m, drop column if exists tire_mm,
  drop column if exists section_count, drop column if exists row_count, drop column if exists row_spacing_cm,
  drop column if exists control_mode;
