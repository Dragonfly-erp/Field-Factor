-- 17b · Детермінована перенумерація id ЛИШЕ в пісочниці cca0b11a-… · 19.12.2026 (Claude Code)
-- Нові id = uuid_generate_v5(простір, старий id). Справжній Агроінвест, інші господарства і код не чіпаються.
-- brain_run незмінний (trigger) → вставляємо КОПІЇ останніх прогонів з новими field_id і ховаємо старі поля через brain_hidden_field.
-- Перед запуском: бекап 17a (private.backup_sandbox_20261219_*). Відкат: 17c_rollback.sql.
do $$
declare
  org uuid := 'cca0b11a-cfff-4f2c-a078-6f1c4d0d226a';
  ns  uuid := 'e7d6c5b4-a392-4f81-b0c9-d8e7f6a5b4c3';
  p jsonb; t text; r record; fids text[]; fo text; pg text; wy text; nid text; n_run int := 0;
begin
  create table if not exists private.sandbox_idmap_20261219 (old_id text primary key, new_id text not null unique);
  alter table private.sandbox_idmap_20261219 enable row level security;
  revoke all on private.sandbox_idmap_20261219 from anon, authenticated;

  select payload into p from public.farm_intake_state where organization_id = org;
  if p is null then raise exception 'немає стану пісочниці'; end if;

  insert into private.sandbox_idmap_20261219(old_id,new_id)
  select distinct v, uuid_generate_v5(ns, v)::text
  from (select x #>> '{}' v from jsonb_path_query(p, 'strict $.**.id') x where jsonb_typeof(x)='string') q
  where v ~* '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
  on conflict do nothing;

  select array_agg(distinct f->>'id') into fids from jsonb_array_elements(p->'fields') f;

  -- 1. стан господарства (усі id)
  t := p::text;
  for r in select old_id, new_id from private.sandbox_idmap_20261219 loop t := replace(t, r.old_id, r.new_id); end loop;
  update public.farm_intake_state set payload = t::jsonb where organization_id = org;

  -- 2. прив'язки воркера
  update private.brain_worker_bindings b set field_id = m.new_id from private.sandbox_idmap_20261219 m where b.organization_id = org and b.field_id = m.old_id;

  -- 3. ґрунт
  update public.soil_campaign_fields s set field_id = m.new_id from private.sandbox_idmap_20261219 m where s.organization_id = org and s.field_id = m.old_id;
  foreach fo in array fids loop
    select new_id into nid from private.sandbox_idmap_20261219 where old_id = fo;
    update public.soil_campaign_fields set detail = replace(detail::text, fo, nid)::jsonb where organization_id = org and detail::text like '%'||fo||'%';
    update public.planning_farm_rotation_snapshots set
      portfolio_allocations_json = replace(portfolio_allocations_json::text, fo, nid)::jsonb,
      horse_sacrifice_json = replace(horse_sacrifice_json::text, fo, nid)::jsonb,
      area_resource_imbalances_json = replace(area_resource_imbalances_json::text, fo, nid)::jsonb
    where organization_id = org;
  end loop;

  -- 4. копії останніх прогонів мозку
  for r in select * from public.brain_field_latest where organization_id = org and field_id = any(fids) loop
    pg := r.page::text; wy := coalesce(r.why::text, 'null');
    foreach fo in array fids loop
      select new_id into nid from private.sandbox_idmap_20261219 where old_id = fo;
      pg := replace(pg, fo, nid); wy := replace(wy, fo, nid);
    end loop;
    select new_id into nid from private.sandbox_idmap_20261219 where old_id = r.field_id;
    insert into public.brain_run(organization_id, field_id, season, profile, page, why, snapshot_sha256, code_version, as_of_date, memory_revision, job_id)
    values (r.organization_id, nid, r.season, r.profile, pg::jsonb, wy::jsonb, r.snapshot_sha256, r.code_version, r.as_of_date, r.memory_revision, r.job_id);
    n_run := n_run + 1;
  end loop;
  insert into public.brain_hidden_field(organization_id, field_id, reason)
  select org, f, 'перенумерація пісочниці 19.12.2026: старий id' from unnest(fids) f on conflict do nothing;

  raise notice 'ok runs=%', n_run;
end $$;
