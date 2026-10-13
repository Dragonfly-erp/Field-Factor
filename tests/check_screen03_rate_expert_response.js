/* Сторожа ЕКСПЕРТНОГО ВІДГУКУ НОРМИ на екрані 03.

   Owner GO 2026-10-11 дозволив версійні експертні криві з низькою
   доказовістю. Дозвіл на ЧИСЛО — це не дозвіл на тишу про те, звідки
   воно: усе, що тут перевіряється, стосується видимості припущень.

   Межа, яку вона стереже:
     · підпис «умовна експертна оцінка · низька доказовість» стоїть у
       ЗАГОЛОВКУ блоку, а не дрібним шрифтом унизу;
     · показані ОБА читання — до оптимуму й у протилежний бік, — і
       друге відʼємне: без нього екран казав би «будь-яка зміна норми
       додає врожай»;
     · поруч із першим читанням прямо сказано, що воно невідʼємне ЗА
       ПОБУДОВОЮ, бо альтернатива — найкраща точка кривої;
     · діапазон названий ЕКСПЕРТНОЮ чутливістю, і слова «довірчий
       інтервал» тут нема;
     · гривня підписана ВАЛОВОЮ модельованою, не доведеною і не чистою;
     · кожне експертне припущення й кожна межа переносу доступні у
       «Чому?», разом із тим, чого якір джерела НЕ доводить;
     · кожна названа відсутність має власне людське пояснення, і жодна
       не підміняється нулем;
     · індикативна смуга підписана орієнтиром рекомендацій, а не
       доведеним оптимумом, і сама по собі не дає ні тонн, ні гривень.

   Жодного справжнього поля, контуру, рядка господарства чи носія цін. */
'use strict';
const assert=require('assert');
const fs=require('fs');
const vm=require('vm');

const source=fs.readFileSync('app/web/звіт-03.js','utf8');
const gBegin=source.indexOf('  const decisionGroups = [');
const gEnd=source.indexOf('\n  ];',gBegin);
const aBegin=source.indexOf('  const screen03Labels = {');
const aEnd=source.indexOf('  function screen03DecisionGraph() {',aBegin);
assert(gBegin>=0&&aBegin>=0&&aEnd>aBegin,'the active Screen 03 renderers must be present');

const state={decisionChild:'Норма висіву'};
const context={
  Set, Number, String, Object, Array, Math, isFinite, RegExp, Intl, JSON, state,
  esc:v=>String(v==null?'':v).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])),
  num:(v,digits=0)=>Number.isFinite(Number(v))?Number(v).toLocaleString('uk-UA',{minimumFractionDigits:digits,maximumFractionDigits:digits}):'—',
};
vm.createContext(context);
vm.runInContext(source.slice(gBegin,gEnd+5),context);
vm.runInContext(source.slice(aBegin,aEnd),context);
vm.runInContext('globalThis.__expert=d1ExpertMarkup;globalThis.__child=d1RateChildMarkup;'
  +'globalThis.__detail=apiDirectionDetail;globalThis.__states=d1ExpertStates;'
  +'globalThis.__units=d1RateUnits;',context);

