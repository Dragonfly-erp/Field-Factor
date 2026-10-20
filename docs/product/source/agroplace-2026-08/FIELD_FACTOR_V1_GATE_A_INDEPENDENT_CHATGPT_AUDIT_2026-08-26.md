<!-- FieldFactor · копія джерела із серпневого хендофу Agroplace (24–26.08.2026). ЧЕРНЕТКА-ДЖЕРЕЛО, НЕ АВТОРИТЕТ: не є погодженням, контрактом чи порядком робіт. Ідентифікатори господарства-пілота замасковано. SHA-256 оригіналу: 3ab56fba3d9355597d38689a860d893dbe47b862966d33378b8648d3c04bbac9. Опис теки — ЩО_ТУТ.md, перелік — ІНДЕКС.md. -->

# FIELD FACTOR V1 — INDEPENDENT AGRONOMIC CALCULATION AUDIT
## Gate A · 16 Persistent Signals · Independent ChatGPT Review

**Date:** 2026-08-26  
**Reviewer:** ChatGPT · independent adversarial calculation-first review  
**Scope:** persistent calculation/state substrate only; not implementation, UI, or the full 90-mechanism Force/rheostat audit  
**Package integrity:** `SHA256SUMS.txt` verified successfully for the supplied audit package.  
**Authority order applied:** Explicit Owner decisions → Final Resolution Sweep → individual Signal Contract → accepted registries/lifecycle/lineage/data requirements → Golden Cases as evidence only → ГОСПОДАРСТВО-ПІЛОТ v0.2 as factual/test substrate. Legacy material was not used to override accepted authority.

---

# 1. FINAL VERDICT

## `HOLD_16_SIGNAL_MATH`

The 16-signal architecture is largely coherent, and most unresolved production items are correctly represented as explicit `UNKNOWN/HOLD` debt rather than fabricated values. However, Gate A cannot close because **four accepted persistent calculation/classification rules are not deterministic for all valid inputs**.

### Gate-A blocking defects

1. **`CORE_A_TEXTURE` — bulk-density anchor lookup is non-functional as a one-to-one classifier.**  
   `PARAM.COREA.BD_ANCHORS_BY_TEXTURE@v1` assigns different anchors to overlapping USDA class groups. Exact `loam` appears in two rows; exact `silt loam` appears in two rows; part of `clay loam` is also potentially duplicated. The registry simultaneously says applicability is `exact USDA class × exact measured layer × governed BD method`. No accepted precedence/disambiguation rule resolves the overlap.

2. **`CORE_C_PH` — H₂O reaction bands have uncovered raw-precision intervals.**  
   `PARAM.PH.H2O_REACTION_CLASSES@v1` uses bands such as `3.5–4.4`, `4.5–5.0`, `5.1–5.5`, etc. The same contract explicitly preserves raw values beyond one decimal (`7.84` example) and does not say to round before classification. Values such as `4.45`, `5.05`, `5.55`, `6.55`, `7.35`, or `8.45` therefore have no deterministic class.

3. **`CORE_C_BASE_SATURATION` — ESP class endpoints overlap.**  
   `PARAM.BS.ESP_THRESHOLDS@v1` defines `15–30 ELEVATED`, `30–50 HIGH`, `50–70 VERY_HIGH`. Exact `30` and `50` satisfy two stated bands. No endpoint/tie rule is bound.

4. **`CORE_C_NUTRIENT_SUPPLY` — DTPA-Zn bands have uncovered raw-precision intervals.**  
   `PARAM.NUT.ZN_DTPA_REFERENCE_BANDS@v1` defines `0.00–0.50 LOW`, `0.51–0.75 MARGINAL`, `≥0.76 NOT_LOW_REFERENCE`, but no reporting-precision or pre-classification rounding rule is canonical. Valid values such as `0.505` and `0.755 mg/kg` are unclassified.

These are not ГОСПОДАРСТВО-ПІЛОТ data gaps. They are accepted-rule defects: an engineer must invent load-bearing behavior to produce a result. MODEL_TEST cannot lawfully repair them because synthetic fixtures may exercise a rule, but may not invent the missing production rule.

### Separate evidence nonconformance — important, but not a fifth production-contract defect

The supplied ГОСПОДАРСТВО-ПІЛОТ v0.2 MEM_D recalculation artifact is **not an exact execution of the accepted MEM_D contract**:

- accepted Signal Contract / Method Registry: `5000` joint-year cluster bootstrap replicates, **two-sided 90% percentile interval**, deterministic hash seed of method/reference-set versions, fixed provisional anchors `0.727 / 1.070`;
- v0.2 recalculation report/JSON: seed `20260825`, **95%** joint-year CI, and dynamic Tukey-derived anchors `0.8185 / 1.1581` from the 21 current point estimates.

Because authority flows from Contract to evidence, the contract wins. This means the v0.2 `PASS` artifact cannot itself be used as exact proof that canonical MEM_D mathematics has been executed. It should be regenerated or explicitly relabelled before being used as acceptance evidence. The underlying canonical MEM_D formulas remain mostly lawful, so this mismatch is not counted as a fifth Gate-A mathematical blocker.

### Per-signal verdict count

| Verdict | Count | Signals |
|---|---:|---|
| `PROVEN` | 3 | `CORE_C_SOIL_ANALYSIS`, `MEM_A_ROTATION_PATTERN`, `MEM_C_HERBICIDE_MOA_LEGACY` |
| `PARTIAL` | 9 | `CORE_B_WATER_BEHAVIOUR`, `CORE_C_ORGANIC_MATTER`, `CORE_D_RELIEF`, `CORE_E_OPERABILITY`, `MEM_B_DISEASE`, `MEM_B_PEST`, `MEM_B_WEED`, `MEM_D_YIELD_PERFORMANCE`, `MEM_E_MANAGEMENT_RESPONSE` |
| `UNRESOLVED` | 0 | — |
| `WRONG` | 4 | `CORE_A_TEXTURE`, `CORE_C_PH`, `CORE_C_BASE_SATURATION`, `CORE_C_NUTRIENT_SUPPLY` |
| `NOT_IMPLEMENTED` | 0 | not used; implementation absence cannot be inferred merely because runtime source is outside this audit |

---

# 2. 16-SIGNAL CALCULATION MATRIX

