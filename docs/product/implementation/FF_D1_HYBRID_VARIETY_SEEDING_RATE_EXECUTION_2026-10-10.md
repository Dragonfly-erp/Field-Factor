> **SUPERSEDED · історичне · 28.10.2026.** Позначка «чинний brief» нижче — стан 10.10. Єдина точка входу D1 —
> [`d1-method/README.md`](d1-method/README.md); рішення — DEC-049, DEC-050, DEC-052 у журналі рішень. Файл лишається як запис; зміст не оновлюється.

> **ЧИННИЙ BRIEF D1.** Метод і межі тут лишаються в силі. Поточний
> стан, присуди, покриття на справжніх даних і відкриті питання —
> `FF_D1_CURRENT_HEAD_ACCEPTANCE_2026-10-11.md`. Останні чинні
> рішення Власника — коментарі PR #70 `6107716158`, `6107739364`
> та переказане уточнення §5 у `6108302230`.

# FIELDFACTOR · D1 · HYBRID / VARIETY + SEEDING RATE
## Bounded product implementation · Owner decision 2026-10-10

Status: OWNER DIRECTION CONFIRMED / TECHNICAL EXECUTION BRIEF / NOT A NEW LOCKED CONTRACT.
Target repo: Dragonfly-erp/Field-Factor.
Scope: ONLY direction 1 (current key hybrid); minimal label/ownership synchronization with sowing and rotation. No other direction calculation.
Execution: Claude Code, ONE bounded existing work branch / PR, NO MERGE.
Evidence seeds: companion FF_D1_GLOBAL_EVIDENCE_SEEDS_2026-10-10.md.
This task does NOT supersede any existing LOCKED semantic, evidence, Y4, P2, money, price, or privacy contract.

# 0. USER'S INTENT — implementation, not a new research-only review

FieldFactor is a reusable farm decision system. АгроІнвест is the first real validation dataset, NOT the geographic authority for the science.
The product must work on another farm, in another country, under different climate/soils/operations, using the same versioned global evidence library + that farm's actual inputs. Scientific discovery is a development-time process; running a field calculation MUST NOT depend on a live internet query or an arbitrary Ukrainian regional benchmark.

Client-facing result PER field × crop × completed season:
A. ORIENTATIVE HISTORICAL RED MINUS: possible contribution of recorded hybrid/variety choice and/or established seeding-rate practice to THAT season's existing Y4 physical shortfall; delta t/ha and UAH/ha, with evidence class and uncertainty.
B. CONDITIONAL FORWARD GREEN PLUS: plausible next-season gross added crop revenue from an improved choice under explicitly comparable scenario conditions; delta t/ha and UAH/ha, with evidence class and uncertainty.

Not net profit. Do not subtract seed/material costs. No prescription rate, no exact hybrid recommendation, no rate solver, no zones, no ROI. Keep A and B separate and do not add them to one another.
An unknown value must NOT silently be displayed as 0. An evaluated no-material-effect can be a true 0 if a credible comparison supports it.

# 1. OWNER-AGREED ROLE REPARTITION — exactly nine nodes

Keep existing stable keys, stable node order and approved nine-petal geometry:
- hybrid => rename display label to «Гібрид / сорт і норма висіву»: genetic fit / variety choice, recorded rate and genotype × density interaction.
- sowing => «Сівба та строки»: sowing date and weather/thermal/moisture window; do not carry seed-rate effect in its money ownership.
- rotation => «Ротація та вибір культури»: predecessor, crop sequencing, same-field crop suitability and cross-crop choice.
- other SIX directions untouched.

First implementation calculates ONLY hybrid. For sowing/rotation, do the minimum necessary naming, child ownership and non-duplication wiring; DO NOT implement their calculations or introduce new monetary claims. Existing canonical action IDs and physical source records survive; never migrate/delete them by renaming a UI label. Where current sowing outputs a recorded seeding-rate fact, it may remain as non-monetary historical evidence, but ONLY hybrid owns the new seed-rate effect. Crop choice stays visible as contextual data in hybrid if needed but only rotation will eventually own that calculation. Do not turn the geometry redesign into the task.

User confirmed option A: UNKNOWN recorded hybrid/variety identity => NO genotype-effect calculation or fabricated named-genotype attribution. KNOWN identity => ATTEMPT evaluation using local contrasts and compatible global science; when trait/vintage information is absent, do not invent attributes for that named genotype. A crop/condition-class general genetic-opportunity prior, if justified, may be separately shown as LOW exploratory scenario, NEVER as a measured defect of that exact hybrid. Seed-rate component has its own availability rules.

