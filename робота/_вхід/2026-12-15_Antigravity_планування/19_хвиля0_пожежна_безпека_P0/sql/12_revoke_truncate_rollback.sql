-- Відкат: повернути TRUNCATE (лише ті таблиці, що мали право до 18.12.2026).
do $$
declare t text;
begin
  foreach t in array array['brain_hidden_field','etap3_backup_20261205','organization_members','organizations','plan_approval','plan_decision','plan_preset','plan_variant','plan_vra_maps','planning_farm_rotation_snapshots','planning_field_pipeline_snapshots','profiles','reference_datasets','reference_records']
  loop execute format('grant truncate on table public.%I to anon', t); end loop;
  foreach t in array array['brain_field_latest','brain_hidden_field','brain_job','brain_owner_rule','brain_owner_rule_history','brain_run','etap3_backup_20261205','intake_material_facts','intake_operation_facts','organization_members','organizations','plan_approval','plan_decision','plan_preset','plan_variant','plan_vra_maps','planning_farm_rotation_snapshots','planning_field_pipeline_snapshots','profiles','reference_datasets','reference_records']
  loop execute format('grant truncate on table public.%I to authenticated', t); end loop;
end $$;