| # | Signal | Agronomic question | Required inputs | Exact calculation / rule | Thresholds / parameter IDs | Output semantics | REAL status | MODEL_TEST status | Lineage risk | Verdict |
|---:|---|---|---|---|---|---|---|---|---|---|
| №1 | `CORE_A_TEXTURE` | What physical substrate/texture and directly supported structural state does the field have? | sand/silt/clay %, method/depth/sample identity; source USDA class; BD by layer + method; optional penetrometer/root/pit evidence | PSD QC `98≤Σfractions≤102`; if exactly one fraction absent, `missing=100-known1-known2`; deterministic USDA class; mineral-soil porosity `1-BD/2.65`; BD screen by class/layer | `PARAM.COREA.PARTICLE_FRACTION_CLOSURE@v1`; `THIRD_FRACTION_DERIVATION`; `USDA_CLASSIFIER_VERSION`; `BD_ANCHORS_BY_TEXTURE`; `MINERAL_PARTICLE_DENSITY` | persistent substrate/structural descriptors; no texture-only hard Gate | `REAL_PARTIAL` | `MODEL_REQUIREMENT_DEFECT` | `FFL_SOIL_SUBSTRATE_RESOURCE_BUFFERING`; high double-count risk with water/OM/CEC | `WRONG` |
| №2 | `CORE_B_WATER_BEHAVIOUR` | What measured/modelled/proxy evidence exists about field water storage and recurring water behavior? | direct θFC/θPWP/method/depth; or PTF inputs; drainage/wetness observations; comparable metric/ref set | direct `AWC_vv=θFC-θPWP`; `AWC_mm=(θFC-θPWP)×layer_mm`; PTF only after version/domain/physical guards; relative groups only in comparable cohort | S&R coefficient set unresolved; domain guard OM≤8%, BD 1.0–1.8, clay≤60, sand≤95; p20/p40/p60/p80 relative groups | parallel MEASURED / MODELLED / PROXY facets; no CEC-as-PAW; current wetness stays contextual | `REAL_PARTIAL` | `MODEL_TEST_INCOMPLETE` | shared soil-substrate/water lineage | `PARTIAL` |
| №3 | `CORE_C_PH` | What method-specific soil reaction evidence exists? | raw pH, medium (`H2O`/`KCl`), method, ratio/procedure, depth, sample/field binding, date/source | H₂O descriptive reaction lookup; KCl stays raw until KCl rule; historical delta only for comparable methods | `PARAM.PH.H2O_REACTION_CLASSES@v1`; trend threshold unresolved | descriptive reaction facet + method/source/history/readiness; no pH-alone universal Force | `REAL_CONFLICT` | `MODEL_REQUIREMENT_DEFECT` | one soil-reaction lineage with nutrient/acidity mechanisms | `WRONG` |
| №4 | `CORE_C_BASE_SATURATION` | What method-valid exchange-complex/CEC/cation-share and sodicity evidence exists? | method-specific CEC/ECEC; compatible exchangeable cations; explicit denominator; units; carbonate/salt context; source binding | total BS=`sum(exchangeable base cations)/compatible CEC×100`; ESP only when denominator/method valid; no `Na%` shortcut | `PARAM.BS.TOTAL_BASE_SATURATION_FORMULA@v1`; `ESP_THRESHOLDS@v1`; cation-sum tolerance unresolved | CEC/cation descriptors, valid ESP class; no BCSR ideal target; no hard Gate from general ESP prior alone | `REAL_CONFLICT` | `MODEL_REQUIREMENT_DEFECT` | sodicity/structure and soil chemistry shared lineage | `WRONG` |
| №5 | `CORE_C_ORGANIC_MATTER` | What analyte-specific OM/SOC evidence and comparable historical change exists? | analyte identity, method, unit, depth, date, sample/field binding, calibration/conversion if any | preserve OM/SOC/humus/LOI separately; pair delta=`current-previous` only if comparable; relative groups only within same analyte/method/depth; trend requires governed evidence | no universal `SOC×1.724`; `PARAM.OM.SOC_SOM_CONVERSION` unresolved; trend repeatability/time unresolved | analyte descriptor, relative position, pair delta/trend readiness; no universal “good OM” state | `REAL_CONFLICT` | `MODEL_TEST_INCOMPLETE` | same substrate lineage with CEC/water/structure | `PARTIAL` |
| №6 | `CORE_C_NUTRIENT_SUPPLY` | What method-valid nutrient test states are LOW / NOT_LOW / UNKNOWN, without turning them into rates or support? | analyte, extraction method, value/unit, depth, pH/carbonate applicability, sample binding/freshness, crop scope for contextual response | method-specific lookups: Bray P `<10`; Olsen P `<8`; NH4Ac K `≤100`; NH4Ac Mg `≤50`; S/B unresolved; DTPA-Zn reference bands | `PARAM.NUT.*`; `NOT_LOW` is neutral | independent element facets; `NOT_LOW_BY_METHOD` never CAPACITY/SUPPORT; no fertilizer rate | `REAL_CONFLICT` | `MODEL_REQUIREMENT_DEFECT` | pH and nutrient evidence may feed one element mechanism voice | `WRONG` |
| №7 | `CORE_C_SOIL_ANALYSIS` | Is soil analytical evidence usable/readable for a specific consumer? | package/sample IDs, field assignment, method, unit, depth, dates, source identities, schema parity/conflicts | `NO UNIVERSAL CALCULATION — structured evidence/state only`; per-consumer QC/readiness gates | analyte freshness delegated; no completeness score | `USABLE/PROVISIONAL/HELD/SUPERSEDED/UNKNOWN`; package readiness states; `force_eligible=false` | `REAL_CONFLICT` | `MODEL_TEST_VALID` | same evidence package must not create independent agronomic votes | `PROVEN` |
| №8 | `CORE_D_RELIEF` | What verified terrain geometry/topography descriptors exist? | authoritative geometry, CRS, vertical datum, DEM identity/resolution/conditioning, neighboring hydrological context | robust relief=`p95-p05`; slope quantiles; TPI=`z_center-mean(z_neighborhood)`; TWI=`ln(a/tanβ)` only with bound routing/conditioning; aspect circular | TPI radii ~90m/~300m; slope<1% processing cutoff provisional; several terrain bindings unresolved | terrain descriptors/proxies; no global “slope=bad” Force | `REAL_PARTIAL` | `MODEL_TEST_INCOMPLETE` | terrain→water→operability overlap | `PARTIAL` |
| №9 | `CORE_E_OPERABILITY` | Which intrinsic/recurrent field-caused physical constraints affect a named operation/machine? | entry/headland/obstacle geometry; machine dimensions; operation identity; wet trafficability/delay observations + coverage/attribution | no universal score; exact physical geometry can establish operation-specific impossibility; recurrence requires repeated evidence + coverage + field-cause attribution | recurrence/wetness/lag/terrain mappings unresolved | operation-specific persistent evidence/readiness; exact physical `BLOCK` only when factual prerequisites are complete | `REAL_PARTIAL` | `MODEL_TEST_VALID` | relief/drainage/wetness and operability can double-vote | `PARTIAL` |
| №10 | `MEM_A_ROTATION_PATTERN` | What crop/family/host sequence facts and return intervals are actually known? | calendar-complete crop history, canonical crop/family/host IDs, known/unknown/fallow slots | known share=`count/known`; lower bound=`count/all`; unknown share=`unknown/all`; `H=-Σp ln p`; effective diversity=`exp(H)`; predecessor=`Y-1`; return interval exact only through fully known interval | no universal “narrow/diverse” threshold; 8-calendar-year and full-history windows | factual sequence descriptors; censored/unknown intervals stay explicit; no direct Force | `REAL_CONFLICT` | `MODEL_TEST_VALID` | host continuity legitimately shared with disease | `PROVEN` |
| №11 | `MEM_B_DISEASE` | Which canonical diseases were positively observed, negatively assessed with coverage, recurrent, or only proxy/modelled? | disease/host identity, season/date/phase, observation event identity, incidence/severity carrier, coverage, method/source | valid positive event makes season positive; true negative requires validated coverage; recurrence≥2 distinct host seasons; separate calendar/host/covered-host shares | within-season summary and universal recency decay not bound | positive, negative-with-coverage, unknown, recurrent-positive, modelled/proxy evidence; stars only source provenance | `REAL_PARTIAL` | `MODEL_TEST_VALID` | rotation host continuity and disease outcome share lineage | `PARTIAL` |
| №12 | `MEM_B_PEST` | What pest abundance/trap/injury evidence exists and repeats under comparable semantics? | canonical pest + life stage, crop/phase, sampling/trap method, unit, trap/lure/operability/exposure, injury, coverage | trap zero is negative only with operable compatible trap + exposure; abundance≠injury; recurrence≥2 comparable seasons; injury attribution separate | trap normalization and production economic-threshold bindings unresolved | abundance, trap, injury, recurrence, covered-negative, unknown/proxy facets | `REAL_PARTIAL` | `MODEL_TEST_VALID` | one pest-damage event; beneficials are modifiers, not subtraction | `PARTIAL` |
| №13 | `MEM_B_WEED` | Which weeds emerged/persisted, with what density/cover/frequency/spatial evidence, and what is separately known about seedbank/propagules? | canonical weed/role, date/crop/phase, carrier metric/unit, spatial coverage, seedbank method/proxy, treatment-survival evidence | density/cover/frequency/patch area not interchangeable; emergence≠seedbank; recurrence≥2 comparable seasons; negative requires coverage | seedbank proxy and cohort derivation unresolved | emerged-population memory, seedbank/propagule evidence, recurrence, covered-negative/unknown; survival not resistance | `REAL_PARTIAL` | `MODEL_TEST_VALID` | emergence/seedbank related but not interchangeable; resistance routed to MEM_C | `PARTIAL` |
| №14 | `MEM_C_HERBICIDE_MOA_LEGACY` | Which herbicide AI/MoA exposures occurred, what selection-pressure history exists, and where can carryover/resistance be lawfully assessed? | product→composition→AI→HRAC identity; application event/date/rate/geometry; weed object; candidate/soil/weather/source for carryover; scoped resistance diagnostics | one application lineage; count application/AI-season/MoA-season separately; repeated MoA marker at ≥3 seasons; carryover only with exact complete rule/input; confirmed resistance scoped to tested object | `PARAM.MEMC.REPEATED_MOA_SEASONS@v1=3` provisional; AI plant-back rules unresolved production | exposure/selection descriptor, carryover readiness/HOLD, scoped resistance evidence; repeated exposure≠resistance | `REAL_PARTIAL` | `MODEL_TEST_VALID` | product→AI→MoA is one causal exposure lineage; carryover and resistance remain distinct processes | `PROVEN` |
| №15 | `MEM_D_YIELD_PERFORMANCE` | What can historical yields say about field-relative performance, variability, rank and uncertainty without prediction? | valid yield observations; crop/year/farm; exact eligible peer set; compatible basis/regime; observation quality; versioned ref set | annual `yield/peer median`; general median annual index; crop median; sample CV; observed min/max; Tukey hinges; midrank groups; joint-year bootstrap; reference separation | anchors `.727/1.070`; 5000; 90%; group boundaries .2/.4/.6/.8; support n; historical stress classifier unresolved | multi-facet historical descriptors only; no yield prediction/field score | `REAL_AVAILABLE` | `MODEL_TEST_VALID` | same annual outcome feeds MEM_D and may feed MEM_E once, not two response votes | `PARTIAL` |
| №16 | `MEM_E_MANAGEMENT_RESPONSE` | What field-specific response can be causally attributed to a named management intervention versus a named comparator? | exact intervention/comparator; assignment; actual exposure; experimental unit/geometry; design/randomization/replication; outcome; context; effect estimand; uncertainty | conceptual effect=`Y(A)-Y(B)`; estimator is design-specific (difference/ratio/% etc.); no comparator→no causal response; bundle result stays bundle-level | no universal N; buffer/interference, yield-quality, MAID, context similarity unresolved | causal estimate + design/evidence class, association-only, declared response, or `UNRESOLVED_CONFOUNDED`; lifecycle separate | `REAL_PARTIAL` | `MODEL_TEST_VALID` | shared outcome with MEM_D; causal voice belongs to management contrast | `PARTIAL` |

---

# 2A. DETAILED PER-SIGNAL A–J AUDIT

## 1. `CORE_A_TEXTURE` — `WRONG`

**A. Agronomic meaning.** Answers what physical substrate/texture exists and what direct structural evidence exists by layer. It does **not** prove water holding, compaction, root restriction, or a crop-specific Gate from texture alone.

**B. Load-bearing inputs.** Sand/silt/clay fractions (%; same sample/method/depth), source-native USDA class, computed USDA class, bulk density (g/cm³, exact layer and method), substrate domain (mineral vs organic/organomineral), optional moisture-qualified penetration/root/pit evidence. Identity and source provenance are required.

**C. Exact path.**  
`98 ≤ sand+silt+clay ≤ 102`; otherwise conflict. If exactly one fraction is absent and two are valid on the same basis, `missing=100-known1-known2`. Complete valid fractions go through the full deterministic USDA texture classifier. Source class remains separate and can conflict. Mineral-soil total porosity=`1-BD/2.65`. BD uses texture-specific anchors only with exact class/layer/method.

