> **ЧИННИЙ ПЕРЕЛІК ДОСЛІДЖЕНИХ ДЖЕРЕЛ.** Самі джерела актуальні;
> їхній стан у реєстрі міг змінитись. Авторитет один —
> `app/core/напрями/params/global_crop_response_evidence_v1.json`,
> а поточне покриття — `FF_D1_CURRENT_HEAD_ACCEPTANCE_2026-10-11.md`.

# FieldFactor D1 — GLOBAL EVIDENCE LIBRARY · Verified research intake seeds
2026-10-10 · TECHNICAL RESEARCH INPUT / NOT OWNER-LOCKED COEFFICIENTS

Purpose: guide Claude Code to curate a worldwide/multi-environment evidence registry for GENOTYPE and SEEDING DENSITY effects, instead of doing an internet search per Ukrainian farm field. These are *verified source descriptions and candidate inputs*, not an automatic 3%, 5%, 11.2%, or any other ready-made field response coefficient.

Source values below are transcribed/rechecked from publishers/abstracts on 2026-10-10, but executor MUST confirm exact intervention, baseline, effect denominator, environment and confidence interval before marking any record EXECUTABLE. Do not copy copyrighted tables or papers into Git. Keep short facts, attribution, URLs and extracted parameters only.

## A. Evidence families — prioritized multi-site / multinational / synthesis

### E1 · Maize plant population on RAINFED fields · worldwide, systematic review
Stephanus J. Haarhoff & Pieter A. Swanepoel. Plant Population and Maize Grain Yield: A Global Systematic Review of Rainfed Trials. Crop Science, 2018. DOI: https://doi.org/10.2135/cropsci2018.01.0003
- 64 peer-reviewed studies; 13 countries; 127 trial locations; 5 continents; rainfed, no irrigation before/during season; yield harmonized to 15.5% grain moisture.
- Yield response depends on rainfall class, N, tillage, plant population and row spacing. Mean regional optima are not universal farm prescriptions; extremely dry settings showed no clear density–yield trend.
- Important sampling bias: sites dominated by North America; very few extremely arid trials and fewer in Africa/Europe/South Hemisphere.
- SEED ROLE: executable candidate ONLY if comparator-specific published coefficients/paired trial observations and rainfall/management gates can be recovered faithfully; otherwise strong CONTEXT_ONLY evidence. DO NOT paste aggregate “90–120 thousand plants/ha” as a single global optimum, and DO NOT map a seed count to final stand without a supported emergence fraction.

### E2 · Density treatment contrast in maize · global meta-analysis
Hui Shao et al. How does increasing planting density regulate biomass production, allocation, and remobilization of maize temporally and spatial: A global meta-analysis. Field Crops Research 315 (2024), 109430. DOI: https://doi.org/10.1016/j.fcr.2024.109430
- 253 peer-reviewed studies, 2363 observations.
- Pooled evidence: mean planting-density increase of 57.8% accompanied a mean maize grain-yield gain of 11.2% relative to the lower-density comparison; effect modified by genotype architecture, N, water/management.
- That is NOT “any farm with a wrong seeding rate loses 11.2%”. It is NOT a 1:1 transfer to +3,000 seeds/ha or 3% of the existing Y4 gap.
- SEED ROLE: source-level contrast / class-level exploratory prior, with EXPLICIT LOWER-density reference and site heterogeneity; do not activate for arbitrary initial rate or unspecified crop water class. If using meta central effect under matched binary low/high comparison, keep percent denominator and *source density change* attached.

### E3 · Soybean seeding-rate response · diverse multi-location field trials
Gaspar et al. Defining optimal soybean seeding rates and associated risk across North America. Agronomy Journal 112 (2020): 2103–2114. DOI: https://doi.org/10.1002/agj2.20203
- 211 field studies, ~21,000 observations, 2007–2017. Stratifies soil × climate clusters and low/medium/high yield environments, shows that optimal rates and downside risks vary.
- Geographical collection is North American, not universal-worldwide, but is multi-environment; it may provide a transferable *conditioned* model after tested climate/soil matching, not a Ukraine/North-America location preset.
- SEED ROLE: candidate crop-specific response shape / soil-climate matched transfer, conditioned on exact study seeding-rate units and comparator treatment. No blanket soybean p% and no compulsory conversion into final stands.