function напрям(expert) {
  return {direction_key:'hybrid',
    component_assessments:{rate_expert_response:expert}};
}
const ПОВНИЙ={
  state:'RECORDED_RATE_IS_ABOVE_THE_CONDITION_REFERENCE',
  suitability:'RECORDED_RATE_IS_ABOVE_THE_CONDITION_REFERENCE',
  why_this_verdict:'the recorded rate lies ABOVE the condition reference',
  client_label_uk:'умовна експертна оцінка · низька доказовість',
  model_id:'xm.sunflower.rate_response.v1', model_version:'1.8.0',
  evidence_strength:'LOW',
  uncertainty_kind:'EXPERT_SENSITIVITY_NOT_A_MEASURED_INTERVAL',
  recorded_rate:68000, recorded_rate_basis:'SOWN_SEEDS_PER_HA',
  model_rate_basis:'SOWN_SEEDS_PER_HA',
  comparator:'THE_CONDITION_REFERENCE_OF_THE_MATCHED_STRATUM',
  why_this_comparator_is_credible_here:'it is the band the named source itself recommends for the conditions this stratum declares',
  condition_reference_low:50000,condition_reference_high:60000,
  condition_reference_unit:'SOWN_SEEDS_PER_HA',
  reference_edge_compared_against:60000,
  why_no_turning_point_was_located:'the anchor tested 40/50/60/70 thousand seeds per ha and the curve anchor is the middle of a RECOMMENDATION band, not a fitted optimum',
  signed_delta_y_t_ha:-0.10054,
  signed_delta_y_low_t_ha:-0.140759,
  signed_delta_y_high_t_ha:-0.060329,
  forward_opportunity_signed_delta_y_t_ha:null,
  forward_numeric_state:'FUTURE_NUMERIC_UNKNOWN',
  why_future_is_not_independently_validated:'історична кара не є окремим відгуком наступного сезону',
  they_must_never_be_summed:true,
  sensitivity_signed_delta_y_t_ha:-0.434129,
  sensitivity_is_a_labelled_reading_not_the_finding:true,
  forward_response_surface:[
    {point:'THE_RECORDED_RATE',rate:68000,rate_basis:'SOWN_SEEDS_PER_HA',
     why_this_point_is_named:'what this field actually sowed',
     signed_delta_y_t_ha:0,signed_delta_y_low_t_ha:0,signed_delta_y_high_t_ha:0},
    {point:'THE_HIGH_EDGE_OF_THE_CONDITION_REFERENCE',rate:60000,rate_basis:'SOWN_SEEDS_PER_HA',
     why_this_point_is_named:'the upper edge of that band',
     signed_delta_y_t_ha:0.581263,signed_delta_y_low_t_ha:0.348758,signed_delta_y_high_t_ha:0.813768},
    {point:'THE_HIGH_EDGE_OF_THE_TESTED_SUPPORT',rate:70000,rate_basis:'SOWN_SEEDS_PER_HA',
     why_this_point_is_named:'the highest rate the source actually tested; shown as an extreme sensitivity, not as a candidate practice',
     signed_delta_y_t_ha:-0.226044,signed_delta_y_low_t_ha:-0.316,signed_delta_y_high_t_ha:-0.135}],
  surface_points_are_named_rates_not_a_generated_grid:true,
  surface_has_an_upside:true,surface_has_a_downside:true,
  forward_baseline:{value_t_ha:8.4,
    what_it_is:'THE_MEASURED_Y0_OF_THE_SEASON_THAT_ALREADY_HAPPENED',
    is_a_historical_proxy_not_an_expected_future_yield:true,
    its_uncertainty:'a future season yield on this field is unknown'},
  input_applicability:'MATCHED_BUT_READ_DIMENSIONS_STAY_OUTSIDE_THE_MODEL',
  dimensions_the_stratum_uses:[],
  sensitivity_span_does_not_cover:['cation_exchange_capacity','row_spacing_cm'],
  dimensions_read_but_outside_the_model:[
    {dimension:'cation_exchange_capacity',is_present:true,
     why_the_model_cannot_use_it:'no source in this library gave a universal slope per unit of exchange capacity'},
    {dimension:'row_spacing_cm',is_present:false,
     why_the_model_cannot_use_it:'row spacing changes the anchor outcome but it published no per-spacing rate response'}],
  no_widening_factor_was_invented_for_the_unmodelled_dimensions:true,
  unmodelled_dimensions_did_not_move_the_point_estimate:true,
  expert_modelled_conditional_gross_uah_per_ha:null,
  money_withheld_because:'майбутній відгук не оцінено незалежно від історичної кари',
  money_stream:'EXPERT_MODELLED_CONDITIONAL_GROSS',
  expert_parameters:[
    {parameter:'precipitation_threshold_mm',value:300,
     anchored_on:'the anchor separates low from normal-to-high site-years but its numeric boundaries were not readable'}],
  transfer_limits:['the Ukrainian Forest-Steppe anchor is not automatically a match to this field'],
  source_anchors:[{doi:'10.30835/2413-7510.2024.318864',
    citation:'Hutianskyi & Kolomatska (2024)',
    what_it_establishes:'four density arms in the Ukrainian Eastern Forest-Steppe',
    what_it_does_not_establish:'per-arm yields or any dispersion measure'}],
};

/* ── 1 · ПІДПИС СТОЇТЬ У ЗАГОЛОВКУ ───────────────────────────────── */
const повний=context.__expert(напрям(ПОВНИЙ));
const заголовок=повний.slice(повний.indexOf('<h4>'),повний.indexOf('</h4>'));
assert(/умовна експертна оцінка · низька доказовість/.test(заголовок),
  'the LOW expert label must stand in the heading, not in fine print below');

/* ── 2 · ПРИСУД СТОЇТЬ ПЕРШИМ, І ЦЕ ВІДПОВІДЬ НА ПИТАННЯ ─────────
   Власник питає не «що було б при 65 тисячах», а «для цих умов це
   правильно чи неправильно». Тому присуд мусить бути видимим і мусить
   стояти ПЕРЕД числом. */
assert(/норма ВИЩЕ довідки умов/.test(повний),
  'the suitability verdict must be shown in words');
assert(повний.indexOf('е03-expert-verdict')<повний.indexOf('е03-expert-main'),
  'and must stand BEFORE the number, not after it');
assert(/Довідка для умов цього поле-сезону/.test(повний),
  'the condition reference must be shown');
assert(повний.indexOf('е03-expert-ref')<повний.indexOf('е03-expert-verdict'),
  'and must precede the verdict, because the verdict is measured against it');
assert(/не медіана господарства й не число, обране заради порівняння в гривні/.test(повний),
  'the comparator must deny being the farm median or a money-driven choice');
assert(/50 тис\. посіяних насінин\/га – 60 тис\. посіяних насінин\/га/.test(повний.replace(/<\/?b>/g,'').replace(/\u00a0/g,' ')),
  'the reference band must be shown in the model basis');

/* ── 3 · МИНУЛЕ ВІДʼЄМНЕ · ПЛЮС НЕ НАРОДЖУЄТЬСЯ З ВИБОРУ КРАЮ ────
   Координатор #6108302230 §3 заборонив народжувати вигідну суму
   автоматичним вибором свідомо гіршого протилежного краю. */
assert(/-0,10 т\/га|−0,10 т\/га/.test(повний),
  'the past reading is NEGATIVE: what the recorded rate fell short by');
assert(/Чого нормі не вистачило проти довідки/.test(повний),
  'and it is named as a shortfall against the reference, not as a what-if gain');
assert(!/невідʼємне ЗА ПОБУДОВОЮ/.test(повний),
  'the old non-negative-by-construction framing must be gone entirely');
assert(!/До оптимуму моделі/.test(повний),
  'and so must the toward-the-optimum framing');