**D. Thresholds.** `PARAM.COREA.PARTICLE_FRACTION_CLOSURE@v1`; `PARAM.COREA.THIRD_FRACTION_DERIVATION@v1`; `PARAM.COREA.USDA_CLASSIFIER_VERSION@v1`; `PARAM.COREA.BD_ANCHORS_BY_TEXTURE@v1`; `PARAM.COREA.MINERAL_PARTICLE_DENSITY@v1=2.65`. Contextual BD Force segmentation and penetration/crusting rules are Layer 2 and not the persistent signal itself.

**E. Output.** Substrate/texture descriptor, source conflict status, structural measurement facets/readiness. No generic hard Gate.

**F. Missing/conflict.** Bad fraction closure → no USDA class. Source/computed class conflict remains explicit. Missing BD → no BD structural screen. Organic-domain violation → no mineral porosity. Missing direct structural evidence does not mean “no restriction”.

**G. REAL ГОСПОДАРСТВО-ПІЛОТ.** `REAL_PARTIAL`: source texture/physical descriptors exist, but direct governed structural measurements are incomplete.

**H. MODEL_TEST.** `MODEL_REQUIREMENT_DEFECT`: fixtures exercise direct structural branches but cannot solve the accepted BD lookup overlap.

**I. Lineage.** High risk with `CORE_B` and OM/CEC-derived water buffering. Same physical substrate evidence cannot receive multiple independent causal votes.

**J. Verdict.** `WRONG`: the BD anchor table is not a one-to-one function of exact USDA class.

## 2. `CORE_B_WATER_BEHAVIOUR` — `PARTIAL`

**A. Meaning.** Separates measured storage, modelled storage, proxy substrate evidence and recurring wetness/drainage behavior. It does not say current water content, future drought, or “CEC=water capacity”.

**B. Inputs.** Direct θFC/θPWP with exact pressure/method/basis/layer; PTF sand/clay/OM/BD with source/assignment; optional CEC/texture/drainage/wetness/satellite/terrain proxy carriers with their own identity and uncertainty.

**C. Exact path.** `AWC_vv=θFC-θPWP`; `AWC_mm_layer=(θFC-θPWP)×layer_thickness_mm`. PTF is only a `MODELLED` carrier and must pass its domain plus `0≤θPWP≤θFC≤θS≤physically_compatible_porosity`. Failed outputs are rejected, not clipped. Comparable metric/reference set can produce p20/p40/p60/p80 relative groups.

**D. Parameters.** Domain guard: OM≤8%, BD 1.0–1.8 g/cm³, clay≤60%, sand≤95%. `PARAM.COREB.SR_COEFFICIENT_SET@v1` remains unresolved, so a production Saxton–Rawls calculation is not yet canonically executable from the package. Separation-confidence, CEC proxy, infiltration proxy, wetness recurrence and satellite-stability bindings also remain unresolved.

**E. Output.** Parallel measured/modelled/proxy facets; descriptors/readiness; no modelled value promoted to measured PAW.

**F. Missing/conflict.** Missing direct water data → direct AWC UNKNOWN, not zero. Out-of-domain PTF → no canonical model output. Different carrier methods are not mixed into one numeric cohort.

**G. REAL.** `REAL_PARTIAL`: ГОСПОДАРСТВО-ПІЛОТ supplies proxy bundles, not a complete direct field-water profile.

**H. MODEL_TEST.** `MODEL_TEST_INCOMPLETE`: direct AWC plumbing is valid; PTF fixture supplies a model output but does not validate/bind the missing coefficient set.

**I. Lineage.** Texture, OM, CEC and terrain can explain the same water mechanism and must not stack as independent votes.

**J. Verdict.** `PARTIAL`.

## 3. `CORE_C_PH` — `WRONG`

**A. Meaning.** Method-specific soil reaction evidence. It does not convert pH into universal crop suitability, nutrient sufficiency, lime need or pesticide persistence.

**B. Inputs.** Raw pH, medium (`H₂O`, `KCl`, other), method/procedure/ratio, depth, sample and field binding, timestamp/source.

**C. Exact path.** H₂O only goes through the reaction-class lookup. KCl is stored separately with no copied H₂O thresholds. Historical delta=`current_ph-previous_comparable_ph`; trend state requires method-specific repeatability/precision binding.

**D. Thresholds.** `PARAM.PH.H2O_REACTION_CLASSES@v1`: `<3.5`; `3.5–4.4`; `4.5–5.0`; `5.1–5.5`; `5.6–6.0`; `6.1–6.5`; `6.6–7.3`; `7.4–7.8`; `7.9–8.4`; `8.5–9.0`; `>9.0`. `PARAM.PH.TREND_THRESHOLD@v1` unresolved.

**E. Output.** H₂O descriptive reaction facet, KCl measured/raw facet, source/method/history/readiness facets. No persistent Force.

**F. Missing/conflict.** Unknown medium → do not classify as H₂O. Conflicting sources → preserve `PH_SOURCE_CONFLICT_OPEN`, do not average. Missing Al/carbonate/crop context → corresponding mechanisms remain UNKNOWN.

**G. REAL.** `REAL_CONFLICT`: supplied package reports unresolved field-soil binding for all 21 fields.

**H. MODEL_TEST.** `MODEL_REQUIREMENT_DEFECT`: method separation/conflict fixtures are valid, but accepted classifier itself leaves raw-precision gaps.

**I. Lineage.** pH and nutrient/exchange-complex observations may support one specific mechanism; pH is not a second independent penalty.

**J. Verdict.** `WRONG`.

## 4. `CORE_C_BASE_SATURATION` — `WRONG`

**A. Meaning.** Method-valid CEC/ECEC, cation-share and ESP/sodicity descriptors. It does not establish ideal BCSR ratios or nutrient deficiency from saturation ratios.

**B. Inputs.** Method-specific CEC/ECEC; compatible exchangeable Ca/Mg/K/Na (and source H/Al if present); units; explicit denominator; source/sample/field/depth; carbonate/salt interference context.

**C. Exact path.** Total BS=`sum(exchangeable base cations)/compatible CEC denominator×100` only under compatible method/units. Source-native shares remain descriptors. ESP is classified only when the method establishes valid ESP/equivalent. `Na%=x` with unknown denominator remains `NA_SHARE_SOURCE_REPORTED`.

**D. Thresholds.** `PARAM.BS.ESP_THRESHOLDS@v1`: `<15`; `15–30`; `30–50`; `50–70`; `>70`. `PARAM.BS.CATION_SUM_TOLERANCE@v1` unresolved; relative-group and carbonate/salt bindings unresolved.

**E. Output.** CEC/cation descriptors, valid ESP descriptor, QC/source facets. No hard Gate from a general ESP prior alone.

**F. Missing/conflict.** Unknown denominator → no ESP. Incompatible cations/CEC → no total BS. Source conflict is retained, not averaged.

**G. REAL.** `REAL_CONFLICT` due unresolved soil-field binding/source worlds.

**H. MODEL_TEST.** `MODEL_REQUIREMENT_DEFECT`: MTO-09 validly exercises ESP=22%, but does not resolve exact 30/50 endpoint ambiguity.

**I. Lineage.** ESP and structure are one sodicity-structure causal family when combined. CEC cannot independently vote again in CORE_B water.

**J. Verdict.** `WRONG`.

## 5. `CORE_C_ORGANIC_MATTER` — `PARTIAL`

**A. Meaning.** Preserves what analyte was measured and allows method-valid comparison. It does not assert universal “low/good/high OM”, universal water gain per 1% OM, or universal SOC↔SOM conversion.

**B. Inputs.** Analyte identity (`OM`, `SOC`, humus, LOI), method, unit/basis, depth, date, source/sample/field identity; explicit calibration if converting; repeatability/time information for trend.

**C. Exact path.** Source-native analytes stay separate. Pair delta=`current-previous` only for comparable analyte/method/depth/basis. Relative position uses same-method/depth comparable cohort. Trend requires ≥3 comparable observations plus sufficient time and change beyond repeatability; exact thresholds are not yet bound.

**D. Parameters.** Universal `SOC×1.724` is forbidden. `PARAM.OM.SOC_SOM_CONVERSION@v1`, separation confidence and trend time/repeatability remain unresolved. No universal absolute OM sufficiency bands.

**E. Output.** Analyte descriptor, source/method conflict, relative position where legal, pair-delta/trend readiness. Water/mineralization/structure/pesticide consequences are contextual.

**F. Missing/conflict.** No conversion factor → preserve original analyte. Source conflicts not averaged. Pair observations do not become a trend automatically.

**G. REAL.** `REAL_CONFLICT`.

**H. MODEL_TEST.** `MODEL_TEST_INCOMPLETE`: method-identity/no-universal-conversion branch is tested, but unresolved production calibration remains intentionally open.

**I. Lineage.** Same substrate evidence can feed water/structure/mineralization mechanisms but must not become multiple votes.

**J. Verdict.** `PARTIAL`.

## 6. `CORE_C_NUTRIENT_SUPPLY` — `WRONG`

**A. Meaning.** Method-specific nutrient test interpretation into `LOW_BY_METHOD`, `NOT_LOW_BY_METHOD`, or `UNKNOWN_BY_METHOD`. It does not calculate fertilizer rate and `NOT_LOW` is not positive agronomic support.

**B. Inputs.** Nutrient/analyte identity, extraction method, raw value/unit, depth, sample/field binding, pH/carbonate applicability, sample age/handling, and crop/context only when a contextual response mechanism is evaluated.

**C. Exact path.** Bray P `<10 mg/kg` if Bray-1 applicable; Olsen P `<8`; NH4Ac K `≤100`; compatible exchangeable/NH4Ac Mg `≤50`; S remains UNKNOWN without governed method/depth/freshness/crop/region rule; B remains raw/UNKNOWN without crop-neutral binding; DTPA-Zn uses the reference bands below.

