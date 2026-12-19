-- =============================================================================
-- TEST ONLY · НІКОЛИ НЕ ЗАПУСКАТИ НА ЖИВОМУ СЕРЕДОВИЩІ БЕЗ ІЗОЛЬОВАНОЇ ПІСОЧНИЦІ!
-- Хвиля W1 (17.12.2026) · Створення тестового господарства-пісочниці:
--   «Агроінвест [ТЕСТ-ПІСОЧНИЦЯ 2027]» (slug = 'agroinvest-sandbox-2027', is_sandbox = true)
--
-- ГАРАНТІЇ ІЗОЛЯЦІЇ (Варіант А, узгоджено Власником і Claude Code 16.12):
--   1. Жоден рядок живого господарства «Агроінвест» НЕ змінюється (лише SELECT).
--   2. До пісочниці НЕ створюється жодного запису в `organization_members` чи
--      `farm_intake_access` — живі користувачі не бачать її на field-factor.com.
--      Доступ має лише адміністратор (`private.is_intake_admin()`).
--   3. Копіюються рівно 10 реальних полів Агроінвесту з лабораторним аналізом ґрунту
--      й історією операцій; закрите поле іспиту виключено за SHA-256 відбитком.
--   4. Усі 31 реальні машини `farm_machine` Агроінвесту копіюються як є
--      (`data_origin = 'real_copy'`) — жодної вигаданої техніки!
--   5. Моделюється (`data_origin = 'sandbox_model'`, `indicative = true`) лише те,
--      чого в Агроінвесту реально 0: `farm_resource` (насіння, добрива, ЗЗР, ціни
--      продукції, складські залишки), `farm_operation_rate` (тарифи й пальне),
--      `farm_cost_item` (загальні витрати) та 5 профілів ШО на перших 5 полях.
--   6. Скрипт повністю ідемпотентний: повторний запуск оновлює лише пісочницю.
--
-- ПЕРЕДУМОВА: виконано міграцію `11_sandbox_markers.sql` та бекап таблиць (правило 9).
-- =============================================================================

begin;

do $$
declare
  v_src_org_id     uuid := 'e5e1c452-862c-50d8-a776-f4893f156af8'::uuid;
  v_sbx_org_id     uuid;
  v_sbx_slug       text := 'agroinvest-sandbox-2027';
  v_sbx_name       text := 'Агроінвест [ТЕСТ-ПІСОЧНИЦЯ 2027]';
  v_src_payload    jsonb;
  v_selected_ids   text[];
  v_new_fields     jsonb := '[]'::jsonb;
  v_f              jsonb;
  v_fid            text;
  v_idx            integer := 0;
  v_sho_profile    jsonb;
  v_sbx_payload    jsonb;
  v_mach_copied    integer := 0;
  v_soil_copied    integer := 0;
  v_hidden_hashes  text[] := array[
    '14c397191145fd1af58b08bfd177f8a34167b0e1db49db5e332fc80b570c6125',
    '6070ba33f834a3dac6436c0a69697e70458efd0022ff837bda6fa9d35517216f'
  ];
