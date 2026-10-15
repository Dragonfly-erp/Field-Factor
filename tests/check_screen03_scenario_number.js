/* Behavioral guard for the LABELLED SCENARIO NUMBER of D1 on Screen 03.

   It executes the real frontend detail composer against synthetic
   direction payloads shaped like the `conditional_scenarios` rows the
   scenario layer (`app/core/напрями/сценарне_число.py`) emits. No real
   field identity, farm row or price carrier is touched.

   The boundary it protects:
     · a scenario row the layer tags with `component: GENOTYPE` must NOT
       leak into the SEEDING-RATE child — the rate child answers about
       the rate, and a genotype refusal is not its answer;
     · the rate's own scenario row must survive that narrowing, with its
       signed number visible: a computed number must never render as
       "ΔY не передано", because then the field stays silent exactly
       where it is supposed to speak in figures;
     · the conditional UAH renders in its OWN class and says plainly it
       is not the farm's actual money and not the canonical envelope;
     · a labelled scenario whose number IS computed is not downgraded to
       "дослідницька гіпотеза" merely because canonical money is not
       eligible — those are two different statements. */
'use strict';
const assert=require('assert');
const fs=require('fs');
const vm=require('vm');

const source=fs.readFileSync('app/web/звіт-03.js','utf8');
const aBegin=source.indexOf('  const screen03Labels = {');
const aEnd=source.indexOf('  function screen03DecisionGraph() {',aBegin);
assert(aBegin>=0&&aEnd>aBegin,'the active Screen 03 direction detail must be present');

const state={decisionChild:null};
const context={
  Set, Number, String, Object, Array, Math, isFinite, RegExp, Intl, state,
  esc:v=>String(v==null?'':v).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])),
  num:(v,digits=0)=>Number.isFinite(Number(v))?Number(v).toLocaleString('uk-UA',{minimumFractionDigits:digits,maximumFractionDigits:digits}):'—',
};
const gBegin=source.indexOf('  const decisionGroups = [');
const gEnd=source.indexOf('\n  ];',gBegin);
assert(gBegin>=0&&gEnd>gBegin,'the decision tree declaration must be present');
vm.createContext(context);
vm.runInContext(source.slice(gBegin,gEnd+5),context);
vm.runInContext(source.slice(aBegin,aEnd),context);
vm.runInContext('globalThis.__detail=apiDirectionDetail;',context);
assert(typeof context.__detail==='function','the detail composer must be exported');

/* Рядки РІВНО тієї форми, яку віддає шар сценарію. Ключі не придумані
   тут: вони скопійовані з `сценарне_число.норма` і `.генотип`. */
const СЦЕН_НОРМИ={
  component:'SEEDING_DENSITY',
  is_a_labelled_scenario:true,
  is_observed_history:false,
  client_label_uk:'умовний сценарій · не факт господарства',
  state:'MODEL_RANGE_SENSITIVITY_ESTIMATED',
  action_id:'action.adjust_seeding_rate',
  unit:'t/ha',
  conditional_delta_y:0.82759,
  signed_conditional_delta_y:0.82759,
  signed_delta_y_central_t_ha:0.82759,
  model_is_evaluable:true,
  method_compatible:true,
  farm_action_feasible:true,
  applicable:true,
  valuation_eligible:false,
  channel:'MODEL_RANGE_SENSITIVITY',
  is_an_assessment_of_the_recorded_rate:false,
  recorded_rate_state:'NO_RECORDED_RATE',
  applicability:'умовна чутливість моделі LOW · базис сумісний із записами господарства',
  horizon:'наступний сезон цієї ж культури',
  baseline:{indicator:'нижній кінець смуги джерела',measured:60000,
            unit:'SOWN_SEEDS_PER_HA'},
  alternative:{target:'верхній кінець смуги джерела',target_level:86485,
               unit:'SOWN_SEEDS_PER_HA'},
  scenario_money:{pricing_class:'HYPOTHETICAL_PRICE_SCENARIO',
                  gross_uah_ha:5793.13,
                  is_farm_actual_money:false,
                  is_canonical_envelope_money:false},
};
const СЦЕН_ГЕНОТИПУ={
  component:'GENOTYPE',
  is_a_labelled_scenario:true,
  state:'NO_EXECUTABLE_GENOTYPE_RESPONSE_MODEL_EXISTS',
  action_id:'action.select_hybrid',
  unit:'t/ha',
  conditional_delta_y:null,
  method_compatible:false,
  applicable:false,
  valuation_eligible:false,
  applicability:'кількісного сценарію генотипу немає',
  a_genotype_passport_is_not_a_quantified_effect:true,
};