**D. Thresholds.** DTPA-Zn `0.00–0.50 LOW`, `0.51–0.75 MARGINAL`, `≥0.76 NOT_LOW_REFERENCE`. `PARAM.NUT.NOT_LOW_SEMANTICS@v1`: neutral, never CAPACITY/SUPPORT. S, S freshness, B, detailed Zn crop-response and generic micro applicability are unresolved.

**E. Output.** Independent element facets and QC/applicability states. No universal multi-nutrient score and no rate.

**F. Missing/conflict.** Wrong/unknown method or applicability → `UNKNOWN_BY_METHOD`. Depth transfer is not assumed. Bray in high-pH/calcareous context goes to review/UNKNOWN, not low/not-low truth. Source conflicts are not averaged.

**G. REAL.** `REAL_CONFLICT`.

**H. MODEL_TEST.** `MODEL_REQUIREMENT_DEFECT`: the Zn classifier is not continuous for valid raw precision.

**I. Lineage.** pH/CEC may condition one nutrient mechanism; they do not add independent votes to the same element interpretation.

**J. Verdict.** `WRONG`.

## 7. `CORE_C_SOIL_ANALYSIS` — `PROVEN`

**A. Meaning.** Evidence/readiness of the analytical package for specific consumers. It does not answer whether soil is good/bad or emit agronomic Force.

**B. Inputs.** Sample/package/field IDs, method IDs, units, depths, dates, source identities, field assignment, schema parity, analyte conflicts and method applicability.

**C. Exact path.** `NO UNIVERSAL CALCULATION — structured evidence/state only`. Per-consumer checks decide whether each observation is usable, provisional, held, superseded or unknown.

**D. Parameters.** No universal completeness score. Freshness is analyte/method-specific and delegated; missing expiry rule → `FRESHNESS_UNKNOWN` where relevant.

**E. Output.** Observation states plus package states such as `ABSENT`, `PRESENT_UNVERIFIED`, `PRESENT_PARTIAL`, `PRESENT_VERIFIED`, `CONFLICTED`, `INTEGRITY_HOLD`. `force_eligible=false`.

**F. Missing/conflict.** Broken one analyte does not invalidate unrelated consumers. Conflict remains visible. UNKNOWN never becomes usable by implication.

**G. REAL.** `REAL_CONFLICT`: all 21 current packages are `CONFLICTED_EVIDENCE_READINESS`.

**H. MODEL_TEST.** `MODEL_TEST_VALID`: clean and conflicted assignment/readiness branches are exercised.

**I. Lineage.** Evidence QC is not another agronomic causal voice.

**J. Verdict.** `PROVEN`.

## 8. `CORE_D_RELIEF` — `PARTIAL`

**A. Meaning.** Field geometry/terrain descriptors and terrain-derived proxies. It does not equal measured drainage, measured water content or operability by itself.

**B. Inputs.** Authoritative field geometry, metric CRS, vertical datum, DEM source/resolution/version, raw/conditioned DEM identity, outside-field hydrologic context, optional premium survey/machine elevation.

**C. Exact path.** Robust relief range=`elevation_p95-elevation_p05`. Slope distribution includes p25/p50/p75/p90/p95/max with governed algorithm. TPI=`cell elevation - mean neighborhood elevation`; current reference radii ~90m and ~300m. TWI=`ln(a/tan(beta))` only after flow-routing, conditioning, slope and resolution bindings are explicit. Aspect handled circularly.

**D. Parameters.** Slope<1% aspect-inactive processing cutoff is provisional. D∞ flow is recommended but pending binding. Curvature, depression thresholds, full TWI binding, separation confidence and premium concordance remain unresolved.

**E. Output.** Terrain descriptors/proxies, method/readiness/conflict. No global slope Force or hard Gate.

**F. Missing/conflict.** Geometry conflict holds DEM derivatives. Incompatible DEM/method/resolution are not merged. Missing hydrologic context prevents strong flow claims.

**G. REAL.** `REAL_PARTIAL`.

**H. MODEL_TEST.** `MODEL_TEST_INCOMPLETE`: geometry-conflict branch is exercised; several production terrain bindings remain intentionally open.

**I. Lineage.** Relief, drainage/wetness and operability may be the same terrain-water-execution chain and must not stack.

**J. Verdict.** `PARTIAL`.

## 9. `CORE_E_OPERABILITY` — `PARTIAL`

**A. Meaning.** Intrinsic/recurrent field-caused ability to execute a named operation with a named machine/context. It does not rate the field as universally “operable/bad”, and farm logistics are outside this signal.

**B. Inputs.** Entry width/geometry, obstacles/headlands, machine dimensions, operation class, direct delay/trafficability observations, timestamps, current-vs-recurrent context, denominator/coverage, cause attribution (`FIELD` vs `FARM_RESOURCE`).

**C. Exact path.** No universal scalar. Direct measured usable width compared with a known machine required width can establish exact operation-specific impossibility. Recurrent wetness/delay requires repeated operation-specific evidence plus coverage and field-cause attribution. Declared owner evidence remains `DECLARED`, not observed.

**D. Parameters.** No universal recurrence count, field-capacity constant or slope rule. Wet-trafficability mapping, post-rain lag categories, terrain mapping, relative groups, Force mapping, expiry and machinery-context bindings remain unresolved.

**E. Output.** Operation-specific persistent evidence/readiness; downstream exact `BLOCK` only for factual physical impossibility, not “EXTREME Force”.

**F. Missing/conflict.** No operation coverage → no “no recurring constraint” claim. Current wetness stays contextual and does not rewrite the persistent field state.

**G. REAL.** `REAL_PARTIAL`: all 21 current signals are `UNKNOWN_WITH_DECLARED_CONTEXT_HINTS`.

**H. MODEL_TEST.** `MODEL_TEST_VALID`: MTO-01/02 exercise operation specificity and exact width Gate logic.

**I. Lineage.** Relief/drainage/wetness evidence may be a precursor, not a second independent operability penalty.

**J. Verdict.** `PARTIAL`.

## 10. `MEM_A_ROTATION_PATTERN` — `PROVEN`

**A. Meaning.** Calendar-complete crop/family/host sequence facts. It does not decide whether rotation is “good/diverse” or whether a candidate crop is safe.

**B. Inputs.** Canonical crop IDs for every calendar slot, explicit unknown/fallow/multi-episode, family mapping, host-group memberships, planning/as-of year and provenance.

**C. Exact path.** `crop_known_share=crop_count/known_crop_slots`; `crop_window_lower_bound_share=crop_count/all_calendar_slots`; `unknown_share=unknown_slots/calendar_slots`; top crop share=max known-share; family shares analogous. Shannon `H=-Σp_i ln p_i`; effective number=`exp(H)` for mutually exclusive crop/family categories only. Immediate predecessor=`Y-1`; never skip unknown. Return interval exact only if all intervening years are known and no occurrence exists; otherwise censored/unknown.

**D. Parameters.** Canonical windows include rolling 8 calendar years and full available history. No generic diversity/narrowness Force threshold.

**E. Output.** Fact descriptors, known/unknown denominators, predecessor/return intervals, diversity descriptors. No direct Force.

**F. Missing/conflict.** Unknown years remain in calendar denominator. Unmapped family/host identity is explicit. Unknown predecessor does not become last-known crop.

**G. REAL.** `REAL_CONFLICT`: sequence facts can be calculated, but source/provenance conflict in predecessor/history surfaces remains a governed issue.

**H. MODEL_TEST.** `MODEL_TEST_VALID`.

**I. Lineage.** Rotation host continuity can be reused by disease mechanisms as a precursor; it must not become a second disease vote.

**J. Verdict.** `PROVEN`.

## 11. `MEM_B_DISEASE` — `PARTIAL`

**A. Meaning.** Object-specific disease observation memory with coverage. It does not infer disease absence from missing scouting, and source stars are not incidence/severity.

**B. Inputs.** Canonical disease/pathogen, host crop, event identity/date/phase/location, observation carrier, incidence/severity where measured, method/source, spatial/phase coverage.

**C. Exact path.** Any valid positive event in a season establishes positive observation for that object/season. A true negative requires method-valid coverage. Recurrence requires ≥2 distinct calendar host seasons with valid positive evidence. Store calendar-positive share, host-positive share, covered-host-positive share and coverage with their exact denominators.

**D. Parameters.** Within-season aggregation/summary remains unresolved. No universal recency-decay formula is authorized.

**E. Output.** Positive, negative-with-coverage, unknown, recurrent-positive, modelled/proxy pressure and readiness facets.

**F. Missing/conflict.** No scouting record → UNKNOWN, not no disease. Duplicate rows do not create recurrence. Conflicting identity/method stays conflict.

**G. REAL.** `REAL_PARTIAL`.

**H. MODEL_TEST.** `MODEL_TEST_VALID`: covered positive, covered negative and no-coverage branches are exercised.

**I. Lineage.** Host continuity and disease evidence are legitimately shared evidence inside one object-specific mechanism.

**J. Verdict.** `PARTIAL`.

## 12. `MEM_B_PEST` — `PARTIAL`

**A. Meaning.** Pest identity/life-stage evidence, abundance/trap/injury and recurrence. It does not equate trap capture with field infestation or pest abundance with crop injury.

**B. Inputs.** Canonical pest, life stage, crop/phase, sampling method/unit, trap/lure, trap operability/exposure window, injury observation/attribution, spatial coverage, beneficial evidence if present.

**C. Exact path.** Trap zero is interpretable negative only when trap/lure/method is compatible and operability/exposure is proven. Direct abundance recurrence uses comparable seasons; trap-signal and injury recurrence are separate carriers. Injury remains separate from abundance and needs attribution.

**D. Parameters.** Trap-exposure normalization unresolved by method. Economic threshold is external and must bind crop×phase×life-stage×method/unit×conditions; it is not persistent memory.