/* МАЙБУТНЄ — без самостійної опори дзеркальне число не виводиться. */
assert(/Майбутній відгук не розраховано/.test(повний),
  'the future result must be explicitly unknown');
assert(/Історична кара не є прогнозом/.test(повний),
  'the past penalty must not masquerade as a future response');
assert(!/ТА САМА величина/.test(повний),
  'the misleading mirrored-future claim must be absent');
/* ЧУТЛИВІСТЬ лишилась, але підписана чутливістю, не знахідкою. */
assert(/Помічена чутливість/.test(повний)&&/-0,43 т\/га|−0,43 т\/га/.test(повний),
  'the sensitivity reading stays and keeps its sign');
assert(/риск-читання, а не доказ, що записане рішення щось заробило/.test(повний),
  'and is explicitly not proof the recorded decision earned anything');
assert(!/рекоменд(ую|ована норма)|встановити норму|виставити/.test(повний),
  'but nothing is prescribed');
/* НАЙВИЩА ПЕРЕВІРЕНА НОРМА — НЕ ОПТИМУМ ЦЬОГО ПОЛЯ. */
assert(/точки розвороту кривої НЕ локалізував/.test(повний),
  'the client must say no anchor located a turning point');
assert(/найвища перевірена норма не є оптимумом цього поля/.test(повний),
  'and that the highest tested rate is not this field optimum');

/* ── 4 · ДІАПАЗОН — ЧУТЛИВІСТЬ, А НЕ ДОВІРЧИЙ ІНТЕРВАЛ ───────────── */
assert(/чутливість -0,14 т\/га … -0,06 т\/га/.test(повний),
  'the sensitivity span is shown as a span, and on the signed side of zero');
assert(/ЕКСПЕРТНА чутливість, а не довірчий інтервал/.test(повний),
  'and is explicitly not a confidence interval');
assert(!/довірчий інтервал [^н]/.test(повний.replace('ЕКСПЕРТНА чутливість, а не довірчий інтервал','')),
  'the words confidence interval appear nowhere else');

/* ── 5 · НЕМА МАЙБУТНЬОГО ВІДГУКУ — НЕМА Й ГРИВНІ ──────────────── */
assert(!/\+855 грн\/га|\+854 грн\/га/.test(повний.replace(/ /g,' ')),
  'past penalty must not create future money');
assert(/майбутній відгук не оцінено незалежно/.test(повний),
  'the missing money has a concrete reason');

assert(!/ROI|рентабельн|окупн/i.test(повний),'no return on investment anywhere');

/* ── 6 · ПРИПУЩЕННЯ Й МЕЖІ ДОСТУПНІ ─────────────────────────────── */
const чому=повний.slice(повний.indexOf('е03-expert-why'));
assert(/precipitation_threshold_mm/.test(чому)
  &&/numeric boundaries were not readable/.test(чому),
  'every expert parameter and its anchor must be available');
assert(/Межі переносу/.test(чому)&&/not automatically a match/.test(чому),
  'transfer limits must be available');
assert(/НЕ доводить/.test(чому)&&/per-arm yields or any dispersion/.test(чому),
  'and what the source anchor does NOT establish');

/* ── 7 · ДОВІДКА УМОВ — ОРІЄНТИР, НЕ ОПТИМУМ ─────────────────────
   Раніше тут стояла окрема «індикативна смуга» з тими самими числами.
   Тепер операційною є ДОВІДКА УМОВ, і той самий інваріант стереже її:
   вона не оптимум цього господарства й сама по собі числа не дає. */
assert(/не є доведеним оптимумом цього господарства/.test(повний)
  &&/сама по собі не дає ні тонн, ні гривень/.test(повний),
  'the condition reference must be separated from a proven optimum and from any number of its own');

/* ── 8 · КОЖНА НАЗВАНА ВІДСУТНІСТЬ МАЄ ЛЮДСЬКЕ ПОЯСНЕННЯ ────────── */
const блокери=['NO_EXPERT_MODEL_FOR_THIS_CROP_GROUP',
  'NO_RECORDED_SEEDING_RATE_FOR_THIS_FIELD_SEASON',
  'NO_MEASURED_YIELD_TO_SCALE_THE_RELATIVE_RESPONSE',
  'RATE_IS_A_MASS_AND_NO_THOUSAND_SEED_WEIGHT_IS_RECORDED',
  'RATE_IS_OUTSIDE_THE_MODEL_SUPPORT',
  'RATE_UNIT_DOES_NOT_MATCH_THE_MODEL_BASIS',
  'NO_STRATUM_CONDITION_MATCHES_THIS_FIELD_SEASON',
  'THE_STRATUM_ITSELF_REPORTS_NO_DETECTABLE_EFFECT'];
for(const стан of блокери) {
  assert(/[А-ЯІЇЄҐа-яіїєґ]/.test(context.__states[стан]||''),
    `the state ${стан} must have a Ukrainian explanation`);
  const html=context.__expert(напрям({state:стан,recorded_rate:null,
    recorded_rate_basis:'SOWN_KG_PER_HA'}));
  assert(html.includes(context.esc(context.__states[стан])),
    `and it must be rendered for ${стан}`);
  assert(!/т\/га<\/strong>/.test(html),
    `no tonnage may be rendered for the blocked state ${стан}`);
  assert(!/грн\/га/.test(html),
    `and no money for ${стан}`);
}
/* Маса без ТКВ каже САМЕ це, а не «немає даних». */
const маса=context.__expert(напрям({
  state:'RATE_IS_A_MASS_AND_NO_THOUSAND_SEED_WEIGHT_IS_RECORDED',
  recorded_rate:220,recorded_rate_basis:'SOWN_KG_PER_HA'}));
