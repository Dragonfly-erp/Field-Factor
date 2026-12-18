-- Відкат 17b (лише пісочниця cca0b11a-…): повертає стан, ґрунт, прив'язки й ротацію з бекапу 17a;
-- копії brain_run (нові field_id) прибрати неможливо через trigger — їх ховає brain_hidden_field (див. нижче).
update public.farm_intake_state s set payload = b.payload from private.backup_sandbox_20261219_farm_intake_state b where s.organization_id = b.organization_id;
delete from private.brain_worker_bindings where organization_id = 'cca0b11a-cfff-4f2c-a078-6f1c4d0d226a';
insert into private.brain_worker_bindings select * from private.backup_sandbox_20261219_brain_worker_bindings;
delete from public.soil_campaign_fields where organization_id = 'cca0b11a-cfff-4f2c-a078-6f1c4d0d226a';
insert into public.soil_campaign_fields select * from private.backup_sandbox_20261219_soil_campaign_fields;
delete from public.planning_farm_rotation_snapshots where organization_id = 'cca0b11a-cfff-4f2c-a078-6f1c4d0d226a';
insert into public.planning_farm_rotation_snapshots select * from private.backup_sandbox_20261219_planning_farm_rotation_snapshots;
-- повернути старі поля в мозок і сховати нові (нові id з private.sandbox_idmap_20261219.new_id):
delete from public.brain_hidden_field where organization_id = 'cca0b11a-cfff-4f2c-a078-6f1c4d0d226a' and reason like 'перенумерація пісочниці%';
insert into public.brain_hidden_field(organization_id, field_id, reason)
select 'cca0b11a-cfff-4f2c-a078-6f1c4d0d226a', m.new_id, 'відкат перенумерації 19.12.2026' from private.sandbox_idmap_20261219 m
 where m.new_id in (select distinct field_id from public.brain_run where organization_id='cca0b11a-cfff-4f2c-a078-6f1c4d0d226a') on conflict do nothing;