# 2. STARTING AUTHORITY AND CURRENT CODE

Read first:
- CLAUDE.md;
- docs/product/FIELDFACTOR_DECISION_SYSTEM_STATE.md;
- docs/product/FIELDFACTOR_OWNER_DECISION_LOG.md;
- docs/product/FIELDFACTOR_OWNER_CORE_INTENT_2026-10-06.md;
- docs/product/FIELDFACTOR_YIELD_REFERENCE_VALIDATION_PROGRAM_V1.md §9;
- docs/FIELDFACTOR_MONEY_ATTRIBUTION_CONTRACT_V1_0.md;
- docs/FIELDFACTOR_EVIDENCE_DATA_STATE_CONTRACT_V1_0.md;
- docs/product/FIELDFACTOR_SCREEN03_AUDITED_HANDOFF_2026-10-08.md;
- app/core/напрями/__init__.py, оцінювачі.py (current hybrid evaluator), кількісно.py, екран_03.py, гроші.py, ціни.py;
- app/web/звіт-03.js and tests/check_screen03_*;
- active PR #61, #64, #65, #66, #69 and issue #55 ONLY to identify dependencies/overlap; do NOT cherry-pick or merge their unapproved work.

At task creation, origin/main was a22d2f1165156d1d1ad990703a49f3a15423bd97; re-verify actual origin/main on execution. The PR #61 / #66 / #69 branches were OPEN, unmerged; do not assume their payload fields already exist in main. This handoff branch starts on that exact main.

Current hybrid evaluator reports own-field same-crop yield versus other years, names the hybrid if recorded, and generally blocks hybrid deltaY because it has neither a cultivar trait catalog nor an experimental comparison. Fix the absent evaluation path rather than inventing another Yield Gap, money engine or field mapping.

# 3. CANONICAL Y4 ANCHOR — NO ALTERNATIVE GAP

For a valid completed field × SAME crop × season, take these numbers AS-IS from the accepted Y4 seam:
Y_actual_t_ha, Y_ref_t_ha, signed_deviation_t_ha = Y_actual − Y_ref,
shortfall_t_ha = max(Y_ref − Y_actual, 0), outperformance_t_ha = max(Y_actual − Y_ref, 0).
No new reference, no country target, no automatic P80/P90 and no reinterpretation of “normal-weather” or water-unlimited counterfactual as Y4. Keep the accepted status and price-eligibility checks.

A single D1 DIAGNOSTIC historical candidate must satisfy:
hist_candidate_t_ha = min(valid_Y4_shortfall_t_ha, max(0, estimated_effect_of_recorded_choice_t_ha)).
This is a candidate EXPLANATION WITHIN the Y4 envelope, not a P2 booking and NOT a change to P2 UNATTRIBUTED. If Y4 is unavailable, the source-backed agronomic contrast may remain visible as an exploratory physical comparison, but historical Y4-envelope money is null/not established. If outperformance, do not show negative lost revenue. If credible evidence establishes no material penalty, diagnostic value can be 0 with a NO_MATERIAL_EFFECT_ESTABLISHED status.

Future scenario = change in expected yield from an explicitly defined current-choice baseline to one plausible improved alternative (same crop, compatible future weather/environment scenario), not the Y4 historical shortfall and not guaranteed recovery. No automatic historical-gap cap on the distinct future action effect. Do not call a next-season scenario a measured historical cause.

Historical strict amount remains EXCLUSIVELY existing canonical P2. Preserve P2 original arithmetic unchanged; if a D1 estimate is merely transferred/local association, label “орієнтовний діагностичний внесок” and do NOT book it as STRICT_HISTORICAL_ATTRIBUTION. If an existing strict booking overlaps D1, show both semantic roles but do not add as separate historical loss.

# 4. GLOBAL EVIDENCE LIBRARY — WORLD DATA, NOT LOCATION PRESETS

Build ONE versioned, local/offline scientific registry for this and future directions, e.g. app/core/напрями/params/global_crop_response_evidence_v1.json with a validator. Reuse any equivalent existing evidence authority if repo already has one; NO second authoritative registry. Data ownership: global research facts and transferable contrasts are shared, farm source data remain private; no AgroiInvest ID, field code, region-specific override, or planted hybrid name hardcoded into world method.