assert(/маси тисячі насінин/.test(маса)&&/не вигадується/.test(маса),
  'the mass blocker must name thousand-seed weight and refuse to invent');
assert(/220 кг\/га/.test(маса),
  'and the recorded mass stays visible in its own unit');

/* ── 9 · ПРИДАТНА НОРМА — ЗНАХІДКА, НЕ НУЛЬ І НЕ НЕВІДОМЕ ────────
   Координатор #6108302230 §3: «A rate inside a supported band may be
   appropriate without a defensible quantified positive credit; do not
   confuse these findings or fabricate zero.» Раніше тут стояв
   розрахований нуль на оптимумі — стану, якого більше немає, бо
   оптимуму ніхто не локалізував. */
const придатна=context.__expert(напрям(Object.assign({},ПОВНИЙ,{
  state:'RECORDED_RATE_IS_SUITABLE_FOR_THESE_CONDITIONS',
  suitability:'RECORDED_RATE_IS_SUITABLE_FOR_THESE_CONDITIONS',
  recorded_rate:55000,
  /* РЕАЛЬНА форма продукту після приймання Власника (пункт 3): шар
     БІЛЬШЕ НЕ призначає `B := A` і не друкує вироджений нуль як ефект.
     Верхнє число порожнє навмисне, а числа несуть НАЗВАНІ пари.
     Фікстура попередньої форми стерегла б те, чого продукт уже не
     віддає, тобто була б порожньою перевіркою. */
  signed_delta_y_t_ha:null,
  qualitative_verdict:'RATE_IS_INSIDE_THE_CONDITION_REFERENCE',
  qualitative_verdict_uk:'записана норма лежить у довідці умов цієї '
    +'страти, тому недобору від рішення про норму модель не приписує',
  no_shortfall_is_attributed_to_the_rate_decision:true,
  the_qualitative_verdict_is_not_a_number:true,
  why_no_single_number:'єдиного числа немає, бо немає ЄДИНОЇ '
    +'обґрунтованої альтернативи',
  alternatives_were_named_before_any_sign:true,
  no_alternative_was_filtered_by_its_sign:true,
  no_universal_control_is_chosen_for_this_crop:true,
  numeric_effects_by_named_alternative:[
    {alternative:'THE_LOW_EDGE_OF_THE_CONDITION_REFERENCE',
     alternative_rate:50000,alternative_rate_unit:'SOWN_SEEDS_PER_HA',
     why_this_alternative_is_named:'нижня межа смуги джерела',
     alternative_applicability:'SOURCE_RECOMMENDED_FOR_THIS_STRATUM',
     named_before_any_sign:true,is_not_a_proven_optimum_for_this_farm:true,
     state:'EFFECT_OF_THIS_NAMED_PAIR_ESTIMATED',
     signed_delta_y_t_ha:-0.0824,signed_delta_y_low_t_ha:-0.1236,
     signed_delta_y_high_t_ha:-0.0412,baseline_yield_t_ha:2.64,
     is_the_effect_of_THIS_pair_only:true,
     may_not_be_summed_with_another_pair:true},
    {alternative:'THE_HIGH_EDGE_OF_THE_CONDITION_REFERENCE',
     alternative_rate:60000,alternative_rate_unit:'SOWN_SEEDS_PER_HA',
     why_this_alternative_is_named:'верхня межа тієї самої смуги',
     alternative_applicability:'SOURCE_RECOMMENDED_FOR_THIS_STRATUM',
     named_before_any_sign:true,is_not_a_proven_optimum_for_this_farm:true,
     state:'EFFECT_OF_THIS_NAMED_PAIR_ESTIMATED',
     signed_delta_y_t_ha:0.0613,signed_delta_y_low_t_ha:0.0306,
     signed_delta_y_high_t_ha:0.0919,baseline_yield_t_ha:2.64,
     is_the_effect_of_THIS_pair_only:true,
     may_not_be_summed_with_another_pair:true},
    {alternative:'THE_STRATUM_CURVE_ANCHOR',
     alternative_rate:55000,alternative_rate_unit:'SOWN_SEEDS_PER_HA',
     why_this_alternative_is_named:'якір кривої · НЕ доведений оптимум',
     alternative_applicability:'CURVE_ANCHOR_NOT_A_PROVEN_FIELD_OPTIMUM',
     named_before_any_sign:true,is_not_a_proven_optimum_for_this_farm:true,
     state:'IDENTICAL_TO_THE_RECORDED_RATE',
     signed_delta_y_t_ha:null,this_is_a_degenerate_pair:true,
     why:'ця названа точка ЗБІГАЄТЬСЯ із записаною нормою, тому пара '
       +'вироджена'}],
  identity_comparison:{alternative:'THE_RECORDED_RATE_ITSELF',
    alternative_rate:55000,signed_delta_y_t_ha:0.0,
    is_exact_and_needs_no_scale:'B := A, тому r(B) - r(A) = 0 тотожно',
    this_is_shown_explicitly_because_it_was_asked_for:true,
    proves_nothing_about_any_other_alternative:true,
    is_not_evidence_of_absence_of_effect:true,
    why_it_is_not_the_headline_number:'порівняння норми із собою не є '
      +'оцінкою норми'},
  forward_opportunity_signed_delta_y_t_ha:null,
  sensitivity_signed_delta_y_t_ha:null,
  no_quantified_credit_is_defensible:true,
  this_is_not_a_proven_advantage_of_the_recorded_rate:true,
  a_suitable_rate_is_a_finding_not_a_missing_value:true,
  expert_modelled_conditional_gross_uah_per_ha:null})));