**E. Output.** Abundance/trap/injury/recurrence/covered-negative/unknown/proxy facets. Beneficials are a contextual modifier/router, never arithmetic subtraction.

**F. Missing/conflict.** No coverage → UNKNOWN. Trap zero without exposure → UNKNOWN. Different life stages/units are not merged.

**G. REAL.** `REAL_PARTIAL`.

**H. MODEL_TEST.** `MODEL_TEST_VALID`.

**I. Lineage.** Abundance and injury may describe one pest-damage event; they must not become two independent penalties.

**J. Verdict.** `PARTIAL`.

## 13. `MEM_B_WEED` — `PARTIAL`

**A. Meaning.** Weed population/emergence/persistence memory, plus separately identified seedbank/perennial-propagule evidence. It does not equate emerged weeds with seedbank or treatment survival with resistance.

**B. Inputs.** Canonical weed and agronomic role, crop/phase/date, density/cover/frequency/patch-area carrier and unit, spatial coverage, seedbank method/proxy, propagule evidence, post-treatment survival observations.

**C. Exact path.** Carriers remain non-interchangeable. Recurrence needs ≥2 comparable seasons for same object/role/carrier. Negative evidence requires coverage. Seedbank is direct only when measured under a governed method; emergence-based inference stays proxy/modelled.

**D. Parameters.** Cohort derivation and seedbank-proxy production rules remain unresolved.

**E. Output.** Emerged-population memory, seedbank/propagule evidence, recurrence, covered-negative/unknown, survival evidence; resistance belongs to MEM_C.

**F. Missing/conflict.** Zero emergence does not imply zero seedbank. Missing scouting does not imply weed-free. Post-treatment survival does not equal resistance without diagnostic evidence.

**G. REAL.** `REAL_PARTIAL`.

**H. MODEL_TEST.** `MODEL_TEST_VALID`.

**I. Lineage.** Emergence and seedbank are distinct causal carriers; where emergence is used to model seedbank, lineage must stay explicit.

**J. Verdict.** `PARTIAL`.

## 14. `MEM_C_HERBICIDE_MOA_LEGACY` — `PROVEN`

**A. Meaning.** Herbicide exposure/selection memory, carryover-readiness, and independent scoped resistance evidence. It is not “field resistance”, not a carryover score and not program quality.

**B. Inputs.** Product identity, composition, AI, HRAC/MoA, application event/date/rate/geometry; weed object where relevant; exact soil/weather/candidate/source for carryover; resistance test object/method/result.

**C. Exact path.** Product→AI→MoA is one exposure lineage. Count application events, AI-season presence and MoA-season presence separately. ≥3 seasons of same MoA creates a provisional repeated-selection-pressure marker only. Carryover is candidate-specific and requires exact AI/date/rate/soil/weather/candidate/source; missing any load-bearing item → HOLD. Confirmed resistance is scoped to the exact tested weed/AI/MoA/test.

**D. Parameters.** `PARAM.MEMC.REPEATED_MOA_SEASONS@v1=3` (`PROVISIONAL_LOCAL`). Legacy HRAC crosswalk is versioned. Production AI-specific carryover models/group fallbacks/plant-back/candidate sensitivity/expiry remain unresolved.

**E. Output.** Exposure and selection-pressure descriptors, carryover readiness/HOLD, scoped resistance evidence. Repeated exposure never becomes resistance automatically.

**F. Missing/conflict.** Composition conflict prevents clean AI/MoA inference. Missing carryover variables produce HOLD, not SAFE. Resistance does not automatically cross to related AI/MoA objects.

**G. REAL.** `REAL_PARTIAL`: current package reports partial exposure memory with carryover HOLD.

**H. MODEL_TEST.** `MODEL_TEST_VALID`: selection, confirmed-resistance boundary and exact synthetic plant-back branch are exercised without production promotion.

**I. Lineage.** Product, AI and MoA are hierarchical identities of one application. Selection pressure, confirmed resistance and carryover are not the same causal process.

**J. Verdict.** `PROVEN` for persistent calculation/state logic; production carryover values may lawfully remain HOLD until external rules are bound.

## 15. `MEM_D_YIELD_PERFORMANCE` — `PARTIAL`

**A. Meaning.** Historical outcome memory: relative performance, crop-specific history, variability, observed tails, rank and uncertainty. It does not predict future yield or create a field score/Field Rating.

**B. Inputs.** Valid yield observations, canonical crop, year, farm/reference population, compatible yield basis, production regime where materially different, harvested-area/quality, exact peer observation IDs, version/hash.

**C. Exact path.**  
`YI(f,c,y)=Yield(f,c,y)/Median[Yield(eligible peers,c,y)]`; inclusive unweighted median is canonical. Peer support: n=1 SELF_ONLY/HOLD; 2–3 VERY_WEAK; 4 PROVISIONAL; ≥5 SUPPORTED. General index=`median(valid annual indices)` with equal-season weight. Crop-specific index=`median(annual indices for crop)`. `CV_RAW=sample SD(raw crop yield)/mean raw crop yield`; `CV_INDEX=sample SD(annual relative indices)/mean index`. Store observed min/max. Tukey hinges: median lower/upper half, overall median included in both halves for odd n, n≥5. Rank uses midrank and `p=(midrank-0.5)/N`; groups at p≤.2/.4/.6/.8. Bootstrap: joint calendar-year cluster, 5000, two-sided 90% percentile, deterministic hash seed. Reference separation: lower bound>1 above; upper<1 below; otherwise within. Rank-span separation uses `(p95-p05)/(N-1)` against .10/.20/.35/.50.

**D. Parameters.** Local anchors `.727/1.070`; 5000; 90%; group boundaries .20/.40/.60/.80; support n; hinge n=5; separation spans. Historical stress production classifier remains unresolved. Whether materially different production regimes require a split must be resolved where it changes peer eligibility.

**E. Output.** Multi-facet historical descriptors, not one directional score. `DRY_YEAR_DELTA` is a historical stress descriptor only when year classification is independently valid.

**F. Missing/conflict.** Invalid/zero denominator → annual index UNKNOWN. Peer regime uncertainty can HOLD the comparator rather than silently mixing incompatible systems. Small n changes maturity, not the observed fact. Field Rating is separate.

**G. REAL.** `REAL_AVAILABLE` for core historical yield/index computation in the current 21-field, 168-season data set, subject to explicit reference-set quality caveats. However, the supplied v0.2 recalculation artifact uses noncanonical uncertainty/anchor settings (95% + dynamic anchors) and is therefore not exact contract evidence.

**H. MODEL_TEST.** `MODEL_TEST_VALID`: reference-set sensitivity and rainfall-only `yearClassifier/v1` stress branch are exercised. Independent arithmetic check of MTO-07 is outside MEM_D; the MTO-06 delta definition is lawful as MODEL_TEST only, not production calibration.

**I. Lineage.** Same annual yield observation can feed MEM_D description and MEM_E causal contrast. It remains one outcome evidence atom.

**J. Verdict.** `PARTIAL`: core mathematics is clear; historical-stress production binding and some peer-regime applicability remain explicit production debt.

## 16. `MEM_E_MANAGEMENT_RESPONSE` — `PARTIAL`

**A. Meaning.** Field-specific causal response to a named intervention versus a named comparator/counterfactual. It does not infer causation from ordinary history/correlation and does not decompose a bundle without identifying design.

**B. Inputs.** Exact intervention and comparator, assignment, as-applied treatment/compliance, experimental unit and geometry, randomization/block/replication, outcome identity/quality, time order, context, estimand/effect measure, uncertainty, interference/buffer status.

**C. Exact path.** Conceptual causal contrast=`Y(A)-Y(B)`. Actual estimator is design-specific and may be difference, ratio, percent difference, dose-response, quasi-experimental contrast, etc. No valid comparator/identifying assumptions → `ASSOCIATION_ONLY` or `UNRESOLVED_CONFOUNDED`, not causal response. Yield-monitor points are subsamples, not independent replicates. Bundle comparison identifies bundle response only unless design separately identifies components.

**D. Parameters.** No universal sample-size `n`. Evidence floor belongs to each design. Buffer/interference, yield-quality, `MAID` for “no material response”, and context-similarity transfer remain unresolved/bind-by-design. `p>0.05` is not a no-material-response rule.

**E. Output.** Effect estimate + design/evidence class + applicability/uncertainty; association/declared/unresolved states; lifecycle status is separate from result state.

**F. Missing/conflict.** No comparator → no causal estimate. Assignment vs actual exposure disagreement is preserved. Uncontrolled interference can lower maturity/invalidate contrast. Local result is not automatically transferable.

**G. REAL.** `REAL_PARTIAL`: ordinary ГОСПОДАРСТВО-ПІЛОТ history contains actions/outcomes but lacks a valid causal comparator; current lawful state is `UNRESOLVED_CONFOUNDED` on all 21 fields.

**H. MODEL_TEST.** `MODEL_TEST_VALID`: MTO-07 randomized paired 4-replicate fixture gives treatment means 10.25 vs control 9.65, paired mean difference `+0.60 t/ha`; MTO-08 keeps bundle attribution bounded. These are test-plane facts only.

**I. Lineage.** Outcome observation may be shared with MEM_D, but causal response voice belongs to the identified management contrast.

**J. Verdict.** `PARTIAL`.

---

# 3. LOAD-BEARING MATHEMATICS

The list below covers formulas, conversions, classifiers, denominators, band tables and ordinal lookups that can change a persistent signal result. Contextual Force rules are included only where they expose a Gate-A boundary relevant to the persistent calculation; they are not treated as the persistent signal itself.