### E4 · Winter wheat stand density · field studies + literature synthesis
Winter Wheat Yield Response to Plant Density as a Function of Yield Environment and Tillering Potential: A Review and Field Studies. Frontiers in Plant Science (2020). DOI: https://doi.org/10.3389/fpls.2020.00054
- Cross-study literature synthesis and field studies; role of yield environment and genotype tillering potential; study requires final established plant density, not simply seed bag weight.
- Not a universal seed-rate-vs-yield coefficient across all climates or wheat cultivars. It is especially relevant to guarding against transferring a stand optimum to a farm's recorded seed count.
- SEED ROLE: conditioned wheat evidence, potentially EXECUTABLE if raw contrasts/curve and crop/tillering/stand metadata exist. Otherwise CONTEXT_ONLY.

### E5 · Maize genetic progress in multi-environment cohorts — NOT a named hybrid switch
Genetic gains in early maturing maize hybrids developed by CIMMYT in Southern Africa during 2000–2018. Frontiers in Plant Science (2023). DOI: https://doi.org/10.3389/fpls.2023.1321308
- Multi-environment tests under optimal, low-N, managed-drought and random-stress conditions; relative annual genetic gains differed by stress environment (~1.78%, 2.21%, 2.13% and 1.64% per breeding/testing year respectively).
- Those are ERA TREND coefficients, not a measured benefit from replacing this farm's named current hybrid with another unnamed hybrid. Benchmark checks were older genetic material; historical contrast is not directly transferable to arbitrary modern hybrid choices.
- SEED ROLE: evidence that genetic performance differs by environment and stress; not runtime “+2% hybrid” coefficient. To activate, require named variant/group comparators and recorded trait/vintage mapping.

### E6 · Maize genotype × environment — five countries, 34 environments
Genotype × environment interaction and grain yield stability of quality protein maize hybrids under stress and non-stress environments. Cogent Food & Agriculture (2024). DOI: https://doi.org/10.1080/23311932.2024.2324537
- 45 hybrid entries evaluated over 34 environments spanning Ethiopia, Zimbabwe, Zambia, Mozambique and Malawi, with optimal, drought, random-stress and low-N environments.
- Relevant genotype ranks can change with stress type; supports crop × environment × genotype modeling.
- SEED ROLE: comparator-specific genetic effects ONLY when the same verified cultivar/variant mapping and comparable environment are actually present; otherwise qualitative G×E context. Country must not decide a matching rule.

### E7 · Newer vs older maize genetic cohorts, irrigated and rainfed
Modern maize hybrids have improved tolerance to drought stress and increased yield potential. Agronomy Journal (2026). DOI: https://doi.org/10.1002/agj2.70294
- Experimental comparison of breeding eras across water treatments; ~0.85%/year relative genetic gain in that study, and strong older/newer yield difference.
- Important: measured BREEDING-ERA effect, not an arbitrary individual hybrid switch; percent-per-year requires actual release years and cohorts.
- SEED ROLE: context/validation of genotype × water response; no default annual multiplier for an unknown hybrid age.

### E8 · Winter oilseed rape density response — synthesized but regionally restricted
A synthesis-analysis of winter oilseed rape yield response to planting density under intensive cropping system in Yangtze River Basin. Agronomy Journal (2022/2023). DOI: https://doi.org/10.1002/agj2.21260
- Reported non-linear/quadratic response, with compensation at elevated populations; environment, N and sowing date matter.
- SEED ROLE: context/possible narrow-zone conditional prior ONLY when agronomic transferability demonstrable. NOT worldwide global rate and NOT a required numerical model for all oilseed rape environments.

## B. CRITICAL SOURCE TRANSLATION RULES — scientific traps to test