assert(/норма підходить цим умовам/.test(придатна),
  'a suitable rate must be stated as a finding in words');
assert(/НЕ називаємо/.test(придатна)&&/кредиту за цією моделлю не отримує/.test(придатна),
  'and must say plainly that no defensible amount is claimed');
assert(/НЕ те саме, що нульовий вплив/.test(придатна),
  'and must not be confused with a zero effect');
/* ── ЯКІСНИЙ ПРИСУД ОКРЕМО ВІД ЧИСЕЛ ──────────────────────────────
   Приймання Власника, пункт 3. Присуд «норма придатна» мусить стояти
   словами й бути прямо названий ЯКІСНИМ, а не числом. */
assert(/Норма придатна для цих умов/.test(придатна),
  'a suitable rate must be stated as a qualitative finding');
assert(/ЯКІСНИЙ висновок, а не число/.test(придатна),
  'and must say in words that it is not a number');
assert(/Єдиного числа тут немає навмисне/.test(придатна),
  'and must explain why there is no single headline number');
/* ── НАЗВАНІ ПАРИ · КОЖНА З ПІДСТАВОЮ, ОБИДВА ЗНАКИ ───────────────── */
assert(/нижня межа довідки умов/.test(придатна)
  &&/верхня межа довідки умов/.test(придатна),
  'every named alternative must be rendered by its human name');
assert(/-0,08 т\/га|−0,08 т\/га/.test(придатна),
  'the negative named pair must keep its minus');
assert(/\+0,06 т\/га/.test(придатна),
  'and the positive named pair must keep its plus');
assert(/class="negative"/.test(придатна)&&/class="positive"/.test(придатна),
  'both signs must be visible: a list of one sign would mean the control '
  +'was picked for its sign');
assert(/названі ДО будь-якого знака й жодна не відбиралась за знаком/
  .test(придатна),
  'the card must state that alternatives were named before any sign');
assert(/НЕ складаються/.test(придатна),
  'and that the independent effects are not summable');
/* ── ВИРОДЖЕНА ПАРА · НАЗВАНА, А НЕ ТИХИЙ НУЛЬ ─────────────────────── */
assert(/ЗБІГАЄТЬСЯ із записаною нормою · пара вироджена/.test(придатна),
  'a named point equal to the recorded rate must be named degenerate, '
  +'never silently shown as a zero effect');
/* ── ТОТОЖНЕ ПОРІВНЯННЯ · ВИДИМЕ Й ЗАПЕРЕЧЕНЕ ─────────────────────── */
assert(/Тотожне порівняння/.test(придатна)
  &&/<strong class="neutral">0,000 т\/га<\/strong>/.test(придатна),
  'the identity comparison must be shown with its neutral zero');
assert(/НЕ доводить відсутності ефекту щодо іншої альтернативи/
  .test(придатна),
  'and must deny proving absence of effect against another alternative');
assert(!/Чого нормі не вистачило/.test(придатна),
  'the suitable case must not be worded as a shortfall');
assert(!/грн/.test(придатна),'and prints no money');
/* Довідка умов усе одно видна: присуд без неї не читається. */
assert(/Довідка для умов цього поле-сезону/.test(придатна),
  'the condition reference stays visible even where there is no number');

/* Плато вище довідки: кари немає, і це сказано, а не намальовано нулем. */
const плато=context.__expert(напрям(Object.assign({},ПОВНИЙ,{
  state:'RECORDED_RATE_IS_ABOVE_THE_REFERENCE_BUT_NO_PENALTY_IS_SUPPORTED',
  suitability:'RECORDED_RATE_IS_ABOVE_THE_REFERENCE_BUT_NO_PENALTY_IS_SUPPORTED',
  signed_delta_y_t_ha:null,forward_opportunity_signed_delta_y_t_ha:null,
  sensitivity_signed_delta_y_t_ha:null,
  no_penalty_is_supported_on_this_side:true,
  this_is_not_a_zero_effect:true,
  expert_modelled_conditional_gross_uah_per_ha:null})));
assert(/ПЛАТО/.test(плато)&&/спаду джерело не спостерігало/.test(плато),
  'a declared plateau must be named as such');
assert(/Кари, якої ніхто не міряв, ми не нараховуємо/.test(плато),
  'and no unmeasured penalty may be charged');
assert(/нуля замість неї не малюємо/.test(плато),
  'and no zero is drawn in its place');
assert(!/т\/га/.test(плато)&&!/грн/.test(плато),
  'the plateau case prints no number at all');

/* ── 10 · БЛОК ЖИВЕ В ДИТИНІ НОРМИ АКТИВНОЇ ДЕТАЛІ ──────────────── */
state.decisionChild='Норма висіву';
const деталь=context.__detail({direction_key:'hybrid',quantities:{},
  component_assessments:{rate_expert_response:ПОВНИЙ}});
state.decisionChild=null;
const без=context.__detail({direction_key:'hybrid',quantities:{},
  component_assessments:{rate_expert_response:ПОВНИЙ}});
assert(/е03-expert/.test(деталь),
  'the expert block must render inside the active rate-child detail');