const НАПРЯМ={
  direction_key:'hybrid',
  direction_label:'Гібрид / сорт і норма висіву',
  evaluation_state:'EVALUATED_WITH_PARTIAL_INPUTS',
  assessment_direction:'UNKNOWN',
  season:2021,
  observations:[], positive_evidence:[], negative_evidence:[],
  neutral_evidence:[], unknown_evidence:[],
  applicable_mechanisms:[], canonical_claim_references:[],
  effect_estimates:[], strict_historical_attributions:[],
  missing_inputs:[], missing_model_reasons:[], possible_actions:[],
  component_assessments:{},
  quantities:{},
  conditional_scenarios:[СЦЕН_НОРМИ,СЦЕН_ГЕНОТИПУ],
};

function блок(markup,від,до) {
  const a=markup.indexOf(від);
  if(a<0)return '';
  const b=markup.indexOf(до,a);
  return markup.slice(a,b<0?markup.length:b);
}

/* ── 1 · ДИТИНА НОРМИ · генотипна відмова СЮДИ НЕ ВХОДИТЬ ──────────── */
state.decisionChild='Норма висіву';
const дитинаНорми=context.__detail(НАПРЯМ);
state.decisionChild=null;
const безДитини=context.__detail(НАПРЯМ);

const сцНорми=блок(дитинаНорми,'Умовні сценарії наступного сезону','е03-actions');
assert(/Умовні сценарії наступного сезону/.test(дитинаНорми),
  'the scenario section must be present in the rate child');
assert.strictEqual((сцНорми.match(/<article/g)||[]).length,1,
  'exactly one scenario article in the rate child: the rate’s own');
assert(!/Добір гібриду/.test(сцНорми),
  'a GENOTYPE-tagged scenario row must not leak into the rate child');
assert(/Коригування норми висіву/.test(сцНорми),
  'the rate’s own scenario must be named in the rate child');

/* Без дитини звужувати нічого не треба: обидва рядки видимі. */
const сцУсі=блок(безДитини,'Умовні сценарії наступного сезону','е03-actions');
assert.strictEqual((сцУсі.match(/<article/g)||[]).length,2,
  'both scenario rows are shown where no child narrows the view');
assert(/Добір гібриду/.test(сцУсі),
  'the genotype refusal is still readable where the view is not narrowed');

/* ── 2 · ОБЧИСЛЕНЕ ЧИСЛО ВИДНО, А НЕ «не передано» ────────────────── */
assert(/0,82759|0,83/.test(сцНорми),
  'a computed scenario ΔY must be rendered, never silently dropped');
assert(!/ΔY не передано/.test(сцНорми),
  'a computed scenario must never render as "ΔY не передано"');

const ПОШУКОВИЙ_СПАД=Object.assign({},СЦЕН_НОРМИ,{
  is_d1_scenario:true,
  d1_component:'GENOTYPE',
  component:'GENOTYPE',
  exploratory_local_association_not_a_response_model:true,
  conditional_delta_y:0,
  signed_conditional_delta_y:-0.347445,
  preplanning_gross_uah_per_ha:'0.00',
  valuation_eligible:true,
  scenario_money:null,
});
const спадНапряму=context.__detail(Object.assign({},НАПРЯМ,
  {conditional_scenarios:[ПОШУКОВИЙ_СПАД]}));
