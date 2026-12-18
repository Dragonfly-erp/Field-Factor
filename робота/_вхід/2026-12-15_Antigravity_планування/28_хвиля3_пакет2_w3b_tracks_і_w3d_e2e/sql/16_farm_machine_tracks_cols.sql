-- 16 · farm_machine: додаткові колонки під Tracks/VRA · 19.12.2026 (additive, усі null; існуючі рядки не змінюються)
alter table public.farm_machine
  add column if not exists swath_m         numeric check (swath_m is null or (swath_m > 0 and swath_m <= 100)),
  add column if not exists gauge_m         numeric check (gauge_m is null or (gauge_m > 0 and gauge_m <= 10)),
  add column if not exists tire_mm         integer check (tire_mm is null or (tire_mm > 0 and tire_mm <= 2500)),
  add column if not exists section_count   integer check (section_count is null or (section_count > 0 and section_count <= 500)),
  add column if not exists row_count       integer check (row_count is null or (row_count > 0 and row_count <= 200)),
  add column if not exists row_spacing_cm  numeric check (row_spacing_cm is null or (row_spacing_cm > 0 and row_spacing_cm <= 200)),
  add column if not exists control_mode    text check (control_mode is null or control_mode in ('manual','autosteer','isobus','section_control','vra'));
comment on column public.farm_machine.swath_m is 'Робоча ширина смуги для колій, м (width_m — конструктивна ширина; для Tracks брати swath_m, якщо задано, інакше width_m).';