assert(!/е03-expert/.test(без),
  'and only there: it is the rate child’s own answer');

/* ── 11 · ОДИНИЦІ НАЗВАНІ СЛОВАМИ ───────────────────────────────── */
const py=fs.readFileSync('app/core/напрями/наука.py','utf8');
const початок=py.indexOf('ОСНОВИ_ЕКСПЕРТНОЇ_МОДЕЛІ = (');
assert(початок>=0,'the engine must declare the expert rate bases');
const блок=py.slice(початок,py.indexOf('\n)',початок));
const оголошені=[...блок.matchAll(/"([A-Z_]+)"/g)].map(m=>m[1]);
assert(оголошені.length>=6,'the engine must declare the expert rate bases');
for(const основа of оголошені)
  assert(/[А-ЯІЇЄҐа-яіїєґ²]/.test(context.__units[основа]||''),
    `the rate basis ${основа} must have a Ukrainian name in the client`);
for(const ключ of Object.keys(context.__units))
  assert(оголошені.includes(ключ),
    `the client names a rate basis the engine never declares: ${ключ}`);

/* ── 13 · ДОВІДКА В ЗАПИСАНІЙ ОДИНИЦІ · GO §C ────────────────────
   Там, де числа бути не може, поле-сезон не лишається в тиші: поруч із
   названою відмовою стоїть агрономічна довідка В ТІЙ САМІЙ одиниці.
   Вона мусить бути видимою і мусить бути НЕЗДАТНОЮ дати число. */
const ДОВІДКА={
  state:'RATE_REFERENCE_IN_THE_RECORDED_UNIT_SHOWN',
  reference_id:'ref.winter_wheat.rate_kg_per_ha.v1',
  evidence_strength:'LOW',
  band_low:140,band_high:200,band_unit:'SOWN_KG_PER_HA',
  anchored_on:'Teagasc recommends 140 to 200 kg/ha of seed for winter wheat',
  why_the_band_is_this_wide:'the same target population spans 140-200 kg/ha on thousand-grain weight alone',
  establishment_the_recommendation_assumes:'70 per cent in the worked example',
  sowing_window_the_recommendation_assumes:'end of September to early November',
  where_the_recorded_rate_sits:'RECORDED_RATE_IS_ABOVE_THE_ADVISORY_BAND',
  sitting_outside_the_band_is_not_a_proven_loss:true,
  sitting_inside_the_band_is_not_a_proven_gain:true,
  produces_no_yield_response:true,produces_no_money:true,
  is_not_a_proven_optimum:true,is_not_a_response_model:true,
  source_anchors:[{citation:'Teagasc, Sowing and varieties, winter cereals',
    what_it_establishes:'that a national advisory service recommends 140-200 kg/ha',
    what_it_does_not_establish:'any yield response to seed rate whatsoever'}],
  transfer_limits:['this is an advisory recommendation, not an experiment'],
};
const зДовідкою=context.__expert(напрям({
  state:'RATE_IS_A_MASS_AND_NO_THOUSAND_SEED_WEIGHT_IS_RECORDED',
  recorded_rate:220,recorded_rate_basis:'SOWN_KG_PER_HA',
  rate_reference_in_the_recorded_unit:ДОВІДКА}));
/* Відмова НЕ зникла: довідка стоїть поруч, а не замість неї. */
assert(/маси тисячі насінин/.test(зДовідкою)&&/не вигадується/.test(зДовідкою),
  'the named refusal must survive beside the reference');
/* Смуга видна, і саме в кілограмах. */
assert(/140 кг\/га\s*–\s*200 кг\/га/.test(зДовідкою.replace(/<\/?b>/g,'')),
  'the advisory band must be shown in the unit the farm actually records');
assert(/ВИЩЕ довідкової смуги/.test(зДовідкою),
  'and where the recorded number sits relative to it must be said in words');
/* Жодної тонни й жодної гривні з довідки. */
assert(!/т\/га/.test(зДовідкою.slice(зДовідкою.indexOf('е03-rate-ref'))),
  'the reference block must never print tonnes');
assert(!/грн/.test(зДовідкою.slice(зДовідкою.indexOf('е03-rate-ref'))),
  'the reference block must never print money');
/* І прямо сказано, що це не присуд практиці. */
assert(/не доведена втрата/.test(зДовідкою)&&/не доведений виграш/.test(зДовідкою),
  'sitting outside or inside the band must be declared not a proven loss or gain');
assert(/не є оптимумом/.test(зДовідкою)&&/не є приписом сівалці/.test(зДовідкою),
  'and the reference must deny being an optimum or a prescription');
/* Провенанс доступний, разом із тим, чого джерело НЕ доводить. */
assert(/Звідки довідка\?/.test(зДовідкою),'the provenance must be reachable');
assert(/НЕ доводить: any yield response/.test(зДовідкою),
  'and the anchor must state what it does not establish');

/* Там, де довідки немає, стоїть НАЗВАНА відсутність, а не порожнє місце. */
const безДовідки=context.__expert(напрям({
  state:'RATE_IS_A_MASS_AND_NO_THOUSAND_SEED_WEIGHT_IS_RECORDED',
  recorded_rate:200,recorded_rate_basis:'SOWN_KG_PER_HA',
  rate_reference_in_the_recorded_unit:{
    state:'NO_RATE_REFERENCE_EXISTS_FOR_THIS_CROP_IN_THE_RECORDED_UNIT',
    why:'no advisory sowing-rate reference is declared for this crop group in the unit this farm records',
    produces_no_yield_response:true,produces_no_money:true}}));