Each evidence row has at minimum:
- stable evidence_id, model_version, crop scientific/common name, variety/hybrid vs seeding-rate subtype;
- source authors/year/DOI/URL, publication type, number of studies/sites/countries/observations, trial/control design and comparator;
- measured effect as ratio or absolute delta, exact denominator and orientation; whether “+p%” is relative to control yield, treated yield, target density, years of breeding (the latter is NEVER direct hybrid swap effect);
- optional low/central/high with statistical meaning: CI vs observed treatment range vs exploratory model sensitivity (never mislabel a CI as field outcome probability);
- trial input regimes (rainfed/irrigated, rainfall/aridity/water-stress, soils, N, planting density vs actual emerged stands, row spacing, maturity/stress window, measurement unit and standard grain moisture if given);
- transfer applicability and EXCLUSION gates; source limitations/sampling biases;
- research role: ELIGIBLE_EXECUTABLE_CONTRAST or CONTEXT_ONLY / NOT_DIRECTLY_TRANSFERABLE, with documented reviewer rationale; status and date of last verification.

Prioritize multi-country/meta-analyses and multi-environment studies. A national or regional single-condition result cannot be an all-farms global default. Country in source metadata may remain as provenance, but runtime eligibility must use *agronomic context* rather than “farm is in Ukraine/Polissia”. No network access required at runtime.

Never turn a genetic trend (e.g. percent gain PER YEAR of breeding era), cultivar mixture response, across-farm maximum, or stress-vs-irrigated response into “replace this particular hybrid and get +p%” without an actual matching contrast. No single universal 3/4/5% default for every crop. The world library may use transparent broad, low-confidence preliminary distributions only when source contrasts and intended treatment mapping genuinely support them. If no defensible comparable effect, return named uncertainty rather than manufacturing a number.

IMPORTANT: library must contain both science-only CONTEXT rows and actually usable numerical comparison rows; validation shall reject an executable record missing comparator direction, percentage denominator, crop/environment gates or traceable source. Where a source offers only aggregate treatment groups, do not quietly pretend it supplies a calibrated response to an arbitrary rate difference. See companion evidence seeds document.

# 5. LOCAL FIRST → GLOBAL FALLBACK (no artificial hard blockers)

For each eligible completed field × crop × season:
1. Read EXACT field identity, accepted Y4 result, season/area, farm price for SAME crop, actual documented variety/hybrid identity, recorded sowing rate with native unit/source/temporal status, soil properties, water/rainfed and actual-year weather, predecessor, fertilization and operations.
2. Inventory coverage. Distinguish HYBRID_ID_KNOWN vs absent; SOWN_SEEDS_PER_HA vs kg/ha vs final emerged plants/ha vs unconvertible units; don’t coerce seeding rate to plant stand. Seed amount and emerged population are not interchangeable without independently supported emergence assumptions.
3. Compare locally using same crop × same/analog season × comparable texture, moisture/water supply, fertility, operations. Use a field-left-out/non-leaky design, and distinguish true hybrid-level variation from same crop in different weather years. The same observations used to form Y4 are not independent corroboration if reused for D1. Report n/pair count/support and confounders. An incidental two-field comparison is NOT HIGH.
4. If credible controlled local contrasts with adequate independent support exist, they may be HIGH (or MEDIUM after checking). Otherwise retain observational association with appropriately lower evidence strength.
5. If local magnitude cannot be resolved, attempt verified global-library comparisons conditioned by crop × rainfed/water stress × available agronomic context. If a named hybrid is known but lacks characteristics, keep that fact; a general hybrid-choice prior, if supported, must stay an exploratory opportunity, not proof of defect in the recorded hybrid.
6. Choose the strongest *applicable* comparison, not always the biggest number; retain alternatives and why not chosen. If local evidence and global evidence disagree, expose conflict and do not silently average incompatible denominators.
7. Never infer missing genotype ID, FAO group, germination, final stands or cultivar traits from crop name.
8. If no credible numeric contrast, still return complete diagnosis with explicit missing WHY, not false zero.

For RAINFED do not use irrigated environment coefficient unless source specifically supports transfer with explicit added uncertainty. For any environmental class derived from weather, show actual source and algorithm; don't invent universal drought cutoffs. For crop-specific units use the established crop/moisture basis and avoid translating seeds/ha to kg/ha without thousand-seed mass/germination purity info.

# 6. ONE FORMULA WITH EXPLICIT PERCENTAGE DENOMINATOR