| Signal | Formula / classifier / rule | Status |
|---|---|---|
| CORE_A | `98 ≤ sand+silt+clay ≤ 102` PSD closure | `CANONICAL_PRODUCTION` |
| CORE_A | if exactly one PSD fraction missing: `missing=100-known1-known2` | `CANONICAL_PRODUCTION` |
| CORE_A | full deterministic USDA texture-triangle classifier | `CANONICAL_PRODUCTION` |
| CORE_A | BD texture/layer anchor lookup `PARAM.COREA.BD_ANCHORS_BY_TEXTURE@v1` | **`UNRESOLVED AS FUNCTION / DEFECTIVE`** because classes overlap |
| CORE_A | mineral-soil total porosity=`1-BD/2.65` | `METHOD_SPECIFIC` / domain-limited |
| CORE_B | `AWC_vv=θFC-θPWP` | `CANONICAL_PRODUCTION` when direct method/basis/layer compatible |
| CORE_B | `AWC_mm_layer=(θFC-θPWP)×layer_thickness_mm` | `CANONICAL_PRODUCTION` |
| CORE_B | PTF physical order `0≤θPWP≤θFC≤θS≤compatible porosity`; reject, do not clip | `CANONICAL_PRODUCTION` QC |
| CORE_B | S&R model domain OM≤8%, BD 1.0–1.8, clay≤60%, sand≤95 | `ACCEPTED_PRIOR` / domain guard |
| CORE_B | S&R coefficient set | `UNRESOLVED` (`PARAM.COREB.SR_COEFFICIENT_SET@v1`) |
| CORE_B | relative p20/p40/p60/p80 groups in same comparable metric cohort | `ACCEPTED_PRIOR`; exact separation confidence unresolved |
| PH | H₂O descriptive reaction-class table | **`DEFECTIVE REFERENCE CLASSIFIER`**: raw-precision gaps |
| PH | historical `delta=current-previous` under comparable method | `CANONICAL_PRODUCTION` descriptor; trend threshold `UNRESOLVED` |
| BASE SAT | total base saturation=`Σ compatible exchangeable bases / compatible CEC ×100` | `CANONICAL_PRODUCTION` |
| BASE SAT | ESP class table `<15`, `15–30`, `30–50`, `50–70`, `>70` | **`DEFECTIVE ACCEPTED PRIOR`**: overlapping endpoints |
| OM | no universal SOC↔SOM conversion; conversion only with explicit method/calibration factor | `CANONICAL_PRODUCTION` governance; factor otherwise `UNRESOLVED` |
| OM | pair delta=`current-previous` only when comparable | `CANONICAL_PRODUCTION` descriptor |
| OM | relative p20/p40/p60/p80 groups in same analyte/method/depth cohort | `ACCEPTED_PRIOR`; separation method unresolved |
| OM | trend requires ≥3 comparable observations + sufficient interval + change beyond repeatability | `PARTIAL / UNRESOLVED BINDING` |
| Nutrients | Bray P `<10 mg/kg` with Bray-1 applicability | `ACCEPTED_PRIOR / PROVISIONAL_LOCAL` |
| Nutrients | Olsen P `<8 mg/kg` | `ACCEPTED_PRIOR` |
| Nutrients | NH4Ac K `≤100 mg/kg` | `ACCEPTED_PRIOR / PROVISIONAL_LOCAL` |
| Nutrients | compatible NH4Ac/exchangeable Mg `≤50 mg/kg` | `ACCEPTED_PRIOR` |
| Nutrients | sulfate-S low cutoff | `UNRESOLVED` |
| Nutrients | hot-water B crop-neutral cutoff | `UNRESOLVED` |
| Nutrients | DTPA-Zn `0.00–0.50 / 0.51–0.75 / ≥0.76` | **`DEFECTIVE PROVISIONAL_REFERENCE`**: raw-precision gaps |
| Nutrients | `NOT_LOW_BY_METHOD` is neutral, never SUPPORT | `CANONICAL_PRODUCTION` semantic rule |
| Soil Analysis | no universal arithmetic; per-consumer readiness/QC state machine | `CANONICAL_PRODUCTION` |
| Relief | robust relief range=`p95-p05` | `CANONICAL_PRODUCTION` descriptor when DEM contract valid |
| Relief | TPI=`z_center-mean(z_neighborhood)`; ~90m and ~300m reference radii | `METHOD_SPECIFIC / ACCEPTED_PRIOR` |
| Relief | TWI=`ln(a/tanβ)` | formula accepted, full production method binding `UNRESOLVED` |
| Relief | slope<1% aspect-inactive processing cutoff | `ACCEPTED_PRIOR / PROVISIONAL` |
| Operability | exact usable-entry geometry vs exact machine requirement can establish operation-specific physical impossibility | `CANONICAL_PRODUCTION` direct rule |
| Operability | recurrence/trafficability categorical mapping | `UNRESOLVED` |
| Rotation | `known_share=count/known_slots`; `lower_bound=count/all_slots`; `unknown_share=unknown/all_slots` | `CANONICAL_PRODUCTION` |
| Rotation | `H=-Σp_i ln(p_i)`; effective diversity=`exp(H)` for mutually exclusive classes | `CANONICAL_PRODUCTION` descriptor |
| Rotation | predecessor=`Y-1`; no skipping unknown | `CANONICAL_PRODUCTION` |
| Rotation | return interval exact only if all intervening calendar slots are known and no occurrence is present | `CANONICAL_PRODUCTION` |
| Disease | recurrence=`≥2` distinct positive host seasons for same canonical disease | `CANONICAL_PRODUCTION` factual descriptor |
| Disease | true negative requires validated coverage; no record is UNKNOWN | `CANONICAL_PRODUCTION` |
| Disease | calendar/host/covered-host positive shares with explicit denominators | `CANONICAL_PRODUCTION` |
| Pest | trap zero valid negative only with compatible operable trap/lure/exposure/window | `CANONICAL_PRODUCTION` |
| Pest | recurrence `≥2` comparable seasons per carrier | `CANONICAL_PRODUCTION` |
| Pest | trap-exposure normalization | `UNRESOLVED METHOD-SPECIFIC` |
| Weed | recurrence `≥2` comparable seasons per weed/role/carrier | `CANONICAL_PRODUCTION` |
| Weed | emergence and seedbank remain distinct; no emergence→seedbank conversion without governed model | `CANONICAL_PRODUCTION` boundary; model `UNRESOLVED` |
| MEM_C | repeated same-MoA seasonal exposure marker `≥3 seasons` | `ACCEPTED_PRIOR / PROVISIONAL_LOCAL` |
| MEM_C | product→AI→MoA one lineage; application/AI-season/MoA-season counts separate | `CANONICAL_PRODUCTION` |
| MEM_C | candidate-specific carryover requires exact AI/date/rate/soil/weather/candidate/source; otherwise HOLD | `CANONICAL_PRODUCTION` readiness rule; AI-specific production rules `UNRESOLVED` |
| MEM_D | annual `YI=field yield / unweighted inclusive median eligible peer yield` | `CANONICAL_PRODUCTION` |
| MEM_D | peer maturity n=1 HOLD; 2–3 very weak; 4 provisional; ≥5 supported | `ACCEPTED_PRIOR / PROVISIONAL_LOCAL` |
| MEM_D | general index=`median(valid annual indices)` equal-season weight | `CANONICAL_PRODUCTION` |
| MEM_D | crop-specific index=`median(annual indices for crop)` | `CANONICAL_PRODUCTION` |
| MEM_D | sample CV=`sample SD/mean`, separately raw yield and relative index | `CANONICAL_PRODUCTION` |
| MEM_D | observed min/max literal extrema | `CANONICAL_PRODUCTION` |
| MEM_D | Tukey hinges: lower/upper half median; overall median included in both halves for odd n; n≥5 | `CANONICAL_PRODUCTION` method + accepted support floor |
| MEM_D | local anchor values `0.727 / 1.070` | `ACCEPTED_PRIOR / PROVISIONAL_LOCAL` |
| MEM_D | midrank plot position `p=(midrank-0.5)/N`; groups .20/.40/.60/.80; N≥5 for five-group display | `CANONICAL_PRODUCTION` + accepted local boundaries |
| MEM_D | joint-calendar-year cluster bootstrap; 5000; two-sided 90% percentile; deterministic hash seed | `CANONICAL_PRODUCTION` |
| MEM_D | reference separation: lower CI>1 above; upper CI<1 below; otherwise within | `CANONICAL_PRODUCTION` |
| MEM_D | normalized rank span=`(p95-p05)/(N-1)`; .10/.20/.35/.50 separation bands | `ACCEPTED_PRIOR / PROVISIONAL_LOCAL` |
| MEM_D | historical-stress production year classifier | `UNRESOLVED`; `yearClassifier/v1` is `MODEL_TEST_ONLY` |
| MEM_D | `DRY_YEAR_DELTA_TEST = median(DRY annual indices)-median(NORMAL annual indices)` in MTO-06 | `MODEL_TEST_ONLY` |
| MEM_E | conceptual effect=`Y(A)-Y(B)` | `CANONICAL CAUSAL DEFINITION` |
| MEM_E | actual difference/ratio/% estimator | `METHOD_SPECIFIC` by valid design |
| MEM_E | no universal replicate count | `CANONICAL_PRODUCTION` governance |
| MEM_E | “no material response” requires explicit MAID + precision, not p>0.05 | `CANONICAL_PRODUCTION` boundary; MAID binding `UNRESOLVED` |
| MEM_E | MTO-07 paired mean difference `+0.60 t/ha` | `MODEL_TEST_ONLY` |

---

# 4. MATHEMATICAL DEFECTS

## D1 — CORE_A bulk-density texture lookup is not a function

**Authority:** `FIELD_FACTOR_V1_SIGNAL_01_CORE_A_TEXTURE_2026-08-25.md`, §7.1; `FIELD_FACTOR_V1_METHOD_PARAMETER_REGISTRY_2026-08-25.md`, `PARAM.COREA.BD_ANCHORS_BY_TEXTURE@v1`.