1. WORLD library means pooled data + semantic agronomic metadata, NOT a single fixed country or region. A country can appear in source provenance; field matching uses variables such as crop, actual seasonal water stress, N, soil class, crop maturity and sowing-rate unit.
2. A source reporting 11.2% higher yield between two density treatments does not give an 11.2% penalty for a recorded farm density unless the recorded practice can be mapped to the poorer treatment and the alternative to the better under comparable environment.
3. Breeding-era yield gain per year is not a genetic penalty of any named commercial hybrid. Cultivar-mix gain is not single-cultivar substitution. Irrigated–rainfed yield difference is not the yield response to switching hybrids.
4. A source trial yield of 7 t/ha and farm yield of 6 t/ha is not a 1 t/ha genetical loss. If a ratio is transferable, apply the defined treatment/control R to an equivalent farm baseline and disclose that assumption.
5. Percent of control vs percent of treated must be distinguished; ratio orientation is R_alt_over_recorded. A source 3% gain defined as Y_treat/Y_ctrl −1 leads to +0.03×Y_recorded only when farm = control. Reverse mapping requires inversion.
6. “Seed rate” (seed count/ha or kg/ha), planted population, final established plants/ha and viable seeds are four different measurements. Never silently set emergence = 100%, multiply kg/ha by an invented thousand seed mass, or infer final stand from an uncalibrated seeding record.
7. Meta-analysis sample size and published confidence interval do NOT automatically give a precise per-field error bar; label LOW/CENTRAL/HIGH as sensitivity or source heterogeneity if that's all available.
8. Non-significant density response under arid conditions ≠ proof of precise zero on every arid farm.
9. Positive past field yield compared with Y4 does not preclude positive alternative future management scenario; past outperformance is never treated as negative loss.
10. Research coefficients from maize/wheat/soybean cannot fill sunflower/rye/pea/buckwheat without crop-specific valid evidence or honest missing state. Do not invent a family-wide p%.
11. If no single external record applies but local data have high-quality multiple comparisons, use local result and provenance; if global and local disagree, preserve the conflict.
12. No fixed expert 3%, 5% or 8% arbitrary default in activated library. If future Owner explicitly approves a declared expert scenario, it belongs to a distinguishable, versioned EXPERT_ASSUMPTION category, never falsely labeled a published meta-analysis result.

## C. RUNNABLE REGISTRY RECORD REQUIREMENTS

Distinguish evidence intake from numerical activation. A source is an authorized *context* record even if it cannot yield a named-field number yet.

The minimum fields for an EXECUTABLE_CONTRAST entry:
- crop taxonomy, cultivar/group identity (when genetic claim), rate or stand quantity (when density claim);
- source + DOI + extraction method and observation/grain-moisture basis;
- old treatment/control, new treatment, both units, exact response effect denominator;
- matched source environmental conditions and transferability gates;
- comparator translation function and supported range/shape (not extrapolating outside);
- local field recorded treatment matching proof; confidence/evidence origin class;
- source-level uncertainty vs field-level sensitivity, low/central/high if permitted;
- exclusion conditions with readable missing reason; overlap-effect identity.

For actual seed-rate curve activation, historical observed x must be inside a published/calibrated support range; do not force an optimum that comes from another ecological class.
For actual hybrid genetic activation, a known name is NECESSARY but not sufficient for a cultivar-specific quantitative claim; if only generic science exists, separate “class-level exploratory opportunity” from “recorded hybrid penalty” rather than inventing the genotype's genetics.

## D. COVERAGE EXPECTATION

Inventory ALL crop groups in the farm source and count:
- known hybrid/variety IDs;
- sowing rates by native unit (seeds/ha, seeds/m2, kg/ha, final plants/ha, unqualified);
- Y4-eligible season targets with a same-crop farm price;
- local matched contrasts vs global matched contrasting evidence;
- by-subtype numeric coverage (genotype and seeding rate) and named reasons for non-coverage.

Do not silently treat the absence of crop-specific multi-environment evidence for sunflower, rye, pea or buckwheat as 0% genetic/density impact. Capture safe non-executable evidence metadata and next best scientifically appropriate source search targets, but finish the functioning first-direction pathway for eligible maize/soybean/wheat and any other genuinely supported crops without expanding into the other eight direction implementations.

## E. COMPLETION CRITERION

The evidence registry is not accepted simply because this document exists. Claude must create versioned machine-readable rows, tests that prevent misuse of source percentages and cross-climate context, and a real farm-source receipt showing actual eligible and ineligible cases. No private data or raw field IDs in Git.

NO CODE HAS BEEN IMPLEMENTED BY THIS DOCUMENT ALONE.