Core idea: map the source comparator to a ratio R = expected yield under candidate alternative / expected yield under recorded variant, in a truly comparable environment. Then:
deltaY_t_ha = Y_actual_t_ha × (R − 1), for a source transfer where that baseline equivalence is defensible.
Example ONLY (not actual farm values): actual 6 t/ha, Y4 8 t/ha, paper +3% alternative versus its CONTROL; recorded practice maps to CONTROL => R=1.03; diagnostic historical candidate min(2, 6 × 0.03)=0.18 t/ha. At hypothetical SAME CROP farm price 7500 UAH/t, diagnostic historical orientation = 1350 UAH/ha. If the recorded practice corresponds to published TREATMENT rather than control, reverse/invert the comparator correctly, do not apply +3% in the wrong direction.

If literature gives absolute kg/ha against a trial baseline, a response CURVE or a relative figure against treated yield, convert at the original denominator/orientation first; where baseline exchangeability is not defensible do not silently scale. Crop-specific method MUST preserve study denominator and matched applied baseline.
Do NOT calculate “3% of yield gap” unless 3% is documented specifically as fraction of the gap; percentage of yield and fraction of Y4 gap are different. Report percentage explained = bounded_candidate / Y4_shortfall only AFTER physical delta is calculated. If Y4_gap==0, do not divide; define appropriate no-shortfall state.

For prospective scenarios use scenario baseline and crop price separately. Low/central/high always carry type (trial CI, effect heterogeneity, exploratory sensitivity) and cannot be sold as certain min/max. Price missing => t/ha available, UAH null with reason. Price only from canonical farm-scoped crop-price authority; no world market auto-fetch, no maize fallback, no second price list.

# 7. TWO COMPONENTS, ONE DIRECTION, NO DUPLICATE CLAIM

D1 internal components:
G — genotype / variety choice, only when named; effect uses comparable genotype contrast; never a crop-switch claim.
R — recorded seed rate / stand density adjustment, only when comparable unit and agronomic treatment contrast can be reconstructed; not date/weather-window effect.
G × R interaction can matter. Do not sum independent-looking G + R effects if the global/local evidence does not identify non-overlapping increment. Show separate candidate components with a single explicitly selected direction-level scenario (selection order: valid evidence and applicability first, then robustness of effect, then declared preference; NEVER simply MAX monetary number). If a valid paired joint genotype-density model exists, it can estimate their JOINT effect once.

Direction-level A/B totals should be explicit SELECTED MODEL ORIENTATION, not sum of incompatible alternative scenarios. Preserve overlap IDs, evidence strength, model version and reference basis. For any whole-field nine-direction summary, D1 does not create a new farm total: use accepted Y4 historical total + strict P2 and UNATTRIBUTED; future portfolio must later reconcile overlapping opportunity scenarios instead of Σ 9 peaks.

No double money with rotation (crop choice), sowing (date), water (drought damage) and nutrition (N response). Hybrid stress tolerance is *adaptation to water risk*, not an additional rainless-season historical water loss. Shared stress mechanisms get explicit overlap markers, not new copies of one effect.

# 8. RUNTIME OUTPUT AND CLIENT VIEW (existing Screen 03 only)

Within existing field-season payload for direction key hybrid, expose documented component details and one top-line historical diagnostic candidate + one top-line future gross opportunity. Keep existing fields compatible where possible. Do not erase existing observations or claims.

Minimum additional typed keys (adapt to repo conventions, avoid a parallel numeric engine):
- components.gene: known_id, local_match, transfer_match, status, reason;
- components.rate: recorded_value, recorded_unit, actual_plant_population_status, local_match, transfer_match, status, reason;
- historical_diagnostic: status, effect_t_ha, conditional_uah_per_ha, Y4_shortfall_t_ha, reference_version, model_id, provenance, origin, strength, why_not, NOT_P2_BOOKING=true;
- future_opportunity: status, conditional_delta_y_t_ha, gross_uah_per_ha, low/central/high (if valid), scenario_baseline, horizon, model_id, provenance, origin, strength, overlaps, why_not;
- overlap/effect_claim IDs, evidence_version, calculation_date and source snapshot.

Show TWO primary numbers in the current Screen 03 detail: “Орієнтовний історичний недобір” (red) and “Умовний валовий потенціал” (green), with UAH/ha prominently, t/ha secondarily; display null with named reason, and preserve legit zero status. Historical strict/P2 stays separately labeled.
No crop/seed-rate dosage wizard, rate recommendation card, third money source, new dashboard, mobile redesign, refactor of nine-petal chart, re-ordering, or new screen. User-visible wording in Ukrainian; no internal API field labels or raw English in client. Check both field list collapsed and expanded.

# 9. IMPLEMENTATION PLAN AND ACCEPTANCE (one bounded PR)