assert(/е03-rate-ref-absent/.test(безДовідки),
  'a missing reference must render its own named absence');
assert(!/140|200 кг/.test(безДовідки.slice(безДовідки.indexOf('е03-rate-ref-absent'))),
  'and must never borrow another crop\'s band');

/* ── 14 · ПРИДАТНІСТЬ ВХОДІВ РОЗКРИТА, А НЕ ПРОГЛОЧЕНА ───────────
   Координатор #6108302230 §2: там, де вимір не може захищувано
   зрушити точкову оцінку, межу треба РОЗКРИТИ, а не вдавати, що його
   враховано. */
assert(/Придатність входів/.test(повний),
  'the input applicability level must be visible');
assert(/частина прочитаних вимірів лежить ПОЗА моделлю/.test(повний),
  'and named in Ukrainian, not as a code constant');
assert(/Смуга чутливості НЕ покриває/.test(повний),
  'and the span must say which dimensions it does not cover');
assert(/ємність катіонного обміну/.test(повний)&&/міжряддя/.test(повний),
  'each uncovered dimension must be named in Ukrainian');
assert(/множника розширення для них не вигадано/.test(повний),
  'and the absence of an invented widening factor must be stated');
/* Причина для кожного виміру доступна, і відсутність позначена. */
const чому14=блок14(повний);
assert(/Прочитано, але поза моделлю/.test(чому14),
  'the per-dimension reasons must be reachable');
assert(/universal slope per unit of exchange capacity/.test(чому14),
  'with the real reason, not a placeholder');
assert(/на цьому поле-сезоні відсутній/.test(чому14),
  'and an absent dimension must be marked absent, never silently zero');
function блок14(markup){
  const i=markup.indexOf('<details class="е03-expert-why"');
  assert(i>=0,'the why block must exist');
  return markup.slice(i);
}

/* ── 15 · ПОХІДНА КІЛЬКІСТЬ ІЗ МАСИ · ІНТЕРВАЛ, НЕ ЧИСЛО ─────────
   Уточнення Власника §5 дозволило приблизну ТКВ, але як ОКРЕМУ похідну
   оцінку з пронесеною невизначеністю. В інтерфейсі це мусить читатись
   саме так, і НІКОЛИ як виміряна кількість. */
const похідне=context.__expert(напрям({
  state:'RATE_IS_A_MASS_AND_NO_THOUSAND_SEED_WEIGHT_IS_RECORDED',
  recorded_rate:259,recorded_rate_basis:'SOWN_KG_PER_HA',
  derived_count_from_mass:{
    state:'DERIVED_COUNT_INTERVAL_LIES_WHOLLY_OUTSIDE_THE_SUPPORT',
    derived_low:282.5,derived_high:550.4,
    target_basis:'ESTABLISHED_PLANTS_PER_SQ_M',
    support_low:70,support_high:250,
    thousand_seed_weight_assumed_g:[40,55],
    thousand_seed_weight_source:'Teagasc, Sowing and varieties, winter cereals',
    thousand_seed_weight_primary_source_read:true,
    what_the_tsw_source_does_not_give:'it gives an advisory RANGE for the formula, not this farm seed lots',
    second_assumption:'FIELD_ESTABLISHMENT_FRACTION',
    second_assumption_range:[0.60,0.85],
    second_assumption_source:'Teagasc states field germination often falls to 60-70 per cent',
    is_a_measured_seed_count:false,
    the_interval_is_the_answer_not_its_midpoint:true,
    why_this_state:'the derived count interval lies wholly OUTSIDE the tested support'},
}));
assert(/Похідна кількість із маси/.test(похідне),
  'the derived count must be shown');
assert(/282,5 рослин\/м² – 550,4 рослин\/м²/.test(похідне.replace(/<\/?b>/g,'').replace(/\u00a0/g,' ')),
  'as an INTERVAL in the model basis, not a single number');
assert(/40–55 г/.test(похідне),'with the assumed thousand-seed weight range');
assert(/60 %–85 %/.test(похідне),
  'and the separate establishment assumption, because sown is not established');
assert(/Перевірена опора моделі/.test(похідне),
  'and the tested support it is judged against');
assert(/увесь похідний інтервал лежить ПОЗА перевіреною опорою/.test(похідне),
  'and the verdict on the interval in words');
assert(/НЕ виміряна кількість насінин/.test(похідне),
  'it must deny being a measured seed count');
assert(/Записана норма лишається в кілограмах такою, як її записали/.test(похідне),
  'and confirm the recorded mass is preserved as recorded');
assert(/Відповідь тут — весь інтервал, а не його середина/.test(похідне),
  'and say the interval is the answer, not its midpoint');
/* Жодного знакового числа врожаю з похідного шляху. */
assert(!/т\/га/.test(похідне),'no tonnes may come out of a derived interval');
assert(!/грн/.test(похідне),'and no money');
/* Провенанс припущень доступний. */
assert(/Звідки припущення\?/.test(похідне)&&/Teagasc/.test(похідне),
  'the source of the assumption must be reachable');
assert(/Чого джерело НЕ дає/.test(похідне),
  'together with what that source does not give');
