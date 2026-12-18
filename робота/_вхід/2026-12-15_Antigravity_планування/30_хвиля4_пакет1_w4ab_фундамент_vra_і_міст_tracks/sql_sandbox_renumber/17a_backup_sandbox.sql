-- 17a · Повний бекап рядків пісочниці cca0b11a-… перед перенумерацією · 19.12.2026
do $$
declare t record; org uuid := 'cca0b11a-cfff-4f2c-a078-6f1c4d0d226a'; n bigint; nm text;
begin
  for t in
    select c.table_schema s, c.table_name n
    from information_schema.columns c
    join information_schema.tables x on x.table_schema=c.table_schema and x.table_name=c.table_name and x.table_type='BASE TABLE'
    where c.table_schema in ('public','private') and c.column_name='organization_id'
      and c.table_name not like 'backup_%' and c.table_name not like 'stage_%'
  loop
    execute format('select count(*) from %I.%I where organization_id = %L', t.s, t.n, org) into n;
    if n > 0 then
      nm := 'backup_sandbox_20261219_' || t.n;
      execute format('create table if not exists private.%I as select * from %I.%I where organization_id = %L', nm, t.s, t.n, org);
      execute format('alter table private.%I enable row level security', nm);
      execute format('revoke all on private.%I from anon, authenticated', nm);
    end if;
  end loop;
end $$;
