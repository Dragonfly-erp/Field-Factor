> **SUPERSEDED · ІСТОРИЧНИЙ RECEIPT.** Цей файл фіксує виміри СТАРОГО
> HEAD-а і більше не описує чинний стан D1. Заголовки «FINAL»,
> «ACCEPTANCE» чи «GO» у ньому стосуються того моменту, а не сьогодні.
> Чинний стан, присуди, покриття й відкриті питання —
> `FF_D1_CURRENT_HEAD_ACCEPTANCE_2026-10-11.md`.
> Файл не видалено свідомо: він несе аудиторський слід конкретного
> HEAD-а. Класифікація за директивою координатора `#6108397864` §6.

# FieldFactor · D1 · Реальні вхідні дані, агроклімат, ґрунт і норма висіву
## Read-only source audit · 2026-10-10 · PR #70 · NOT a Y4 runtime receipt

**SOURCE:** private sibling repo Dragonfly-erp/Field-Factor-Data, main
114d19b8951a2a95d63bfdfe33d64002a035f601, source files under проміжне/.
Accessed directly through authenticated GitHub. No true field codes, private
source rows or identities were copied into this tracked document.

**SCOPE:** real-GitHub-source availability and comparability audit; **NOT**
execution of Python D1 against private farm and authoritative accepted Y4/P2,
not a field-specific response-model validation, not Windows UI acceptance.

## 1. Source census

| Layer | Actual content |
|---|---:|
| fields_all.json | 133 fields |
| yields_all.json | 657 historical yield entries |
| agronomy.json | 132 field-operation records, 22 fields, six seasons |
| soil_field.json | 24 field soil summaries; some with measured zones |
| weather_season.json | 132 crop-season weather records |
| weather_norm.json | 336 rows: 7 points, 12 months + 36 dekads each; 30-year normals |
| Exact field×crop×year joins of agronomy/yield with numeric yield, 2021–2025 | 97 |
| Those 97 having parseable numeric rates with a usable source measurement | 93 |
| Missing/malformed/unqualified bag-like rates | 4 |

The 97 are SOURCE-JOINED records, not 97 validated completed Y4 results.
Canonical Y4 season and money gates are separate.

In real agronomy.json the magnitude is in норма_висіву and unit is separately
in одиниця (e.g. кг/га or тис. шт/га). The field норма_висіву_текстом is
often a BOOLEAN, not a numeric text. This bug in original D1 was fixed in
PR #70. Measured sown seeds cannot be silently converted to emerged plants.

## 2. Actual farm weather and soil environment

Across seven actual **30-year** station normals:
- annual precipitation about 627–640 mm;
- May–September precipitation about 348–357 mm;
- mean annual temperature about 8.2–8.5 °C;
- May–September shortwave radiation about 2,710–2,738 MJ/m².

For 15 maize operation-linked seasons: observed seeding rates are mostly
74–81 thousand sown seeds/ha (one malformed bags-like rate), seasonal rain
282–479 mm, FAO ET0 553–612 mm. Within the 2021 maize group, N application
ranged about 17–157 kg N/ha. This is a major confounder for raw yield
differences, not evidence of a seeding-rate effect.

In the 24 field soil summaries, sand spans roughly 22–68%, clay 14–28%,
and CEC roughly 9–26 in the supplied source units. Fields are NOT
interchangeable just because they belong to the same region.

Seasonal precipitation, ET0 and radiation are NOT direct proof of crop water
stress. For this use P1 phase evidence and valid climate/soil comparisons,
not the assumption that every sandy field is drought-stressed.

## 3. Independent raw-source comparator audit, no Y4 replay

The actual source-join was stratified by same crop×year, target excluded,
same recorded hybrid (or both unknown), weather point, sowing dekad when
available, and comparable seeding-rate units. This is BEFORE extra
soil/CEC, nitrogen, precipitation, radiation, heat and Y4 admissibility
gates, and hence gives an UPPER BOUND on complete eligible contrasts.

| Observation | Source field-crop-year records |
|---|---:|
| Joined with usable rate | 93 |
| No other eligible peer under preliminary matching | 47 |
| Some matching peers, but fewer than four for a 2+2 comparison | 46 |
| Four or more matched peers before additional gates | **0** |

**Interpretation:** There is not enough within-genotype/season/environment
replication in this source subset to assign a defensible numeric rate penalty
to the actual named field. That is NOT a 0% effect. Some uncontrolled raw
between-field differences are large but confounded by N, hybrid, soil and
weather. Therefore no 11.2% universal density-loss money and no automatic
historical rate attribution.

The D1 software now retains in its internal signal: source rate and units,
same-crop peer support, the direction high-vs-low of a genuinely comparable
contrast where identified, actual rain/ET0/heat/solar, soil/CEC, source
station and sowing window, P1 phase-water evidence, local rate percentile,
missing reasons and overlap markers. A rate that is high relative to
documented practice plus a verified phase-water stress can be a **risk
hypothesis** even without a quantitative lost-yield claim. The user's screen
is not a raw audit notebook.

## 4. Evidence library with correct environment

Shao et al. 2024 DOI 10.1016/j.fcr.2024.109430: publisher Highlights report
mean **+57.8%** plant density and mean **+11.2%** maize yield. The earlier
automatic monetary transfer was methodologically wrong and is disabled.

Four additional research records are CONTEXT ONLY, with explicitly documented
site environment and measured treatment population:
- Tolimir et al. 2024, temperate-continental Serbia: 54,900 / 64,900 /
  75,200 plants/ha; high stands REDUCED yield under rainfed/low-water
  treatment. DOI: 10.1016/j.agwat.2024.109009.
- Murányi 2015, Hungary: three maize hybrids × 50/70/90k plants/ha
  × 45/76 cm rows, on chernozem; optimum depends on genotype and row width.
  DOI: 10.34101/actaagrar/64/1862.
- Ion et al. 2015, southern Romania: sunflower 50/60/70k plants/ha;
  higher population helps under favorable conditions, hurts under
  less favorable conditions. DOI: 10.1016/j.aaspro.2015.08.036.
- Lachutta/Jankowski 2024, NE Poland: wheat 200/300/400 viable seeds/m²
  × sowing date × split spring nitrogen. The farm has kg/ha entries
  lacking the needed seed-lot thousand-kernel mass/germination.
  DOI: 10.3390/agriculture14030442.

Not even a geographically closer paper is a field-level effect without
the actual intervention, climate-soil-management matching and seed-vs-stand
unit comparability. No new universal optimum or percent was introduced.

## 5. Acceptance boundary

Updated code is in PR #70. It can estimate either HIGH-RATE penalty or
LOW-RATE limitation if proper two-sided local or external matched support
exists. It returns documented UNKNOWN when not; the historical Y4/P2
authority and strict money ledger are unchanged.

**NOT RUN:** actual Python D1 against the separate real source + accepted
Y4/P2 private artifacts, Windows BAT/browser and source-required full
dataset-composition guard. Do not claim the 97 raw joins as Y4 validated
numeric outcomes. No merge before product acceptance.