Phase I — RECON:
- Verify exact main, branch head, git status, no local dirty/untracked conflict, existing PR overlap. Protect Windows C:\WORK D\FieldFactor\робота and prices; safe backup before any risky action. NO reset --hard, clean, force push, data upload.
- Inventory actual populated hybrid labels and seed-rate units by crop, field-season counts, weather/soil context, source quality, accepted Y4 coverage, crop prices. Publish AGGREGATE counts/masked fields only, not raw farm IDs.
- Verify literature source numbers/orientations against the linked paper, put traceable compact registry into code. Record what can ACTUALLY compute numerically vs only contextual. If there is an unresolved LOCKED contract conflict, STOP and return the exact conflict — do not secretly amend one.

Phase II — CODE:
- Implement pure shared numeric adapter, source registry + schema validation, local comparator and science fallback with typed missing states.
- Integrate without changing Y4, P2, same-crop price authority, canonical IDs, other evaluators' numeric formulas.
- Minimal label/ownership sync across three directions; one bounded Screen03 presentation in existing selected-direction detail.
- Avoid introducing a new global variable name that mismatches JS/Backend direction key.
- Add real unit tests (Python) and existing JS client behavioral guard extensions.

Phase III — REQUIRED TEST MATRIX:
01 Y4 immutable: actual/ref/gap/status on all eligible deep cases byte- or number-identical BEFORE vs AFTER, signed outperformance not loss; P2 strict+unattributed identity unchanged on all.
02 Unknown named hybrid -> null genotype effect; documented seed rate may still be evaluated on its own.
03 Known hybrid + controlled local comparison -> correctly transformed t/ha and confidence; unrelated high-yield peer no causal high.
04 Known hybrid with no local contrast -> appropriate matched global exploratory scenario and provenance if available, never fake known traits.
05 Paper +3% CONTROL vs TREATMENT, orientation reversal, reported treated vs control denominator, raw absolute kg/ha, mismatched baselines and correct Y4 share.
06 Source paper 11.2% at +57.8% density DOES NOT auto-apply to an arbitrary +2% density change; no pooled percent without mapped contrast.
07 Seeds/ha ≠ plants/ha; unknown germination never silently 100%; other units unknown; no fabricated optimal target.
08 No-price preserves physical ΔY, money null; correct-crop versioned price; no fallback price.
09 Missing Y4 / zero Y4 / outperformance / duplicate peers / one field / different farm/season/soil/water / no matching study.
10 Strong local vs low transferred provenance not confused; local observational 2-field contrast NOT HIGH.
11 Genotype×rate interaction and water/rotation/sowing overlap never summed twice; no crossing historical/forward streams.
12 Other eight directions' amounts unchanged; display labels synchronized; nine nodes geometry/order unchanged.
13 Multi-farm synthetic fixtures: swap farm, crop, climate & irrigation input; same model chooses by actual context, no Ukrainian place string/country preset or manual config.
14 Privacy guard for all changed tracked files and reports.
15 Existing relevant Python/JS regression suite, source-required real-data validation and real Windows BAT/browser smoke when available; honest PASS/FAIL/NOT_RUN. Explicitly run independently on actual loaded farm data, not only synthetic Python.
16 Confirm actual real field-season computed row(s) when evidence and inputs support. If NONE, report exact denominator of ineligible cases and reason distribution; do NOT announce numerical closure.

Expected executor receipt:
- exact origin/main SHA, working branch, HEAD SHA, changed filenames and PR URL;
- actual source-backed library rows: runnable vs context-only and precise effect orientation/DOI;
- before/after coverage table for named hybrid, seed rate, historical diagnostic and prospective gross by crop/season; masked sample real cases including Y4, source, equation, red/green UAH/ha;
- test counts, privacy, Windows BAT/UI status and any genuine blocker;
- all known limitation/overlap warnings visible; NO MERGE.

# 10. STOP RULE AND SUCCESS DEFINITION

Implementation should produce real usable field numbers where inputs and evidence qualify. Do not stop just because an ideal replicated local causal study is absent: a defensible globally transferred estimate can carry provisional/LOW numeric guidance when the contrast really matches. Conversely, a study of a completely different treatment is not permission to invent a specific penalty. A product that displays 0 instead of unknown has FAILED. A product that adds overlapping red/gross scenarios into total has FAILED. A product that changes Y4 to fit directional numbers has FAILED.

Perform one bounded repair of actual test issues; for an unresolved scientific contradiction, private data risk, or serious Y4/P2 gate conflict, STOP, post exact minimal finding for Owner, do not expand to nine directions or Planning. No self-merge.