/* А де повного тексту не читали — це сказано, не замовчано. */
const зРеферату=context.__expert(напрям({
  state:'RATE_IS_A_MASS_AND_NO_THOUSAND_SEED_WEIGHT_IS_RECORDED',
  recorded_rate:200,recorded_rate_basis:'SOWN_KG_PER_HA',
  derived_count_from_mass:{
    state:'DERIVED_COUNT_INTERVAL_STRADDLES_THE_SUPPORT_BOUNDARY',
    derived_low:555.6,derived_high:1000,
    target_basis:'SOWN_SEEDS_PER_SQ_M',support_low:300,support_high:600,
    thousand_seed_weight_assumed_g:[20,36],
    thousand_seed_weight_doi:'10.1002/ael2.20080',
    thousand_seed_weight_primary_source_read:false,
    is_a_measured_seed_count:false}}));
assert(/ПЕРЕТИНАЄ межу опори/.test(зРеферату),
  'a straddling interval must say so');
assert(/Повний текст цього джерела з цього середовища недосяжний/.test(зРеферату),
  'and an abstract-only reading must be declared, never hidden');
assert(/DOI 10\.1002\/ael2\.20080/.test(зРеферату),
  'with its DOI available');

/* ── 16 · ПʼЯТЬ СТАНІВ ПРИДАТНОСТІ МАЮТЬ ОКРЕМІ СЛОВА ────────────
   Координатор #6108397864 §1C і §7.2: TOO_LOW / IN_SUITABLE_BAND /
   TOO_HIGH / FLAT-OR-UNDETECTABLE / NOT_ASSESSABLE мусять читатись як
   пʼять різних відповідей, а не зливатись у «не встановлено». */
const пʼять=['RECORDED_RATE_IS_BELOW_THE_CONDITION_REFERENCE',
  'RECORDED_RATE_IS_SUITABLE_FOR_THESE_CONDITIONS',
  'RECORDED_RATE_IS_ABOVE_THE_CONDITION_REFERENCE',
  'RESPONSE_IS_FLAT_OR_UNDETECTABLE_FOR_THESE_CONDITIONS',
  'SUITABILITY_IS_NOT_ASSESSABLE_FOR_THIS_FIELD_SEASON'];
const слова=new Set();
for(const стан of пʼять) {
  const r=context.__expert(напрям({state:стан,suitability:стан,
    recorded_rate:68000,recorded_rate_basis:'SOWN_SEEDS_PER_HA',
    condition_reference_low:50000,condition_reference_high:60000,
    condition_reference_unit:'SOWN_SEEDS_PER_HA'}));
  const м=r.match(/е03-expert-verdict [a-z]+"><strong>([^<]+)</);
  assert(м,`the verdict for ${стан} must render its own word`);
  слова.add(м[1]);
}
assert.strictEqual(слова.size,5,
  'all five suitability states must read as five different answers');
/* Плоский відгук НЕ читається як «норма була доброю» і НЕ як нуль. */
const плоскийВид=context.__expert(напрям({
  state:'RESPONSE_IS_FLAT_OR_UNDETECTABLE_FOR_THESE_CONDITIONS',
  suitability:'RESPONSE_IS_FLAT_OR_UNDETECTABLE_FOR_THESE_CONDITIONS',
  recorded_rate:75000,recorded_rate_basis:'SOWN_SEEDS_PER_HA'}));
assert(/МЕЖА ЧУТЛИВОСТІ джерела/.test(плоскийВид),
  'a flat response must be named a detection limit');
assert(/не доведений нуль/.test(плоскийВид)
  &&/не «норма була доброю»/.test(плоскийВид),
  'and must be distinguished from both a proven zero and a suitable rate');

/* ── 17 · ЧУТЛИВІСТЬ ЗА МИНУЛИХ УМОВ І НАЗВАНА БАЗА ────────────
   §1E: відгук через названий інтервал, обидва знаки; Y0 не має
   права тихо стати очікуваним урожаєм наступного сезону. */
assert(/Чутливість моделі за минулих умов/.test(повний),
  'the historical-condition sensitivity surface must be reachable');
assert(/нижня межа довідки|верхня межа довідки/.test(повний),
  'with its points named in Ukrainian');
assert(/найвища ПЕРЕВІРЕНА норма/.test(повний),
  'including the tested-support edge');
assert(/крайня чутливість, а не варіанти для сівби/.test(повний),
  'which must be declared an extreme sensitivity, not a candidate practice');
assert(/Точки тут НАЗВАНІ, а не згенеровані сіткою/.test(повний),
  'and the points must be declared named rather than a generated grid');
assert(/\+0,58 т\/га/.test(повний)&&/-0,23 т\/га|−0,23 т\/га/.test(повний),
  'both an upside and a downside must appear on the surface');
assert(/історична ПРОКСІ для масштабу, а НЕ очікуваний урожай наступного року/
  .test(повний),
  'the baseline must be named a historical proxy, never an expected future yield');

/* ── 12 · КОЖЕН КЛАС РОЗМІТКИ МАЄ СТИЛЬ ─────────────────────────── */
const css=fs.readFileSync('app/web/звіт-03.css','utf8');
const класи=new Set();
for(const розмітка of [повний,придатна,плато,маса,зДовідкою,безДовідки,похідне,зРеферату,плоскийВид])
  for(const m of розмітка.matchAll(/class="([^"]+)"/g))
    for(const к of m[1].split(/\s+/))if(к.startsWith('е03-'))класи.add(к);
assert(класи.size>=5,'the expert block must emit its own named classes');
for(const к of класи)
  assert(css.includes(`.${к}`),`the stylesheet must style .${к}`);

console.log('PASS: Screen 03 expert rate response shows both directions, '
  +'declares every assumption, and never dresses a modelled number as proven');