begin
  -- 1. Перевірка вихідного господарства «Агроінвест» (лише читання!)
  if not exists (select 1 from public.organizations where id = v_src_org_id and coalesce(is_sandbox, false) = false) then
    select id into v_src_org_id
    from public.organizations
    where name ilike '%Агроінвест%' and coalesce(is_sandbox, false) = false
    order by id
    limit 1;
  end if;

  if v_src_org_id is null then
    raise exception 'W1 ABORT: вихідне господарство Агроінвест не знайдено в public.organizations';
  end if;

  -- 2. Створення або знаходження ізольованої організації-пісочниці (0 записів у organization_members / farm_intake_access!)
  select id into v_sbx_org_id
  from public.organizations
  where slug = v_sbx_slug;

  if v_sbx_org_id is null then
    insert into public.organizations (name, slug, is_sandbox)
    values (v_sbx_name, v_sbx_slug, true)
    returning id into v_sbx_org_id;
  else
    update public.organizations
    set name = v_sbx_name, is_sandbox = true
    where id = v_sbx_org_id;
  end if;

  -- Гарантуємо відсутність прив'язок до живих користувачів
  if exists (select 1 from public.farm_intake_access where organization_id = v_sbx_org_id) then
    raise exception 'W1 ABORT: пісочниця % має записи у farm_intake_access — порушення ізоляції!', v_sbx_org_id;
  end if;

  -- 3. Відбір 10 реальних полів Агроінвесту з лабораторним аналізом ґрунту й історією операцій
  --    (ZH_01_172 обов'язково першим; закрите поле іспиту виключено за SHA-256!)
  select payload into v_src_payload
  from public.farm_intake_state
  where organization_id = v_src_org_id;

  if v_src_payload is null or jsonb_typeof(v_src_payload->'fields') <> 'array' then
    raise exception 'W1 ABORT: farm_intake_state для Агроінвесту порожній або некоректний';
  end if;

  with candidate_fields as (
    select
      f->>'id' as fid,
      f->>'name' as fname,
      coalesce(nullif(f->>'area', '')::numeric, 0) as area_ha,
      f as fobj
    from jsonb_array_elements(v_src_payload->'fields') as f
    where coalesce(f->>'deletedAt', '') = ''
      and coalesce(f->>'id', '') <> ''
      -- Суворе виключення закритого поля іспиту за SHA-256 (вбудована функція pg_catalog.sha256, без залежності від pgcrypto!)
      and not (
        encode(sha256(convert_to(upper(trim(coalesce(f->>'id', ''))), 'UTF8')), 'hex') = any(v_hidden_hashes)
        or encode(sha256(convert_to(upper(trim(coalesce(f->>'name', ''))), 'UTF8')), 'hex') = any(v_hidden_hashes)
        or encode(sha256(convert_to(upper(trim(coalesce(f->>'code', ''))), 'UTF8')), 'hex') = any(v_hidden_hashes)
        or encode(sha256(convert_to(upper(trim(coalesce(f->'sourceImport'->>'sourceKey', ''))), 'UTF8')), 'hex') = any(v_hidden_hashes)
        or exists (
          select 1
          from regexp_split_to_table(upper(trim(coalesce(f->>'name', ''))), '[\s\/\\,;:|·()\-]+') as tok
          where tok <> '' and encode(sha256(convert_to(tok, 'UTF8')), 'hex') = any(v_hidden_hashes)
        )
      )
      -- Повинно мати результати лабораторного аналізу ґрунту в soil_campaign_fields
      and exists (
        select 1
        from public.soil_campaign_fields scf
        where scf.organization_id = v_src_org_id
          and scf.field_id = (f->>'id')
          and scf.has_results = true
      )
      -- Повинно мати заповнені сезони історії
      and jsonb_typeof(f->'seasons') = 'object'
      and (select count(*) from jsonb_object_keys(f->'seasons')) >= 2
  ),
  top10 as (
    select fid
    from candidate_fields
    order by
      case when fid = '4ad23e55-b2f8-561f-9e25-05b072df56bc' then 0 else 1 end,
      area_ha desc,
      fid asc
    limit 10
  )
  select array_agg(fid) into v_selected_ids from top10;

  if coalesce(array_length(v_selected_ids, 1), 0) < 10 then
    raise notice 'W1 WARNING: знайдено % полів із повними аналізами (очікувалось 10)', coalesce(array_length(v_selected_ids, 1), 0);
  end if;

  -- 4. Збираємо `payload` для 10 полів пісочниці + додаємо 5 різних змодельованих профілів ШО на поля #1..#5
  --    (поля #6..#10 лишаються чистою контрольною групою без змодельованих ШО!)
  for v_fid in select unnest(v_selected_ids) loop
    v_idx := v_idx + 1;
    select f into v_f
    from jsonb_array_elements(v_src_payload->'fields') as f
    where f->>'id' = v_fid
    limit 1;

    if v_idx = 1 then
      -- Поле #1 (ZH_01_172): бур'яни + фузаріоз + кукурудзяний метелик
      v_sho_profile := jsonb_build_array(
        jsonb_build_object('назва', 'Амброзія полинолиста', 'тип', 'бурян', 'тиск', 'високий', 'data_origin', 'sandbox_model', 'джерело', 'змодельовано (тест W1)'),
        jsonb_build_object('назва', 'Лобода біла', 'тип', 'бурян', 'тиск', 'високий', 'data_origin', 'sandbox_model', 'джерело', 'змодельовано (тест W1)'),
        jsonb_build_object('назва', 'Фузаріоз качанів та стебел', 'тип', 'хвороба', 'тиск', 'високий', 'data_origin', 'sandbox_model', 'джерело', 'змодельовано (тест W1)'),
        jsonb_build_object('назва', 'Кукурудзяний стебловий метелик', 'тип', 'шкідник', 'тиск', 'середній', 'data_origin', 'sandbox_model', 'джерело', 'змодельовано (тест W1)')
      );
    elsif v_idx = 2 then
      -- Поле #2: біла гниль + вовчок + попелиця (перевірка соняшник/соя)
      v_sho_profile := jsonb_build_array(
        jsonb_build_object('назва', 'Біла гниль (склеротиніоз)', 'тип', 'хвороба', 'тиск', 'високий', 'data_origin', 'sandbox_model', 'джерело', 'змодельовано (тест W1)'),
        jsonb_build_object('назва', 'Вовчок соняшниковий', 'тип', 'бурян', 'тиск', 'високий', 'data_origin', 'sandbox_model', 'джерело', 'змодельовано (тест W1)'),
        jsonb_build_object('назва', 'Геліхризова попелиця', 'тип', 'шкідник', 'тиск', 'середній', 'data_origin', 'sandbox_model', 'джерело', 'змодельовано (тест W1)')
      );
    elsif v_idx = 3 then
      -- Поле #3: септоріоз + бура іржа + шкідлива черепашка (перевірка озимої пшениці)
      v_sho_profile := jsonb_build_array(
        jsonb_build_object('назва', 'Септоріоз листя', 'тип', 'хвороба', 'тиск', 'високий', 'data_origin', 'sandbox_model', 'джерело', 'змодельовано (тест W1)'),
        jsonb_build_object('назва', 'Бура листова іржа', 'тип', 'хвороба', 'тиск', 'середній', 'data_origin', 'sandbox_model', 'джерело', 'змодельовано (тест W1)'),
        jsonb_build_object('назва', 'Клоп шкідлива черепашка', 'тип', 'шкідник', 'тиск', 'високий', 'data_origin', 'sandbox_model', 'джерело', 'змодельовано (тест W1)')
      );
    elsif v_idx = 4 then
      -- Поле #4: ґрунтові шкідники + багаторічні злакові бур'яни (перевірка протруйника й ґрунтового захисту)
      v_sho_profile := jsonb_build_array(
        jsonb_build_object('назва', 'Дротяники', 'тип', 'шкідник', 'тиск', 'високий', 'data_origin', 'sandbox_model', 'джерело', 'змодельовано (тест W1)'),
        jsonb_build_object('назва', 'Озима совка', 'тип', 'шкідник', 'тиск', 'середній', 'data_origin', 'sandbox_model', 'джерело', 'змодельовано (тест W1)'),
        jsonb_build_object('назва', 'Пирій повзучий', 'тип', 'бурян', 'тиск', 'високий', 'data_origin', 'sandbox_model', 'джерело', 'змодельовано (тест W1)')
      );
    elsif v_idx = 5 then
      -- Поле #5: фомоз + ріпаковий квіткоїд + падалиця злакових
      v_sho_profile := jsonb_build_array(
        jsonb_build_object('назва', 'Фомоз', 'тип', 'хвороба', 'тиск', 'високий', 'data_origin', 'sandbox_model', 'джерело', 'змодельовано (тест W1)'),
        jsonb_build_object('назва', 'Ріпаковий квіткоїд', 'тип', 'шкідник', 'тиск', 'високий', 'data_origin', 'sandbox_model', 'джерело', 'змодельовано (тест W1)'),
        jsonb_build_object('назва', 'Падалиця злакових', 'тип', 'бурян', 'тиск', 'середній', 'data_origin', 'sandbox_model', 'джерело', 'змодельовано (тест W1)')
      );
    else
      v_sho_profile := null;
    end if;

    if v_sho_profile is not null then
      v_f := v_f || jsonb_build_object(
        'sandbox_sho_history', v_sho_profile,
        'sandbox_data_origin', 'sandbox_model'
      );
    end if;

    v_new_fields := v_new_fields || jsonb_build_array(v_f);
  end loop;

  v_sbx_payload := v_src_payload
    || jsonb_build_object(
      'name', v_sbx_name,
      'is_sandbox', true,
      'sandbox_source_org_id', v_src_org_id::text,
      'fields', v_new_fields
    );

  -- Валідація структури payload проти канонічної перевірки `private.valid_intake_payload`
  if not private.valid_intake_payload(v_sbx_payload) then
    raise exception 'W1 ABORT: сформований payload пісочниці не пройшов private.valid_intake_payload()';
  end if;

  insert into public.farm_intake_state (organization_id, payload, revision, updated_at)
  values (v_sbx_org_id, v_sbx_payload, 1, now())
  on conflict (organization_id) do update
  set payload = excluded.payload,
      revision = public.farm_intake_state.revision + 1,
      updated_at = now();

  -- 5. Копіювання лабораторних аналізів ґрунту (`soil_campaign_fields`) для 10 полів
  delete from public.soil_campaign_fields where organization_id = v_sbx_org_id;
  insert into public.soil_campaign_fields (
    organization_id, season, field_id, registry_id, field_name,
    zoning_name, zone_count, sampled_zone, sampled_grid, has_results,
    awaiting, detail, original_kml
  )
  select
    v_sbx_org_id, season, field_id, registry_id, field_name,
    zoning_name, zone_count, sampled_zone, sampled_grid, has_results,
    awaiting, detail, original_kml
  from public.soil_campaign_fields
  where organization_id = v_src_org_id
    and field_id = any(v_selected_ids);
  get diagnostics v_soil_copied = row_count;

  -- 6. Копіювання ВСІХ 31 РЕАЛЬНИХ машин Агроінвесту (`data_origin = 'real_copy'`, ЖОДНОЇ вигаданої техніки!)
  delete from public.farm_machine where organization_id = v_sbx_org_id;
  insert into public.farm_machine (
    organization_id, role, name, operation, tractors,
    capacity_ha_h, fuel_l_ha, note, indicative, source_note,
    model_id, width_m, capacity_ha_day, work_hours_day, vra_compatible, hoppers_json,
    data_origin, sandbox_note
  )
  select
    v_sbx_org_id, role, name, operation, tractors,
    capacity_ha_h, fuel_l_ha, note, indicative,
    coalesce(source_note, 'Реальний парк техніки Агроінвесту'),
    model_id, width_m, capacity_ha_day, work_hours_day, vra_compatible, hoppers_json,
    'real_copy', 'Копія реальної техніки Агроінвесту (W1, без змін)'
  from public.farm_machine
  where organization_id = v_src_org_id;
  get diagnostics v_mach_copied = row_count;

  -- 7. Наповнення `public.farm_resource` (тільки в пісочниці! `data_origin = 'sandbox_model'`, `indicative = true`)
  --    Усі точні назви з довідників `сорти.json`, `добрива.json`, `препарати.json`, які обирають S2/S3/S4.
  delete from public.farm_resource where organization_id = v_sbx_org_id;

  insert into public.farm_resource (
    organization_id, kind, name, unit, price, currency, vat, price_uah,
    price_date, season, basis, indicative, source_note, stock_t, contract_t,
    data_origin, sandbox_note
  ) values
    -- (7А) Продукція (ціни реалізації з ПДВ — збігаються з чинними правилами Власника ВЛ-ЦІНА-*)
    (v_sbx_org_id, 'product', 'Кукурудза',      'т',  7500, 'UAH', 'with',  7500, date '2026-12-17', 2027, 'EXW', true, 'Правило Власника ВЛ-ЦІНА-КУКУРУДЗА (тест W1)', null, null, 'sandbox_model', 'Змодельовано (тест W1 пісочниця 2027)'),
    (v_sbx_org_id, 'product', 'Пшениця озима',  'т',  7500, 'UAH', 'with',  7500, date '2026-12-17', 2027, 'EXW', true, 'Правило Власника ВЛ-ЦІНА-ПШЕНИЦЯ (тест W1)',   null, null, 'sandbox_model', 'Змодельовано (тест W1 пісочниця 2027)'),
    (v_sbx_org_id, 'product', 'Соя',            'т', 18000, 'UAH', 'with', 18000, date '2026-12-17', 2027, 'EXW', true, 'Правило Власника ВЛ-ЦІНА-СОЯ (тест W1)',       null, null, 'sandbox_model', 'Змодельовано (тест W1 пісочниця 2027)'),
    (v_sbx_org_id, 'product', 'Соняшник',       'т', 17000, 'UAH', 'with', 17000, date '2026-12-17', 2027, 'EXW', true, 'Правило Власника ВЛ-ЦІНА-СОНЯШНИК (тест W1)',  null, null, 'sandbox_model', 'Змодельовано (тест W1 пісочниця 2027)'),
    (v_sbx_org_id, 'product', 'Ріпак озимий',   'т', 21000, 'UAH', 'with', 21000, date '2026-12-17', 2027, 'EXW', true, 'Правило Власника ВЛ-ЦІНА-РІПАК (тест W1)',     null, null, 'sandbox_model', 'Змодельовано (тест W1 пісочниця 2027)'),
    (v_sbx_org_id, 'product', 'Горох',          'т', 10000, 'UAH', 'with', 10000, date '2026-12-17', 2027, 'EXW', true, 'Правило Власника ВЛ-ЦІНА-ГОРОХ (тест W1)',     null, null, 'sandbox_model', 'Змодельовано (тест W1 пісочниця 2027)'),

    -- (7Б) Насіння: точні кандидати S2 з `сорти.json` + типові по культурах (зі складським залишком по 2 позиціях)
    (v_sbx_org_id, 'seed', '23М',            'п.о.',  5200, 'UAH', 'with',  5200, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · кукурудза п.о. 80 тис.)', 25.0, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'seed', '30М',            'п.о.',  5450, 'UAH', 'with',  5450, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · кукурудза п.о. 80 тис.)', null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'seed', 'АМПЕР',          'т',    19500, 'UAH', 'with', 19500, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · пшениця озима 1 репр.)',  12.0, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'seed', 'Антара',         'т',    19800, 'UAH', 'with', 19800, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · пшениця озима 1 репр.)',  null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'seed', 'АСУКА',          'т',    36000, 'UAH', 'with', 36000, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · соя сертифікована)',      null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'seed', 'АФК Темпо',      'т',    34500, 'UAH', 'with', 34500, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · соя сертифікована)',      null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'seed', 'ІР Легат',       'п.о.',  6800, 'UAH', 'with',  6800, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · соняшник п.о. 150 тис.)', null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'seed', 'ІР Полиск',      'п.о.',  6500, 'UAH', 'with',  6500, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · соняшник п.о. 150 тис.)', null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'seed', 'ІМПУЛЬС',        'т',    24000, 'UAH', 'with', 24000, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · горох сертифікований)',   null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'seed', 'Аватар',         'т',    24500, 'UAH', 'with', 24500, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · горох сертифікований)',   null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'seed', 'Ріпак озимий',   'п.о.',  9200, 'UAH', 'with',  9200, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · ріпак п.о. 1.5 млн)',     null, null, 'sandbox_model', 'Змодельовано (тест W1)'),

    -- (7В) Добрива й меліоранти: точні назви S3 з `добрива.json` (зі складським залишком по 3 позиціях!)
    (v_sbx_org_id, 'fertilizer', 'Вапно (CaCO3)',                                 'т',   6000, 'UAH', 'with',   6000, date '2026-12-17', 2027, 'склад', true, 'Правило Власника ВЛ-ВАПНО-ЦІНА (тест W1)',  null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'fertilizer', 'КАС-32',                                        'т',  18500, 'UAH', 'with',  18500, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · ринковий орієнтир)', 18.0, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'fertilizer', 'Карбамід (сечовина)',                           'т',  22000, 'UAH', 'with',  22000, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · ринковий орієнтир)', null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'fertilizer', 'Аміачна селітра',                               'т',  20500, 'UAH', 'with',  20500, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · ринковий орієнтир)', 10.0, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'fertilizer', 'Амофос (MAP) NP 12-52',                         'т',  34000, 'UAH', 'with',  34000, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · ринковий орієнтир)', null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'fertilizer', 'Калій хлористий KALIMOP gran (60er Kali gran)', 'т',  24000, 'UAH', 'with',  24000, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · ринковий орієнтир)',  8.0, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'fertilizer', 'Сульфат амонію',                                'т',  16500, 'UAH', 'with',  16500, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · ринковий орієнтир)', null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'fertilizer', 'Діамофоска NPK(S) 10-26-26 (Марокко)',          'т',  29500, 'UAH', 'with',  29500, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · ринковий орієнтир)', null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'fertilizer', 'Сульфоамофос NPS 20-20+13S',                    'т',  26500, 'UAH', 'with',  26500, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · ринковий орієнтир)', null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'fertilizer', 'Реаком-Хелат Цинку 100',                        'т', 185000, 'UAH', 'with', 185000, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · 185 грн/л мікро)',   null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'fertilizer', 'СПЕКТРУМ КОРН МІКС',                            'т', 210000, 'UAH', 'with', 210000, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · 210 грн/л мікро)',   null, null, 'sandbox_model', 'Змодельовано (тест W1)'),

    -- (7Г) Засоби захисту рослин: УСІ 26 точних препаратів, які підбирає S4 по 6 культурах (нуль `відсутні_ціни`!)
    (v_sbx_org_id, 'pesticide', 'Термейз',                'л',   680, 'UAH', 'with',   680, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · S4 гербіцид)',    null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'pesticide', 'Цитата',                 'л',  1150, 'UAH', 'with',  1150, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · S4 гербіцид)',    null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'pesticide', 'МайсТер Пауер',          'л',  1850, 'UAH', 'with',  1850, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · S4 гербіцид)',    null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'pesticide', 'Воліам Флексі 300 SC',   'л',  3200, 'UAH', 'with',  3200, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · S4 інсектицид)',  null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'pesticide', 'Комплер 320 КС',         'л',  1450, 'UAH', 'with',  1450, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · S4 фунгіцид)',    null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'pesticide', 'Астрел Макс',            'л',   960, 'UAH', 'with',   960, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · S4 гербіцид)',    null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'pesticide', 'Дестрой',                'л',  1380, 'UAH', 'with',  1380, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · S4 інсектицид)',  null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'pesticide', 'Прайд',                  'л',  1290, 'UAH', 'with',  1290, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · S4 інсектицид)',  null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'pesticide', 'Пріаксор',               'л',  2650, 'UAH', 'with',  2650, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · S4 фунгіцид)',    null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'pesticide', 'КЕМАСТРАПАКТ 250 SC',    'л',  1420, 'UAH', 'with',  1420, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · S4 пшениця)',     null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'pesticide', 'Каюніс 325 EC',          'л',  1980, 'UAH', 'with',  1980, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · S4 пшениця)',     null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'pesticide', 'Луна Експіріенс 400 SС', 'л',  2350, 'UAH', 'with',  2350, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · S4 пшениця)',     null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'pesticide', 'Максентіс',              'л',  1890, 'UAH', 'with',  1890, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · S4 пшениця)',     null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'pesticide', 'Слаш',                   'кг', 4200, 'UAH', 'with',  4200, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · S4 пшениця)',     null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'pesticide', 'Триатлон',               'кг', 3950, 'UAH', 'with',  3950, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · S4 пшениця)',     null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'pesticide', 'Баліста',                'л',  1540, 'UAH', 'with',  1540, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · S4 соняшник)',    null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'pesticide', 'Корнус Протект',         'л',  1620, 'UAH', 'with',  1620, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · S4 соняшник)',    null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'pesticide', 'Стурнус',                'л',  1480, 'UAH', 'with',  1480, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · S4 соняшник)',    null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'pesticide', 'Сігнум',                 'кг', 2890, 'UAH', 'with',  2890, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · S4 соняшник)',    null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'pesticide', 'ФЛУАЗИФОП-СТАР  КЕ',     'л',   790, 'UAH', 'with',   790, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · S4 соняшник)',    null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'pesticide', 'Фалко',                  'л',  1120, 'UAH', 'with',  1120, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · S4 соняшник)',    null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'pesticide', 'Форсаж',                 'л',   840, 'UAH', 'with',   840, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · S4 соняшник)',    null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'pesticide', 'Ченон 600 SC',           'л',   920, 'UAH', 'with',   920, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · S4 соняшник)',    null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'pesticide', 'Штефодим',               'л',   890, 'UAH', 'with',   890, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W1 · S4 соняшник)',    null, null, 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'pesticide', 'Штефазон',               'л',   820, 'UAH', 'with',   820, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W14 · S4 соя бентазон)', null, null, 'sandbox_model', 'Змодельовано (тест W14)'),
    (v_sbx_org_id, 'pesticide', 'Селект® 120',            'л',   950, 'UAH', 'with',   950, date '2026-12-17', 2027, 'склад', true, 'Змодельовано (тест W14 · S4 гречка клетодим)', null, null, 'sandbox_model', 'Змодельовано (тест W14)'),

    -- (7Д) Пальне
    (v_sbx_org_id, 'fuel', 'Дизельне паливо (ДП)', 'л', 54.0, 'UAH', 'with', 54.0, date '2026-12-17', 2027, 'АЗС/склад', true, 'Змодельовано (тест W1 · орієнтир ДП)', null, null, 'sandbox_model', 'Змодельовано (тест W1)');

  -- 8. Тарифи робіт і норми пального (`public.farm_operation_rate`, `data_origin = 'sandbox_model'`)
  delete from public.farm_operation_rate where organization_id = v_sbx_org_id;

  insert into public.farm_operation_rate (
    organization_id, operation, rate_uah_ha, fuel_l_ha, wage_uah_ha, vat, valid_year,
    indicative, source_note, data_origin, sandbox_note
  ) values
    (v_sbx_org_id, 'Посів просапний',                1100,  7.5, 220, 'with', 2027, true, 'Змодельовано (тест W1)', 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'Посів зерновий',                  980,  6.5, 200, 'with', 2027, true, 'Змодельовано (тест W1)', 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'Лущення стерні',                  950,  8.5, 180, 'with', 2027, true, 'Змодельовано (тест W1)', 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'Дискування 10-12 см',            1250, 11.0, 210, 'with', 2027, true, 'Змодельовано (тест W1)', 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'Чизелювання 22-25 см',           1950, 17.0, 280, 'with', 2027, true, 'Змодельовано (тест W1)', 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'Глибоке розпушування',           2400, 21.0, 320, 'with', 2027, true, 'Змодельовано (тест W1)', 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'Оранка 25-27 см',                2550, 23.0, 340, 'with', 2027, true, 'Змодельовано (тест W1)', 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'Передпосівна культивація',        950,  8.0, 180, 'with', 2027, true, 'Змодельовано (тест W1)', 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'Боронування (закриття вологи)',   460,  3.5, 110, 'with', 2027, true, 'Змодельовано (тест W1)', 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'Коткування',                      410,  3.0, 100, 'with', 2027, true, 'Змодельовано (тест W1)', 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'Обприскування',                   420,  2.2, 110, 'with', 2027, true, 'Змодельовано (тест W1)', 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'Розкидання добрив',               380,  2.5, 100, 'with', 2027, true, 'Змодельовано (тест W1)', 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'Збирання комбайном',             2400, 16.0, 420, 'with', 2027, true, 'Змодельовано (тест W1)', 'sandbox_model', 'Змодельовано (тест W1)'),
    (v_sbx_org_id, 'Підрядне збирання комбайном',    3400,  0.0,   0, 'with', 2027, true, 'Змодельовано (тест W1)', 'sandbox_model', 'Змодельовано (тест W1)');

  -- 9. Загальні витрати господарства (`public.farm_cost_item`, якщо таблиця існує)
  if to_regclass('public.farm_cost_item') is not null then
    execute 'delete from public.farm_cost_item where organization_id = $1' using v_sbx_org_id;
    execute $q$
      insert into public.farm_cost_item (
        organization_id, cost_group, article, year, uah_per_ha, vat,
        indicative, source_note, sort_order, data_origin, sandbox_note
      ) values
        ($1, 'fixed', 'Оренда землі (паї)',             2027, 6500, 'without', true, 'Змодельовано (тест W1)', 1, 'sandbox_model', 'Змодельовано (тест W1)'),
        ($1, 'fixed', 'Адміністративні та податки',     2027, 2200, 'without', true, 'Змодельовано (тест W1)', 2, 'sandbox_model', 'Змодельовано (тест W1)'),
        ($1, 'fixed', 'Страхування та фінансування',    2027,  800, 'without', true, 'Змодельовано (тест W1)', 3, 'sandbox_model', 'Змодельовано (тест W1)'),
        ($1, 'variable', 'Логістика до елеватора',      2027,  950, 'with',    true, 'Змодельовано (тест W1)', 4, 'sandbox_model', 'Змодельовано (тест W1)')
    $q$ using v_sbx_org_id;
  end if;

  raise notice 'W1 SANDBOX READY: org_id=%, fields=%, soil_rows=%, real_machines_copied=%',
    v_sbx_org_id, coalesce(array_length(v_selected_ids, 1), 0), v_soil_copied, v_mach_copied;
end $$;

commit;