const спадСценарію=блок(спадНапряму,'Умовні сценарії наступного сезону','е03-actions');
assert(/Пошукове порівняння · не прогноз/.test(спадСценарію));
assert(/ΔY -0,35 т\/га/.test(спадСценарію));
assert(/Спостережувана різниця між групами полів/.test(спадСценарію));
assert(!/Перенесена модель відгуку/.test(спадСценарію));
assert(!/Валова умовна можливість: 0/.test(спадСценарію));
assert(/не допущено/.test(спадСценарію));

/* ── 3 · УМОВНА ГРИВНЯ · ВЛАСНИЙ КЛАС І ПРЯМА ЗАСТЕРЕЖНА МОВА ─────── */
assert(/е03-money-scenario/.test(сцНорми),
  'the conditional UAH must render in its own class');
assert(/Умовна гривня сценарію/.test(сцНорми),
  'the conditional UAH must be named a scenario in words');
assert(/5\s?793,13|5793,13/.test(сцНорми),
  'the conditional UAH value must be visible');
assert(/умовне котирування/.test(сцНорми),
  'the price class must be stated in client Ukrainian');
assert(!/HYPOTHETICAL_PRICE_SCENARIO/.test(сцНорми),
  'a raw enum code must never reach the client, per the screen convention');
assert(/НЕ фактична/.test(сцНорми)&&/НЕ канонічний конверт/.test(сцНорми),
  'the conditional UAH must say plainly it is neither farm actual nor canonical');
assert(!/е03-money-positive/.test(сцНорми),
  'the conditional UAH must not borrow the canonical positive-money class');

/* ── 4 · ПІДПИСАНИЙ СЦЕНАРІЙ ІЗ ЧИСЛОМ — НЕ «ГІПОТЕЗА» ───────────── */
assert(/Умовний перенесений сценарій/.test(сцНорми),
  'a labelled scenario with a computed number keeps the scenario wording');
assert(!/дослідницька гіпотеза/.test(сцНорми),
  'canonical-money ineligibility alone must not downgrade it to a hypothesis');
/* А ось генотипна відмова — справді ще не застосовна, і так і читається. */
assert(/гіпотеза/.test(сцУсі),
  'the genotype refusal, which has no number, does read as not yet applicable');

/* ── 5 · ЕКРАН НЕ ПРИПИСУЄ НОРМУ ──────────────────────────────────── */
assert(!/рекомендуємо висівати|встановіть норму|припис/i.test(дитинаНорми),
  'the screen must prescribe no seeding rate');

/* ── 6 · F2 · НЕПРИКЛАДНИЙ БАЗИС НЕ СМІЄ ЧИТАТИСЬ ЯК «ТАК» ────────── */
const НЕПРИКЛАДНИЙ=Object.assign({},СЦЕН_НОРМИ,{
  scenario_rate_unit:'ESTABLISHED_PLANTS_PER_SQ_M',
  scenario_from_rate:70, scenario_to_rate:250,
  farm_action_feasible:false,
  applicable:false,
  conditional_delta_y:0.145374,
  signed_delta_y_central_t_ha:0.145374,
  applicability:'умовна чутливість моделі LOW · не застосовний до записаної практики за цим базисом',
  client_applicability_uk:'не застосовний до записаної практики цього поля: '
    +'на цьому полі записано SOWN_KG_PER_HA, а модель працює в SOWN_SEEDS_PER_HA',
  transfer_caveat:'на цьому полі записано SOWN_KG_PER_HA, а модель працює в '
    +'SOWN_SEEDS_PER_HA; число описує тільки смугу джерела. Без виміряної М1000 '
    +'кг/га не переводяться в посіяні насінини/га (D19). Цей контраст не є дією для поля.',
  scenario_money:{pricing_class:'HYPOTHETICAL_PRICE_SCENARIO',
                  gross_uah_ha:1090.31,is_farm_actual_money:false},
});
state.decisionChild='Норма висіву';
const непридатна=context.__detail(Object.assign({},НАПРЯМ,
  {conditional_scenarios:[НЕПРИКЛАДНИЙ]}));