Accepted rows include:

- `Sandy loams, loams` → A=1.63, R>1.80;
- `Sandy clay loams, loams, clay loams` → A=1.60, R>1.75;
- `Silts, silt loams` → I<1.30, A=1.60, R>1.75;
- `Silt loams, silty clay loams` → I<1.40, A=1.55, R>1.65;
- plus `some clay loams 35–45% clay` in another row.

The same exact USDA class therefore has more than one valid anchor set. The registry requires exact class matching but supplies no precedence rule. Different anchor choice can change the persistent BD screen and later contextual mapping.

**Defect class:** contradictory/ambiguous lookup → engineer must invent rule.  
**Gate effect:** `HOLD`.

## D2 — CORE_C_PH raw-precision holes

**Authority:** `FIELD_FACTOR_V1_SIGNAL_03_CORE_C_PH_2026-08-25.md`, §5.1 and §9.2; Method Registry `PARAM.PH.H2O_REACTION_CLASSES@v1`.

Bands are stated with one-decimal endpoints, but the contract explicitly preserves additional raw digits and does not bind a pre-classification rounding rule. Therefore a raw input like `pH(H2O)=4.45` is not `<3.5`, not `3.5–4.4`, and not `4.5–5.0`. Similar holes occur at the stated one-decimal transitions through `8.4–8.5`; the terminal `>9.0` band itself is continuous above 9.0.

**Defect class:** incomplete classifier / unsupported implicit rounding.  
**Gate effect:** `HOLD`.

## D3 — CORE_C_BASE_SATURATION ESP endpoint overlap

**Authority:** `FIELD_FACTOR_V1_METHOD_PARAMETER_REGISTRY_2026-08-25.md`, `PARAM.BS.ESP_THRESHOLDS@v1`; Signal 04 sodicity facet.

Accepted rule:

`ESP <15`; `15–30`; `30–50`; `50–70`; `>70`.

Exact `ESP=30` matches two bands; exact `ESP=50` matches two bands. The persistent descriptor changes between `ELEVATED/HIGH` and `HIGH/VERY_HIGH` at these values.

**Defect class:** overlapping thresholds.  
**Gate effect:** `HOLD`.

## D4 — CORE_C_NUTRIENT_SUPPLY DTPA-Zn raw-precision holes

**Authority:** `FIELD_FACTOR_V1_SIGNAL_06_CORE_C_NUTRIENT_SUPPLY_2026-08-25.md`, §12.1; Method Registry `PARAM.NUT.ZN_DTPA_REFERENCE_BANDS@v1`.

Accepted rule:

`0.00–0.50 LOW`; `0.51–0.75 MARGINAL`; `≥0.76 NOT_LOW_REFERENCE`.

No accepted measurement/reporting precision or rounding-before-classification rule exists. Raw `0.505 mg/kg` and `0.755 mg/kg` are legal numeric observations but fall in no band.

**Defect class:** incomplete classifier / implicit precision assumption.  
**Gate effect:** `HOLD`.

## Acceptance-evidence nonconformance — MEM_D v0.2 recalculation

**Not counted as D5 production math defect.**

**Accepted authority:** `FIELD_FACTOR_V1_SIGNAL_15_MEM_D_YIELD_PERFORMANCE_2026-08-25.md`, §16–19 and §31; Method Registry MEM_D entries.  
**Lower-authority evidence:** `FIELD_FACTOR_V1_ГОСПОДАРСТВО-ПІЛОТ_V0_2_RECALCULATION_REPORT_2026-08-25.md`, §6 and machine JSON.

Mismatch:

| Item | Accepted contract | v0.2 evidence artifact |
|---|---|---|
| bootstrap interval | 90% | 95% |
| seed | deterministic hash(method_version + reference_set_version) | `20260825` |
| anchored position | fixed provisional `.727 / 1.070` | dynamic Tukey anchors `.8185 / 1.1581` reported as reference separation anchors |

The lower-authority artifact cannot override the Signal Contract. It must not be used as proof of exact canonical MEM_D implementation without correction/relabeling.

---

# 5. UNRESOLVED PRODUCTION MATH

These are legitimate explicit debts, not automatically defects, because the contracts normally specify lawful `UNKNOWN/HOLD` behavior.

| Signal | Missing rule / binding | Lawful output now | MODEL_TEST | Blocks what? |
|---|---|---|---|---|
| CORE_B | `PARAM.COREB.SR_COEFFICIENT_SET@v1` | direct AWC if measured; PTF canonical output remains unavailable/UNKNOWN | plumbing yes, coefficients no | production PTF calibration, not whole signal |
| CORE_B | separation-confidence rule | relative rank may exist but separation confidence UNKNOWN/weak | partial | strong relative-separation claim |
| CORE_B | CEC proxy, infiltration proxy, wetness recurrence, satellite stability bindings | explicit proxy/raw evidence or UNKNOWN | partial | affected derived/context branches |
| PH | history trend threshold / repeatability | raw delta may display; trend state UNKNOWN | yes | trend state only |
| PH | crop envelope, carbonate, exchangeable-Al, substance persistence, hard-gate evidence floor, micronutrient mappings | descriptive pH only; contextual mechanism UNKNOWN/HOLD | can test plumbing | contextual production mechanisms |
| BASE SAT | cation-sum tolerance | expose raw sum + QC UNKNOWN | possible | cation-sum QC conclusion |
| BASE SAT | relative-group boundaries | no relative group | possible | relative descriptor |
| BASE SAT | carbonate/salt interference binding | relevant derivation HOLD/UNKNOWN | possible | method-sensitive derivation |
| BASE SAT | crop/soil sodium→structure, CEC-retention, K–Mg, acidity-complex mapping | persistent raw/ESP descriptors only | test priors possible | contextual mechanism production |
| OM | SOC↔SOM method/calibration factor | preserve native analyte; no conversion | yes | cross-analyte conversion |
| OM | separation-confidence and trend time/repeatability | relative point may exist; trend UNKNOWN | partial | strong relative/trend state |
| OM | water/mineralization/structure/pesticide mappings | persistent OM evidence only | plumbing possible | contextual mechanisms |
| Nutrients | S low cutoff and S freshness | `S_UNKNOWN_BY_METHOD` | can test plumbing only | S interpretation |
| Nutrients | hot-water B low cutoff | raw B / UNKNOWN | can test plumbing | B low state |
| Nutrients | Zn crop-response + generic micro applicability | reference descriptor only or UNKNOWN | yes | crop-specific contextual response |
| Soil Analysis | analyte/method-specific freshness where not bound | `FRESHNESS_UNKNOWN` for affected consumer | yes | only consumer needing freshness |
| Relief | curvature methods, full TWI method binding, depression thresholds, separation confidence, premium concordance | raw/partial terrain descriptors; affected derivative UNKNOWN | partial | advanced terrain derivatives |
| Operability | recurrence evidence floor, wet-trafficability mapping, post-rain lag categories, terrain map, relative groups, Force map, expiry, machinery context | raw/declared/recurrent evidence where directly proven; otherwise UNKNOWN | yes | calibrated operation mechanism |
| Disease | within-season summary and universal recency decay | event/season evidence + recurrence facts; no invented summary/decay | yes | compressed summary/decay only |
| Pest | trap exposure normalization by method | raw trap event; no normalized cross-method comparison | yes | cross-exposure comparator |
| Pest | production economic threshold binding | persistent observation remains; threshold mechanism UNKNOWN | yes | contextual threshold activation |
| Weed | cohort derivation and seedbank proxy | emergence/seedbank evidence separate; proxy UNKNOWN if no model | yes | modeled seedbank/cohort state |
| MEM_C | AI-specific carryover models, group fallback, exact plant-back rule, candidate sensitivity, expiry | carryover readiness/HOLD; exposure history still valid | yes with synthetic AI rule | production candidate-specific carryover |
| MEM_D | historical-stress production classifier | `HISTORICAL_STRESS_RESPONSE=UNRESOLVED`; ordinary MEM_D remains calculable | yes via `yearClassifier/v1` | production stress descriptor only |
| MEM_D | production-regime materiality/split rule where irrigated/rainfed comparability is uncertain | reference-set HOLD/quality flag for affected annual index; do not mix by guess | fixture can exercise | affected reference-set calculation |
| MEM_E | buffer/interference standard | lower maturity/HOLD where interference cannot be bounded | yes | causal claim maturity |
| MEM_E | outcome/yield quality rules | raw outcome may remain; causal estimate maturity limited | yes | causal evidence maturity |
| MEM_E | `MAID` for no-material-response | never emit NO_MATERIAL_RESPONSE from p>0.05 alone | yes | no-material-response state |
| MEM_E | context-similarity transfer | local effect stays local; external transfer UNKNOWN | yes | transfer/generalization |
| MEM_E | design-specific sample sufficiency | each design owns support rule; no universal n | valid by design | maturity for a specific design, not whole architecture |

---

# 6. REAL vs MODEL_TEST INPUT MATRIX

Current ГОСПОДАРСТВО-ПІЛОТ v0.2 census: **21 fields, 168 seasons, 2018–2025, 336 persistent signal packages, 2767.9 ha, 0 canonical field-ID bindings, 21 source-local identities**. The package reports `unrealistic_requirements=[]`. Therefore absence of current REAL evidence is not automatically a model defect.

