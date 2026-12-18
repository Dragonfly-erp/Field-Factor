-- Відкат 15: прибирає лише дві нові таблиці й їхні функції (plan_* і plan_execution_log не чіпає).
drop table if exists public.field_vra_export;
drop table if exists public.field_tracks_plan;
drop function if exists public.field_vra_export_check();
drop function if exists public.field_tracks_plan_touch();