state.decisionChild=null;
const блокН=блок(непридатна,'Умовні сценарії наступного сезону','е03-actions');
assert(/Застосовність:<\/b> ні/.test(блокН),
  'a model whose basis the farm does not record must read "ні", never "так"');
assert(!/Застосовність:<\/b> так/.test(блокН),
  'the contradictory «Застосовність: так» must be gone');
assert(/не застосовний до записаної практики цього поля/.test(блокН),
  'the client must see the core non-applicability reason');
assert(/записано SOWN_KG_PER_HA, а модель працює в SOWN_SEEDS_PER_HA/.test(блокН),
  'the explanation must carry the core reason for THIS field');
assert(/ΔY Не застосовано до цього поля/.test(блокН),
  'the model must not headline its result as a field response');
assert(!/1\s?090,31|1090,31/.test(блокН),
  'inapplicable conditional money must not be presented for this field');
assert(!/0,145374/.test(блокН),
  'the modelled value must not leak back as a field response');

/* ── 6a · НЕЗАПИСАНА НОРМА НЕ СМІЄ ЧИТАТИСЬ ЯК РОЗБІЖНІСТЬ БАЗИСІВ ──
   Ядро (c7a0832) звузило застосовність до запису САМЕ ЦЬОГО поля, і на
   399 поле-сезонах причина — норми не записано взагалі. Екран не має
   права підставляти туди власне речення про базис: це інша причина. */
const БЕЗ_ЗАПИСУ=Object.assign({},НЕПРИКЛАДНИЙ,{
  this_fields_recorded_basis:null,
  this_fields_recorded_rate_is_present:false,
  client_applicability_uk:'не застосовний до записаної практики цього поля: '
    +'на цьому полі норму не записано',
});
state.decisionChild='Норма висіву';
const безЗапису=context.__detail(Object.assign({},НАПРЯМ,
  {conditional_scenarios:[БЕЗ_ЗАПИСУ]}));
state.decisionChild=null;
const блокБЗ=блок(безЗапису,'Умовні сценарії наступного сезону','е03-actions');
assert(/на цьому полі норму не записано/.test(блокБЗ),
  'a field with no recorded rate must say exactly that');
assert(!/за цим базисом/.test(блокБЗ.replace(/умовна чутливість[^<]*/g,'')),
  'the screen must not invent a basis mismatch where none was reported');
assert(/ΔY Не застосовано до цього поля/.test(блокБЗ),
  'a field with no rate must not receive a scenario response');
assert(!/1\s?090,31|1090,31/.test(блокБЗ),
  'a field with no rate must not receive scenario money');
assert(!/можливість/.test(блокН),
  'a non-actionable illustration must not read as a farm monetary opportunity');

/* ── 7 · ВІДʼЄМНА ГРИВНЯ ЧИТАЄТЬСЯ ЯК СПАД, НЕ ЯК ЗИСК ───────────── */
const ВІДЕМНИЙ=Object.assign({},СЦЕН_НОРМИ,{
  conditional_delta_y:-0.004865,
  signed_delta_y_central_t_ha:-0.004865,
  scenario_money:{pricing_class:'HYPOTHETICAL_PRICE_SCENARIO',
                  gross_uah_ha:-82.71,is_farm_actual_money:false},
});
state.decisionChild='Норма висіву';
const відємна=context.__detail(Object.assign({},НАПРЯМ,
  {conditional_scenarios:[ВІДЕМНИЙ]}));
state.decisionChild=null;
const блокВ=блок(відємна,'Умовні сценарії наступного сезону','е03-actions');
assert(/Умовний СПАД сценарію/.test(блокВ),
  'a negative scenario amount must read as a downside');
assert(!/можливість/.test(блокВ),
  'a negative amount must never be labelled a gain or an opportunity');
assert(!/е03-money-positive/.test(блокВ),
  'a negative amount must not borrow the positive-money class');

console.log('ok · labelled scenario number, its conditional UAH and no component leak');