| Signal | REAL ГОСПОДАРСТВО-ПІЛОТ truth | MODEL_TEST truth | Audit interpretation |
|---|---|---|---|
| CORE_A | `PARTIAL_DESCRIPTOR` 21/21 | direct structural fixtures exist | REAL missing direct structure is acceptable; BD lookup defect is not |
| CORE_B | `PARTIAL_PROXY_BUNDLE` 21/21 | direct AWC + modelled PTF plumbing | direct branch valid; coefficient binding still open |
| PH | `UNKNOWN_DUE_TO_UNRESOLVED_FIELD_SOIL_BINDING` 21/21 | H₂O/KCl + conflict fixtures | REAL binding gap is valid MODEL_TEST use; classifier gap remains defect |
| BASE SAT | same unresolved binding 21/21 | valid ESP=22 fixture | valid model plumbing; 30/50 boundary still defective |
| OM | same unresolved binding 21/21 | analyte-identity/no-universal-conversion fixture | valid test; production conversion/trend remains open |
| Nutrients | same unresolved binding 21/21 | method/applicability fixtures | valid test plane, but Zn band continuity defect remains |
| Soil Analysis | `CONFLICTED_EVIDENCE_READINESS` 21/21 | clean assignment + conflict branches | architecture correctly supports both planes |
| Relief | `PARTIAL_DECLARED_RELIEF_DESCRIPTOR` 21/21 | geometry conflict fixture | advanced DEM methods remain partial |
| Operability | `UNKNOWN_WITH_DECLARED_CONTEXT_HINTS` 21/21 | MTO operation/machine evidence | valid MODEL_TEST closure of missing-real branch |
| Rotation | `CALCULATED_FACT_ONLY` 21/21 | short-return/unknown-slot fixtures | calculation logic can be tested without inventing normative rotation truth |
| Disease | `PARTIAL_SOURCE_NATIVE_RECORD_MEMORY` 21/21 | covered positive/negative/no-coverage | valid MODEL_TEST |
| Pest | `PARTIAL_SOURCE_NATIVE_RECORD_MEMORY` 21/21 | trap/injury/beneficial/soil-pest branches | valid MODEL_TEST |
| Weed | `PARTIAL_SOURCE_NATIVE_RECORD_MEMORY` 21/21 | emergence/seedbank/volunteer branches | valid MODEL_TEST |
| MEM_C | `PARTIAL_EXPOSURE_MEMORY_WITH_CARRYOVER_HOLD` 21/21 | selection/resistance/synthetic plant-back | valid; synthetic plant-back is never production authority |
| MEM_D | `CALCULATED_MULTI_FACET_OUTCOME_MEMORY` 21/21 | reference-set + MODEL_TEST weather classifier | core REAL input exists; recalc artifact settings do not exactly match accepted contract |
| MEM_E | `UNRESOLVED_CONFOUNDED` 21/21 | randomized comparator + bundle fixtures | correct: REAL history stays confounded while causal plumbing is testable |

**Firewall conclusion:** REAL and MODEL_TEST are correctly separable in architecture. The four blockers above are not caused by the two-plane strategy; they are defects inside accepted production lookups/classifiers.

---

# 7. CROSS-SIGNAL / DOUBLE-COUNT FINDINGS

| Seam | Classification | Finding |
|---|---|---|
| 1. Texture ↔ Water Behaviour | `DOUBLE_COUNT_RISK` | Texture/BD/OM/CEC may all describe one resource-buffering substrate. Raw evidence and derivatives cannot stack as separate causal votes. |
| 2. OM ↔ CEC ↔ Water | `DOUBLE_COUNT_RISK` | Same substrate/retention lineage. CEC is not PAW and OM cannot independently add a second water vote if already used in the same model. |
| 3. pH ↔ nutrient interpretation | `DOUBLE_COUNT_RISK` | pH may govern method applicability/response for one element. It should not create a generic pH penalty plus a second nutrient penalty for the same mechanism. |
| 4. Base saturation ↔ Na/structure | `LEGITIMATE_SHARED_EVIDENCE` | Valid ESP plus observed structure/infiltration can support one sodicity-structure mechanism. Do not stack ESP, Na share and crusting as independent penalties when same lineage. |
| 5. Relief ↔ drainage ↔ operability | `DOUBLE_COUNT_RISK` | Terrain can explain wetness and delays. Relief proxy, wetness evidence and operability consequence need one causal voice. |
| 6. Rotation ↔ disease host continuity | `LEGITIMATE_SHARED_EVIDENCE` | Rotation is a precursor fact; disease observation is outcome/pressure evidence. They may be read together by one disease mechanism. |
| 7. Pest observation ↔ pest injury | `LEGITIMATE_SHARED_EVIDENCE` | Abundance and injury are distinct evidence types inside one pest-damage event; abundance does not substitute for injury. |
| 8. Weed emergence ↔ seedbank | `DISTINCT_CAUSAL_PROCESSES` | Above-ground emergence and soil seedbank are not interchangeable. If a seedbank model uses emergence, shared lineage must be declared. |
| 9. Product ↔ active ingredient ↔ MoA | `DOUBLE_COUNT_RISK` | Hierarchical identity of one application event. Counting product, AI and MoA as three exposures is illegal. |
| 10. Selection pressure ↔ confirmed resistance ↔ carryover | `DISTINCT_CAUSAL_PROCESSES` | Selection pressure is not resistance; carryover is candidate/soil/time chemistry. Same application can be evidence for more than one process, but not duplicate votes within one. |
| 11. MEM_D ↔ MEM_E shared yield outcome | `DOUBLE_COUNT_RISK` | One yield observation may be reused, but MEM_D historical description cannot add a second causal response vote beside MEM_E contrast. |
| 12. Weather class ↔ historical yield descriptor | `DOUBLE_COUNT_RISK` | Weather classifier must be independent of outcome; otherwise circular. MODEL_TEST `yearClassifier/v1` is rainfall-only, so the test avoids outcome circularity. Stress-conditioned descriptor must not stack automatically with the same base annual index. |
| Additional: Field Rating ↔ MEM_D | `DOUBLE_COUNT_RISK` / independence not established | Field Rating is a separate product construct and cannot repair, seed, rank or become Signal 17 for Field Factor. |

---

# 8. TOP 10 IMPLEMENTATION TRAPS

1. **Choosing a CORE_A BD row by code order.** That would silently invent precedence for overlapping `loam`/`silt loam` groups. Authority: Signal 01 §7.1 + `PARAM.COREA.BD_ANCHORS_BY_TEXTURE@v1`.
2. **Rounding pH because the UI displays one decimal.** UI precision is not a canonical pre-classification transform. Raw must be preserved; the accepted H₂O classifier needs explicit continuous semantics first. Authority: Signal 03 §5.1, §9.2.
3. **Treating source `Na%` as ESP or resolving ESP=30/50 ad hoc.** ESP needs a valid denominator/method; endpoint semantics are currently defective. Authority: Signal 04 + `PARAM.BS.ESP_THRESHOLDS@v1`.
4. **Guessing Zn rounding or treating `NOT_LOW_BY_METHOD` as positive support.** The DTPA-Zn lookup has a continuity defect; `NOT_LOW` is neutral. Authority: Signal 06 + `PARAM.NUT.ZN_DTPA_REFERENCE_BANDS@v1` + `NOT_LOW_SEMANTICS`.
5. **Running Saxton–Rawls from remembered/legacy coefficients or clipping out-of-domain OM to 8%.** The coefficient set is unresolved; out-of-domain means reject canonical PTF, not mutate the input. Authority: Signal 02 §5.2–5.3.
6. **Averaging conflicting soil sources or giving `CORE_C_SOIL_ANALYSIS` agronomic Force.** Conflict is a first-class readiness state, not a value to average; Soil Analysis is evidence governance only. Authority: Signal 07.
7. **Turning missing scouting, zero rows or source stars into biological absence/severity.** Disease/pest/weed negative evidence requires coverage; stars are provenance, not incidence/severity. Authority: Signals 11–13.
8. **Triple-counting herbicide product→AI→MoA, converting repeated MoA exposure into resistance, or converting source “carryover high” into automatic BLOCK.** Authority: Signal 14 + lineage registry.
9. **Stacking substrate and terrain derivatives as multiple votes.** Texture/OM/CEC/water and relief/wetness/operability are explicit shared-lineage families. Authority: Shared Lineage / Double-Counting Registry.
10. **Implementing MEM_D from the current v0.2 recalculation artifact, or MEM_E from correlation/p-value shortcuts.** MEM_D contract is 90%/hash-seed/fixed local anchors, not the artifact's 95%/fixed-date/dynamic anchors. MEM_E requires an identified comparator/design; `p>0.05` does not prove no material response and bundle response does not identify components. Authority: Signals 15–16.

---

# 9. OWNER DECISION

## Required correction before Gate A closure

The minimum bounded correction is not a redesign of Field Factor. It is to make four already-accepted classifiers/lookups deterministic without changing their intended agronomic meaning:

- bind a one-to-one exact USDA-class mapping (or explicit precedence/domain discriminator) for `PARAM.COREA.BD_ANCHORS_BY_TEXTURE@v1`;
- define continuous pH(H₂O) interval semantics or a governed pre-classification precision rule for `PARAM.PH.H2O_REACTION_CLASSES@v1`;
- define non-overlapping ESP endpoint semantics for `PARAM.BS.ESP_THRESHOLDS@v1`;
- make `PARAM.NUT.ZN_DTPA_REFERENCE_BANDS@v1` continuous for legal raw precision, or bind a governed analytical reporting/rounding rule before classification.

Separately, regenerate/relabel ГОСПОДАРСТВО-ПІЛОТ v0.2 MEM_D recalculation evidence so it follows the accepted 90%/hash-seed/fixed-anchor contract before using that artifact as exact acceptance proof.

> `Gate A must HOLD until: CORE_A bulk-density anchor mapping is made one-to-one for every exact USDA class; CORE_C_PH reaction-class boundary/rounding semantics are continuous and deterministic for raw-precision pH; CORE_C_BASE_SATURATION ESP endpoint semantics are non-overlapping; and CORE_C_NUTRIENT_SUPPLY DTPA-Zn bands are continuous or a governed measurement-precision/rounding rule is explicitly bound.`
