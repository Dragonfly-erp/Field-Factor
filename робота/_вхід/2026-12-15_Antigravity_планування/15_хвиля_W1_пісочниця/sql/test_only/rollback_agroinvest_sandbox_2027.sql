-- =============================================================================
-- TEST ONLY · Повний чистий відкат пісочниці «Агроінвест [ТЕСТ-ПІСОЧНИЦЯ 2027]»
-- Видаляє ЛИШЕ організацію з `slug = 'agroinvest-sandbox-2027'` AND `is_sandbox = true`.
-- Жодного рядка живого Агроінвесту не чіпає!
-- =============================================================================

begin;

do $$
declare
  v_sbx_org_id uuid;
begin
  select id into v_sbx_org_id
  from public.organizations
  where slug = 'agroinvest-sandbox-2027' and is_sandbox = true;

  if v_sbx_org_id is null then
    raise notice 'W1 ROLLBACK: пісочницю agroinvest-sandbox-2027 не знайдено (уже чисто).';
    return;
  end if;

  -- Очищення пов'язаних таблиць мозку та планування (якщо існують без ON DELETE CASCADE)
  if to_regclass('public.brain_run') is not null then
    execute 'delete from public.brain_run where organization_id = $1' using v_sbx_org_id;
  end if;
  if to_regclass('public.brain_job') is not null then
    execute 'delete from public.brain_job where organization_id = $1' using v_sbx_org_id;
  end if;
  if to_regclass('public.farm_cost_item') is not null then
    execute 'delete from public.farm_cost_item where organization_id = $1' using v_sbx_org_id;
  end if;

  delete from public.farm_operation_rate where organization_id = v_sbx_org_id;
  delete from public.farm_resource       where organization_id = v_sbx_org_id;
  delete from public.farm_machine        where organization_id = v_sbx_org_id;
  delete from public.soil_campaign_fields where organization_id = v_sbx_org_id;
  delete from public.farm_intake_state   where organization_id = v_sbx_org_id;
  delete from public.organizations       where id = v_sbx_org_id and is_sandbox = true;

  raise notice 'W1 ROLLBACK DONE: пісочницю % повністю видалено.', v_sbx_org_id;
end $$;

commit;
