-- Хвиля 0 · P0: забрати право TRUNCATE у anon / authenticated на таблицях схеми public (18.12.2026).
-- Було: anon — 14 таблиць, authenticated — 21. Користувацькі запити TRUNCATE не потребують; service_role не чіпаємо.
do $$
declare r record;
begin
  for r in select grantee, table_name from information_schema.role_table_grants
           where table_schema='public' and privilege_type='TRUNCATE' and grantee in ('anon','authenticated')
  loop
    execute format('revoke truncate on table public.%I from %I', r.table_name, r.grantee);
  end loop;
end $$;
