<!-- FieldFactor · копія джерела із серпневого хендофу Agroplace (24–26.08.2026). ЧЕРНЕТКА-ДЖЕРЕЛО, НЕ АВТОРИТЕТ: не є погодженням, контрактом чи порядком робіт. Ідентифікатори господарства-пілота замасковано. SHA-256 оригіналу: 24848c34f35de70f225dd9a687bce5aa91cbc7972f5bcf3e7188bf6475cc0ae1. Опис теки — ЩО_ТУТ.md, перелік — ІНДЕКС.md. -->

# AGROPLACE · FIELD FACTOR v1
# SIGNAL 10 · `MEM_A_ROTATION_PATTERN`
## Crop-sequence memory: exact calendar sequence, botanical family, host-group memberships, repeats, censored return intervals, shares, Shannon/effective diversity descriptors, UNKNOWN years та Rotation Engine handoff

**Дата:** 2026-08-25  
**Статус:** `FINAL v1 WORKING CONTRACT · OWNER-RESOLUTION ALIGNED · READY FOR OWNER REVIEW`  
**Порядок:** десятий із 16 Signal Contracts  
**Top-level:** `FIELD_MEMORY / MEM_A / MEM_A_ROTATION_PATTERN`  
**Milestone:** перший `FIELD_MEMORY` Signal Contract  
**Не є runtime authorization:** реалізація після завершення всіх 16 Signal Contracts + Final Registries + ГОСПОДАРСТВО-ПІЛОТ v0.2 validation.

**Live Git receipt перед укладанням:**  
`main = 7db3d3b09b84786245ea44138278ca0b2ce821da`

Ключові live/project sources, проти яких звірено контракт:

```text
lib/engine/fieldFactor.ts
lib/engine/rotation.ts
lib/engine/rotationUnknownYear.smoke.ts
lib/engine/cropFitFromRotation.ts
lib/engine/cropFitScoring.ts
data/synthetic/cultures/crops.csv
AGROPLACE_ГОСПОДАРСТВО-ПІЛОТ_FIELD_FACTOR_CALCULATION_V0_1_2026-08-24.xlsx
AGROPLACE_ГОСПОДАРСТВО-ПІЛОТ_FIELD_FACTOR_MODEL_ASSISTED_CALCULATION_V0_1_2026-08-24.md
FIELD_FACTOR_V1_FINAL_RESOLUTION_SWEEP_2026-08-25.md
FIELD_FACTOR_THREE_MODELS_REVIEW_2026-08-24.md
```

---

# 0. ГОЛОВНИЙ ВЕРДИКТ

`MEM_A_ROTATION_PATTERN` у Field Factor v1 — **це пам’ять фактичної структури послідовності культур**, а не оцінка “здоров’я сівозміни”.

Канонічне питання:

> **Які культури реально були на цьому полі по календарних роках, які роки невідомі, які botanical-family та accepted host-group memberships випливають із цих культур, які повтори/частки/інтервали реально спостерігалися — без агрономічного verdict про те, чи це добре або погано?**

Final v1:

```text
MEM_A_ROTATION_PATTERN
├─ CALENDAR_SEQUENCE
├─ IMMEDIATE_PREDECESSOR FACT
├─ LAST_KNOWN_CROP CONTEXT
├─ UNKNOWN_YEARS
├─ HISTORY_COVERAGE
│
├─ CROP_IDENTITY
├─ BOTANICAL_FAMILY_SEQUENCE
├─ HOST_GROUP_MEMBERSHIPS (versioned, overlapping)
│
├─ CROP_COUNTS / SHARES
├─ FAMILY_COUNTS / SHARES
├─ TRANSITION_COUNTS
│
├─ ADJACENT_REPEAT_EVENTS
├─ MAX_CONSECUTIVE_CROP_RUN
├─ FAMILY_REPEAT EVENTS / RUNS
│
├─ RETURN_INTERVAL_EVENTS BY CROP
├─ RETURN_INTERVAL_EVENTS BY FAMILY
├─ LAST_KNOWN_OCCURRENCE / CENSORED GAP
│
├─ SHANNON_H_CROP
├─ EFFECTIVE_CROP_NUMBER = exp(H)
├─ SHANNON_H_FAMILY
├─ EFFECTIVE_FAMILY_NUMBER
│
├─ SOURCE / PROVENANCE / IDENTITY
├─ WINDOW / COVERAGE / CENSORING
└─ DOWNSTREAM MECHANISM READINESS
```

### Абсолютна межа

У persistent `MEM_A` **немає**:

```text
GOOD_ROTATION
BAD_ROTATION
HEALTHY_ROTATION
DIVERSE = SUPPORTS
NARROW = CONSTRAINS
ROTATION_SCORE
ROTATION_HEALTH_SCORE
```

Уся агрономічна інтерпретація належить:

```text
MEM_A facts
× candidate crop
× Rotation Engine rules
× MEM_B biological memory
× MEM_C Protection Legacy
× current context
→ named Layer-2 mechanism
→ Force
```

---

# 1. ПИТАННЯ СИГНАЛУ

## 1.1 Канонічне машинне питання

```text
What crop episodes are actually known for each calendar season of this Field,
which years remain unknown,
what stable crop/family/host-group sequence descriptors can be derived without agronomic judgement,
and which facts are safe to hand to downstream rotation mechanisms?
```

## 1.2 Людською мовою

Signal має дозволити відповісти:

1. Що росло на полі в кожному конкретному році?
2. Це confirmed actual crop, plan, fallow чи просто відсутні дані?
3. Який `crop_id`, а який лише `cropRaw`?
4. Який botanical family?
5. Які accepted host-group memberships має crop?
6. Який безпосередній попередник?
7. Якщо минулий рік невідомий — чи не підставив engine останню відому культуру?
8. Скільки років історії календарно доступно?
9. Скільки з них реально відомі?
10. Де `UNKNOWN_YEAR`?
11. Скільки разів кожна культура зустрічалась?
12. Яка частка кожної культури серед відомих років?
13. Яка частка botanical family?
14. Які exact transitions були?
15. Які були same-crop repeats?
16. Які були same-family repeats?
17. Які return intervals реально спостерігалися?
18. Чи interval exact, чи censored unknown year?
19. Коли культура була востаннє?
20. Чи `years since last` exact?
21. Які Shannon/effective diversity descriptors?
22. Чи може downstream rule законно інтерпретувати факт?

---

# 2. OWNERSHIP / BOUNDARY

## 2.1 Що належить `MEM_A`

Тільки crop-sequence facts та structural derivatives:

```text
calendar sequence
crop identity
predecessor
unknown years
return interval facts
crop-family history
host-sequence memberships
crop/family shares
repeat structure
diversity descriptors
provenance
```

Це прямо відповідає Owner Resolution:

```text
MEM_A:
- sequence;
- predecessor;
- return interval;
- crop-family share;
- host sequence;
- unknown years.

NO:
- GOOD/BAD;
- DIVERSE as positive;
- SUPPORTS.
```

## 2.2 Що належить Rotation Engine / Layer 2

Не `MEM_A`:

- required minimum return interval;
- predecessor compatibility verdict;
- crop admissibility;
- disease-specific return rule;
- “too frequent” agronomic conclusion;
- hard gate;
- warning;
- candidate ranking.

### Critical distinction

`MEM_A` stores:

```text
sunflower known occurrence gap = 3 years
```

Rotation Engine stores/reference-resolves:

```text
candidate sunflower rule requires N years
```

Layer 2 compares them.

**Normative return interval is not a Field Memory fact.**

## 2.3 Що належить `MEM_B`

- disease observation;
- pest observation;
- weed observation;
- recurrence;
- scouting coverage;
- modelled/proxy pressure.

`MEM_A` does not say:

```text
sunflower occurred often
→ Sclerotinia pressure exists
```

That needs `MEM_B` and/or an accepted host mechanism.

## 2.4 Що належить `MEM_C`

- repeated MoA exposure;
- carryover;
- resistance suspicion.

Crop sequence does not duplicate Protection Legacy.

## 2.5 Planned crop is not historical memory

Persistent Field Memory is updated only from an accepted actual/observed crop episode.

Wrong:

```text
planning engine selects maize 2027
→ MEM_A immediately records maize 2027
```

Correct:

```text
planned maize
→ planning/context layer

execution/establishment proves maize on Field
→ crop episode becomes eligible for Field History / MEM_A
```

---

# 3. EXACT SEQUENCE MODEL

## 3.1 Calendar slots are mandatory

MEM_A must reason in **calendar seasons**, not just a compact list of known crops.

Minimum:

```yaml
rotation_year_slot:
  field_id:
  calendar_year:

  slot_status:
    CROP_KNOWN
    FALLOW_CONFIRMED
    UNKNOWN_YEAR
    MULTI_EPISODE
    NON_CROP_USE_CONFIRMED

  primary_crop:
    crop_raw:
    crop_id:
    identity_status:
    provenance:

  crop_episodes: []

  source_refs:
  uncertainty:
```

## 3.2 `UNKNOWN_YEAR` is a real state

Missing season:

```text
UNKNOWN_YEAR
```

not:

```text
skip row
no crop
fallow
last known crop repeats forward
```

This is already protected by live `rotationUnknownYear.smoke.ts`.

### Current live invariant

For planning year `Y`:

```text
immediate predecessor = Y-1
```

If `Y-1` unknown:

```text
predecessor = UNKNOWN
```

The last known crop remains context only.

This rule must also govern MEM_A.

## 3.3 Fallow is not UNKNOWN

If documented:

```text
FALLOW_CONFIRMED
```

is a known land-use episode.

It can legitimately break:

- same-crop run;
- crop sequence;
- some biological host continuity,

depending on downstream mechanism.

Unknown year does not.

## 3.4 Cover crop is not automatically a main crop

Future-compatible episode roles:

```text
PRIMARY_CROP
SECOND_CROP
COVER_CROP
COMPANION_CROP
VOLUNTEER_NOT_PLANNED
OTHER
```

### v1 sequence statistics

Default v1 `crop sequence` and Shannon metrics use:

```text
PRIMARY_CROP
```

only.

Reason:

a cover crop must not artificially inflate “diversity” of the main rotation unless a named mechanism explicitly reads cover-crop host effects.

## 3.5 Multiple crops in one calendar year

Do not force a double-crop year into one identity.

Use:

```text
MULTI_EPISODE
```

with ordered crop episodes and dates if known.

For simple v1 main-sequence summaries:

- choose an explicit `primary_crop` only if source/governance defines it;
- otherwise the yearly summary is `MULTI_EPISODE_UNRESOLVED`;
- downstream host mechanisms may read all crop episodes.

---

# 4. CROP IDENTITY

## 4.1 Identity levels

```text
CROP_ID_VERIFIED
CROP_ID_MATCHED
CROP_ID_PARTIAL
CROP_RAW_ONLY
CROP_ID_CONFLICTED
UNKNOWN
```

## 4.2 Raw name never disappears

Example:

```text
cropRaw = "Пшениця озима"
cropId = crop_winter_wheat_triticum_aestivum
```

Store both.

## 4.3 Unknown crop identity and sequence

If source says:

```text
"зернові"
```

but exact crop unknown:

```text
calendar slot is not UNKNOWN_YEAR
```

It is:

```text
CROP_EPISODE_PRESENT
CROP_ID_PARTIAL
```

Crop-level repeat metrics may be unresolved.

Family-level metrics may still be usable **only if family identity is proven**.

---

# 5. BOTANICAL FAMILY ≠ HOST GROUP

This distinction is critical.

## 5.1 Botanical family

A crop has one accepted taxonomic family under a versioned taxonomy.

Examples already present in ГОСПОДАРСТВО-ПІЛОТ v0.1 workbook:

```text
wheat / barley / maize → Poaceae
sunflower              → Asteraceae
rapeseed               → Brassicaceae
```

These workbook mappings are current derived v0.1 content.

### Final authority gap

Current `data/synthetic/cultures/crops.csv` contains crop IDs and Latin names but **does not carry botanical family**.

Therefore final runtime must not hardcode family mapping inside `fieldFactor.ts`.

Required:

```text
Data Foundation / crop taxonomy reference
→ crop_id
→ botanical_family_id
→ version
→ provenance
```

Until that exists:

```text
family mapping = PROVISIONAL_LOCAL / current workbook derivation
```

## 5.2 Host group

A crop can belong to **many overlapping host groups**:

```text
host of biological object A
host of biological object B
host family/group for mechanism C
```

Therefore host groups are **not mutually exclusive categories**.

Do NOT treat them like botanical family.

## 5.3 Host-group carrier

```yaml
host_membership:
  crop_id:
  host_group_id:
  mechanism_or_object_scope:
  membership:
    HOST
    NON_HOST
    PARTIAL_HOST
    UNKNOWN
  mapping_ref:
  version:
  provenance:
```

## 5.4 No generic Shannon across overlapping host groups

Because memberships overlap:

```text
sum(host group shares) may exceed 1
```

Therefore forbidden:

```text
HOST_SHANNON_H
HOST_EFFECTIVE_GROUP_NUMBER
```

unless a future specific mutually exclusive host taxonomy is defined.

Instead store **per host group**:

```text
host years
share of known years
consecutive host run
last host year
return-gap events
```

---

# 6. WINDOW / COVERAGE

## 6.1 Every descriptor needs a window

Minimum machine fields:

```text
window_id
start_year
end_year
calendar_slots
known_slots
unknown_slots
coverage_fraction
```

## 6.2 Canonical v1 windows

Recommended v1:

```text
ROLLING_8_CALENDAR_YEARS
FULL_AVAILABLE_HISTORY
```

Current ГОСПОДАРСТВО-ПІЛОТ:

```text
2018–2025
= 8 calendar years
```

Do not silently change to “last 8 known crop records”.

Calendar time matters.

## 6.3 Unknown years cannot disappear from denominator

For crop count:

```text
crop_known_share =
crop_count / known_crop_slots
```

Store separately:

```text
crop_window_lower_bound_share =
crop_count / all_calendar_slots
```

and:

```text
unknown_share =
unknown_slots / calendar_slots
```

Example:

```text
8-year window
5 known years
3 unknown
maize observed 3 times
```

Correct:

```text
known_share = 3/5 = 60%
window lower bound = 3/8 = 37.5%
unknown share = 37.5%
```

Wrong:

```text
maize definitely occupied 60% of 8-year rotation
```

## 6.4 Coverage does not become confidence arithmetic

Coverage is a separate fact.

No:

```text
Shannon × coverage
```

or:

```text
force × coverage
```

---

# 7. PREDECESSOR SEMANTICS

## 7.1 Immediate predecessor

For an as-of/planning year `Y`:

```text
immediate_predecessor_year = Y-1
```

Possible:

```text
KNOWN_CROP
FALLOW_CONFIRMED
UNKNOWN_YEAR
MULTI_EPISODE
```

## 7.2 Last known crop is separate

Store:

```text
last_known_crop
last_known_crop_year
```

but never use it as predecessor through an unknown year.

This is already a live regression invariant.

## 7.3 Predecessor provenance

Predecessor provenance can be weaker than older history.

Example:

```text
2018–2025 imported actual history
2026 modelled/planned crop
planning 2027
```

If 2026 is not executed fact:

```text
predecessor is not historical measured/observed
```

Downstream evidence ceiling must reflect it.

---

# 8. CROP COUNTS / SHARES

For mutually exclusive primary-crop categories across known crop slots.

## 8.1 Count

```text
crop_count[crop_id]
```

## 8.2 Known share

```text
p_i = crop_count_i / known_primary_crop_slots
```

## 8.3 Top crop share

```text
TOP_CROP_SHARE = max(p_i)
```

Descriptor only.

## 8.4 Botanical family count/share

Same logic:

```text
family_count
family_share
top_family_share
```

using only slots with valid family mapping.

Store:

```text
family_mapped_slots
family_unknown_slots
```

Do not silently exclude unmapped crops without reporting denominator.

---

# 9. SHANNON H / EFFECTIVE NUMBER

These are useful compression descriptors, not scores.

## 9.1 Crop Shannon entropy

Using natural log:

```text
H_crop = - Σ p_i × ln(p_i)
```

where:

```text
p_i = share of crop i among known primary-crop slots
```

## 9.2 Effective crop number

```text
N_eff_crop = exp(H_crop)
```

Interpretation:

> the number of equally frequent crop categories that would produce the same Shannon entropy.

It is not:

```text
rotation health
soil health
benefit score
```

## 9.3 Family Shannon

Because botanical families are mutually exclusive:

```text
H_family = - Σ q_j × ln(q_j)
N_eff_family = exp(H_family)
```

Allowed as descriptor.

## 9.4 Edge cases

### No known crop slots

```text
H = UNKNOWN
effective number = UNKNOWN
```

### One known crop category

```text
H = 0
effective = 1
```

This is descriptive.

It does not automatically create a penalty.

### Partial coverage

Compute only over known slots and carry:

```text
coverage_fraction
```

Do not pretend H represents the whole calendar window.

---

# 10. REPEATS

## 10.1 Adjacent same-crop repeat event

For two **adjacent calendar years**, both known primary crops:

```text
same crop
→ ADJACENT_CROP_REPEAT_EVENT
```

Unknown year between known crops breaks exact adjacency evidence.

## 10.2 Count of repeat events

```text
adjacent_crop_repeat_events
```

Example:

```text
Wheat → Wheat → Wheat
```

has:

```text
2 adjacent repeat transitions
```

## 10.3 Max consecutive crop run

Same sequence:

```text
max_consecutive_crop_run = 3
```

This is different from repeat-event count.

## 10.4 Family repeat

Independent descriptor:

```text
adjacent_family_repeat_events
max_consecutive_family_run
```

Example:

```text
wheat → barley → maize
```

has:

```text
same crop repeats = 0
Poaceae family run = 3
```

This is exactly why current `unique crops` alone is too shallow.

## 10.5 Unknown interrupts proof

```text
wheat 2022
UNKNOWN 2023
wheat 2024
```

Does not prove:

```text
consecutive crop repeat
```

or:

```text
continuous Poaceae host run
```

unless the unknown year is resolved.

---

# 11. TRANSITION COUNTS

Useful structural facts:

```text
crop_transition_count[A→B]
family_transition_count[F1→F2]
```

Only exact adjacent known calendar slots count.

## 11.1 No compatibility meaning

```text
sunflower → wheat occurred 3 times
```

is a fact.

MEM_A does not label that transition:

```text
good
bad
acceptable
warning
```

Rotation Engine owns matrix interpretation.

## 11.2 Unknown-year transition

No transition is inferred across unknown slot.

---

# 12. RETURN INTERVALS — FACTS ONLY

This section is deliberately strict.

## 12.1 MEM_A stores observed recurrence gaps, not agronomic requirements

Persistent memory:

```text
crop A known in 2019 and 2023
→ known-occurrence gap = 4 calendar years
```

The rule:

```text
candidate A requires 6 years
```

does not live in MEM_A.

## 12.2 Interval event carrier

```yaml
return_interval_event:
  entity_kind:
    CROP
    BOTANICAL_FAMILY
    HOST_GROUP

  entity_id:
  from_year:
  to_year:
  gap_years:

  exact:
  unknown_years_inside: []

  evidence_refs:
  uncertainty:
```

## 12.3 `exact=true`

Only if every calendar slot between the two known occurrences is known and proves no additional occurrence of the entity.

## 12.4 Censored interval

Example:

```text
sunflower 2020
UNKNOWN 2022
sunflower 2024
```

Known endpoint gap:

```text
4 years
```

but actual minimum interval may be smaller.

Store:

```text
gap_years = 4
exact = false
unknown_years_inside = [2022]
```

Do not call it exact return interval.

## 12.5 Minimum observed return interval

Store separately:

```text
minimum_exact_return_interval
minimum_known_endpoint_gap
return_interval_global_completeness
```

### Critical nuance

If unknown years exist, `minimum_known_endpoint_gap` does not prove the true minimum.

Actual crop may have occurred inside an unknown slot.

## 12.6 Last occurrence

```text
last_known_occurrence_year
```

and:

```text
years_since_last_known_occurrence
```

If there is an unknown year after last known occurrence:

```text
since_last_exact = false
```

This mirrors current `rotationUnknownYear` discipline.

## 12.7 Unknown can prove a violation but cannot prove safety

Existing Rotation Engine logic is correct in this principle:

If a known recent occurrence already makes a required interval impossible to satisfy:

```text
risk can remain established
exact=false
```

But if known data look safe and an unknown year could contain a newer occurrence:

```text
result must remain NOT_ASSESSED / UNKNOWN
```

MEM_A must preserve enough censoring data for that reasoning.

---

# 13. BOTANICAL FAMILY INTERVALS

Same structural rules as crop intervals:

```text
family recurrence events
last family occurrence
exact/censored gap
family run
family share
```

No universal required family interval in MEM_A.

## 13.1 Why family-level memory matters

Current ГОСПОДАРСТВО-ПІЛОТ demonstrates:

```text
4–5 unique crops
```

can coexist with:

```text
Poaceae in 50–62.5% of seasons
```

Thus crop-level diversity can conceal family continuity.

MEM_A must expose the difference without judging it.

---

# 14. HOST-GROUP MEMORY

## 14.1 Host group is mechanism-specific

For an accepted biological object/group `H`:

```text
host_years[H]
host_known_share[H]
consecutive_host_run[H]
last_host_year[H]
host_return_interval_events[H]
```

## 14.2 It remains a derived membership fact

No:

```text
host continuity → disease exists
```

## 14.3 MEM_A + MEM_B bridge

Example:

```text
MEM_A:
Sclerotinia-host crops occurred repeatedly

MEM_B:
Sclerotinia was recurrently observed

candidate:
Sclerotinia host
```

Layer 2 may create a named mechanism.

The host history and actual disease observations are not independent copies of one fact; shared lineage rules apply.

---

# 15. FACETS / MACHINE STATES

`MEM_A` should not collapse to one verdict.

## 15.1 History availability

```text
ROTATION_HISTORY_COMPLETE_FOR_WINDOW
ROTATION_HISTORY_PARTIAL
ROTATION_HISTORY_MINIMAL
ROTATION_HISTORY_UNKNOWN
```

These are evidence/coverage states, not agronomic quality.

## 15.2 Sequence

```text
SEQUENCE_OBSERVED
SEQUENCE_PARTIAL
SEQUENCE_UNKNOWN
```

## 15.3 Predecessor

```text
PREDECESSOR_KNOWN_CROP
PREDECESSOR_CONFIRMED_FALLOW
PREDECESSOR_MULTI_EPISODE
PREDECESSOR_UNKNOWN_YEAR
```

## 15.4 Crop identity

Per slot:

```text
CROP_ID_VERIFIED
CROP_ID_PARTIAL
CROP_RAW_ONLY
CROP_ID_UNKNOWN
```

## 15.5 Family mapping

```text
FAMILY_MAPPING_COMPLETE
FAMILY_MAPPING_PARTIAL
FAMILY_MAPPING_UNKNOWN
```

## 15.6 Repeats

Facts:

```text
CROP_REPEAT_EVENTS_PRESENT
NO_CROP_REPEAT_EVENTS_OBSERVED_WITH_COVERAGE
CROP_REPEAT_UNKNOWN

FAMILY_REPEAT_EVENTS_PRESENT
NO_FAMILY_REPEAT_EVENTS_OBSERVED_WITH_COVERAGE
FAMILY_REPEAT_UNKNOWN
```

No positive `SUPPORTS`.

## 15.7 Return interval

Per entity:

```text
RETURN_INTERVAL_EXACT
RETURN_INTERVAL_CENSORED
RETURN_INTERVAL_NOT_OBSERVED
RETURN_INTERVAL_UNKNOWN
```

No:

```text
RETURN_INTERVAL_GOOD
```

---

# 16. PROVENANCE

## 16.1 Per season

Every calendar slot must carry:

```text
origin
source_ref
identity_status
```

## 16.2 Derived metric provenance

Example:

```yaml
metric:
  metric_id: SHANNON_H_CROP
  value:
  derived_from_year_slots: [...]
  method_ref: ROT-M08
  window_ref:
  input_snapshot_hash:
```

## 16.3 Family mapping provenance

```text
crop history = OBSERVED/IMPORTED
botanical family = DERIVED_FROM_TAXONOMY
```

Do not relabel family as observed.

## 16.4 Host-group provenance

```text
DERIVED_FROM_VERSIONED_HOST_MAPPING
```

not observed biological pressure.

---

# 17. METHODS / PARAMETERS

Required Method Registry entries:

```text
ROT-M01  calendar-slot construction
ROT-M02  crop-episode role
ROT-M03  crop identity
ROT-M04  unknown-year semantics
ROT-M05  predecessor semantics
ROT-M06  botanical-family mapping
ROT-M07  host-group mapping
ROT-M08  crop counts/shares
ROT-M09  family counts/shares
ROT-M10  Shannon H crop
ROT-M11  effective crop number
ROT-M12  Shannon H family
ROT-M13  effective family number
ROT-M14  adjacent crop repeat
ROT-M15  max crop run
ROT-M16  adjacent family repeat
ROT-M17  max family run
ROT-M18  transition counts
ROT-M19  crop return interval
ROT-M20  family return interval
ROT-M21  host-group return interval
ROT-M22  censoring / unknown intervals
ROT-M23  last-known occurrence
ROT-M24  rolling window definitions
ROT-M25  coverage
ROT-M26  split/merge lineage
ROT-M27  mechanism-readiness interface
```

## 17.1 No agronomic threshold inside MEM_A

Forbidden parameters:

```text
unique crops <=2 = bad
H > X = good
effective crops > X = supports
family share >50% = limitation
return gap <N = warning
```

The first four are invalid in persistent memory.

The last belongs Rotation Engine rule interpretation, not MEM_A.

---

# 18. MATURITY

## 18.1 Actual crop sequence

If Field History crop identity is confirmed:

```text
OBSERVED / IMPORTED FACT
```

## 18.2 Crop count/share/repeats/Shannon

```text
DERIVED
```

with window/coverage.

## 18.3 Botanical family

Current v0.1 workbook mapping:

```text
DERIVED / PROVISIONAL_LOCAL
```

until canonical Data Foundation taxonomy carries family IDs.

## 18.4 Host-group membership

```text
DERIVED / versioned reference
```

Maturity depends on host mapping authority.

## 18.5 Current runtime `ROTATION_DIVERSE`

```text
WRONG
```

as a positive/decision-bearing state.

## 18.6 Current runtime `ROTATION_NARROW`

```text
WRONG
```

as a universal negative judgement from `unique crops <=2`.

## 18.7 Current runtime `ROTATION_REPEAT_PRESENT`

The repeat fact itself is valid.

But:

```text
direction=CONSTRAINS
```

is too strong in persistent MEM_A.

Correct:

```text
ADJACENT_REPEAT_EVENT = FACT
```

Layer 2 determines consequence.

---

# 19. UNCERTAINTY

Independent axes:

```text
history_coverage
calendar_gap_uncertainty
crop_identity_uncertainty
family_mapping_uncertainty
host_mapping_uncertainty
episode_role_uncertainty
season_date_uncertainty
field_lineage_uncertainty
derived_metric_uncertainty
```

## 19.1 Shannon is exact arithmetic on possibly incomplete history

Do not confuse:

```text
formula exact
```

with:

```text
historical truth complete
```

Example:

```text
H = 1.39
coverage = 5/8
```

H is exact for the 5 known observations, not necessarily the true 8-year diversity.

## 19.2 No confidence multiplication

Never:

```text
H × coverage
```

or:

```text
return gap × confidence
```

---

# 20. SHARED LINEAGE / DOUBLE COUNTING

## 20.1 Same-crop repeat and short return interval

These are often two views of the same recurrence cause.

Current downstream code already recognizes this conceptually:

```text
monoculture / short return
→ one RETURN pressure lineage
```

Final Mechanism Registry must enforce it.

Wrong:

```text
same crop repeat CONTRA
+
short return CONTRA
```

as separate votes for one recurrence mechanism.

## 20.2 Family concentration + host continuity

If family recurrence and host-group recurrence describe the same disease-host pathway:

```text
one mechanism voice
```

## 20.3 MEM_A + MEM_B

Historical host sequence and observed disease:

- different evidence carriers;
- can strengthen the same named mechanism;
- do not become automatic two penalties.

## 20.4 MEM_A + MEM_C

Crop sequence and herbicide/carryover history are separate causal mechanisms when truly different.

Example:

```text
short sunflower return
```

is different from:

```text
herbicide plant-back restriction
```

Do not merge them.

---

# 21. CONTEXTUAL MECHANISMS / “ЩУПАЛЬЦЯ”

# 21.1 `IMMEDIATE_PREDECESSOR_COMPATIBILITY`

Inputs:

```text
MEM_A immediate predecessor
+ candidate crop
+ Rotation Engine pair rule
```

If predecessor unknown:

```text
UNKNOWN_ACTIVATION
```

No use of last known crop as substitute.

## 21.2 `RETURN_INTERVAL_PRESSURE`

Inputs:

```text
MEM_A observed/censored last occurrence gap
+ candidate crop
+ candidate-specific minimum return rule
+ rule evidence
```

MEM_A does not carry the force.

## 21.3 `BOTANICAL_FAMILY_RECURRENCE_CONTEXT`

Inputs:

```text
candidate family
+ historical family sequence
+ accepted mechanism/rule
```

Family repetition by itself is not negative.

## 21.4 `HOST_CONTINUITY_PRESSURE`

Inputs:

```text
candidate host membership
+ MEM_A historical host membership
+ biological-object mechanism
+ MEM_B observed pressure if available
+ current environment where relevant
```

## 21.5 `ROTATION_CONCENTRATION_CONTEXT`

May read:

- top crop share;
- top family share;
- crop H/effective number;
- family H/effective number.

But:

```text
no universal concentration force
```

A mechanism must state **why concentration matters for this candidate/object/task**.

## 21.6 `ROTATION_UNKNOWN_GATE`

If unknown years can alter a load-bearing predecessor/return conclusion:

```text
CRITICAL_UNKNOWN
→ HOLD
```

may be correct.

Unknown is not a weak negative force.

---

# 22. 7-LEVEL FORCE MAPPING

Global vocabulary remains:

```text
MINIMAL
VERY_WEAK
WEAK
MODERATE
STRONG
VERY_STRONG
EXTREME
```

Separate:

```text
BLOCK
UNKNOWN
INACTIVE
```

## 22.1 MEM_A descriptors have no intrinsic force

```text
H = 1.56
→ no force

top family share = 62.5%
→ no force

max crop run = 1
→ no PRO
```

## 22.2 Return-interval mechanism interface

Current downstream code already uses the measured quantity:

```text
gapYears / minReturnYears
```

inside one return-interval mechanism rather than converting generic states to numbers.

This is acceptable **only as a mechanism-local comparison**, not as MEM_A state and not as a cross-mechanism score.

Final 7-band mapping must be:

```text
owned by RETURN_INTERVAL mechanism
versioned
candidate/rule specific
```

Signal 10 does not invent universal band cutoffs.

## 22.3 Exact vs censored evidence

A censored return interval may still establish strong concern if known evidence already proves the interval cannot be satisfied.

But censored history cannot prove “safe interval observed” when an unknown year could contain a newer occurrence.

This asymmetry is canonical:

```text
UNKNOWN can preserve proven risk
UNKNOWN cannot manufacture safety
```

---

# 23. LOCAL CALIBRATION

MEM_A itself needs little “calibration” because most metrics are deterministic history facts.

Local calibration belongs to **interpretation mechanisms**.

## 23.1 What can be calibrated

- local response to return interval;
- crop-family recurrence relevance;
- host-continuity effect;
- specific crop sequence effects;
- interaction with tillage/protection/weather.

## 23.2 What cannot be learned from correlation

```text
rotation H high
+
yield high
```

does not prove high Shannon caused yield.

Likewise:

```text
Poaceae share 62.5%
+
disease observed
```

does not prove family share caused disease.

Need named mechanism + repeated context.

## 23.3 Mapping lifecycle

```text
REFERENCE RULE
→ LOCAL EVIDENCE
→ CALIBRATION PROPOSAL
→ backtest
→ Owner ACCEPT
→ LOCAL_MAPPING@version
```

---

# 24. RECALCULATION TRIGGERS

Trigger new `MEM_A` candidate on:

- new actual crop episode accepted;
- crop identity corrected;
- previously unknown year resolved;
- year changed from plan→executed actual;
- fallow confirmed/corrected;
- crop role corrected;
- family taxonomy mapping version;
- host-group mapping version;
- field split;
- field merge;
- window roll-forward;
- historical source correction;
- identity/adjudication change.

Do NOT recalc persistent MEM_A from:

- weather;
- current candidate;
- crop recommendation;
- disease forecast;
- fertilizer plan;
- protection recommendation.

Those change interpretation, not history.

---

# 25. FIELD SPLIT / MERGE

## 25.1 Field split

Historical parent crop episode can be inherited only with explicit lineage:

```text
parent field
→ child field
```

Carrier:

```text
LINEAGE_INHERITED_HISTORY
```

Do not create two independent historical observations.

## 25.2 Uniformity caveat

If old parent had one crop across whole field, inheritance is straightforward.

If historical spatial crop use is unknown:

```text
child history = inherited with spatial uncertainty
```

## 25.3 Field merge

Two parent fields may have different crop histories for the same calendar year.

Merged field gets:

```text
MULTI_SPATIAL_HISTORY
```

not:

```text
choose one
average crop
```

Whole-field simple sequence may become unresolved for earlier years.

---

# 26. DATA GAPS / DATA OWNERS

## 26.1 Current gaps

### `DG-ROT-01 · BOTANICAL_FAMILY_AUTHORITY`

Current crop canon file lacks botanical family.

Need:

```text
crop taxonomy carrier in Data Foundation
```

### `DG-ROT-02 · HOST_GROUP_REGISTRY`

Need accepted versioned host-group membership data.

### `DG-ROT-03 · UNKNOWN_YEAR SEMANTICS IN CANONICAL INPUT`

Current Rotation Engine has strong unknown-year smoke behavior, but Field Factor MEM_A needs same explicit calendar-slot contract.

### `DG-ROT-04 · CROP_ROLE`

Future cover/double-crop records need role identity.

### `DG-ROT-05 · LINEAGE SPLIT/MERGE`

Need Field identity lineage carrier.

### `DG-ROT-06 · HISTORY COVERAGE`

Coverage must be explicit, not inferred from array length.

## 26.2 Data Owners

### Crop episode facts

```text
Field History / Execution / Data Foundation
```

### Crop identity / taxonomy

```text
Data Foundation
```

### Host-group mapping

```text
Data Foundation + Protection/Rotation research authority
```

### Interpretation rules

```text
Rotation Engine / Method Owner
```

MEM_A does not own them.

---

# 27. GOLDEN CASES

## GC-ROT01 · clean 8-year sequence

Input:

```text
2018 wheat
2019 sunflower
2020 maize
2021 rapeseed
2022 wheat
2023 sunflower
2024 maize
2025 rapeseed
```

Expected:

```text
8 known calendar slots
4 crops
crop counts 2/2/2/2
H_crop = ln(4)
effective crops = 4
top crop share = 25%
max crop run = 1
```

No:

```text
DIVERSE_SUPPORTS
```

---

## GC-ROT02 · all same crop

8 years wheat.

Expected facts:

```text
unique crops = 1
H = 0
effective = 1
top share = 100%
max crop run = 8
adjacent repeat events = 7
```

No persistent:

```text
BAD_ROTATION
```

---

## GC-ROT03 · family repetition hidden by crop diversity

```text
wheat → barley → maize
```

Expected:

```text
3 unique crops
0 same-crop repeats
Poaceae family run = 3
```

No claim that family run is harmful until a mechanism reads it.

---

## GC-ROT04 · unknown predecessor

History through 2025, planning year 2027, 2026 unknown.

Expected:

```text
immediate predecessor year = 2026
PREDECESSOR_UNKNOWN_YEAR
last known crop 2025 retained separately
```

No substitution.

---

## GC-ROT05 · unknown year not fallow

Blank 2023 data.

Expected:

```text
UNKNOWN_YEAR
```

Forbidden:

```text
FALLOW
```

---

## GC-ROT06 · confirmed fallow

Documented fallow 2023.

Expected:

```text
FALLOW_CONFIRMED
```

not UNKNOWN.

---

## GC-ROT07 · crop raw known, ID unknown

```text
cropRaw = "зернова"
cropId = null
```

Expected:

```text
slot is known agricultural episode
crop identity partial
crop repeat metrics may be UNKNOWN
```

---

## GC-ROT08 · cover crop

Main maize + cover crop.

Expected:

```text
primary sequence crop = maize
cover episode retained separately
```

No artificial extra crop in main Shannon.

---

## GC-ROT09 · double crop

Two actual primary/commercial episodes in one calendar year.

Expected:

```text
MULTI_EPISODE
```

No silent selection without rule.

---

## GC-ROT10 · crop return exact

```text
sunflower 2019
wheat 2020
maize 2021
wheat 2022
sunflower 2023
```

Expected:

```text
sunflower gap = 4
exact=true
```

---

## GC-ROT11 · censored return interval

```text
sunflower 2019
UNKNOWN 2021
sunflower 2023
```

Expected:

```text
known endpoint gap=4
exact=false
unknown_years_inside=[2021]
```

No exact minimum claim.

---

## GC-ROT12 · unknown year can preserve proven short-return concern

Known occurrence itself is already too recent relative to downstream rule.

Expected:

risk mechanism may remain active with:

```text
exact=false
```

---

## GC-ROT13 · unknown year prevents safe conclusion

Known last occurrence appears old enough, but intervening year unknown.

Expected downstream:

```text
NOT_ASSESSED / UNKNOWN
```

not safe.

---

## GC-ROT14 · transition across unknown

```text
wheat 2022
UNKNOWN 2023
sunflower 2024
```

Expected:

```text
no exact wheat→sunflower transition event
```

---

## GC-ROT15 · family mapping missing

Crop known, family not mapped.

Expected:

```text
crop metrics remain
family metrics partial/unknown
```

---

## GC-ROT16 · mapping version changes

Family identity corrected.

Expected:

```text
RECALCULATE
→ CANDIDATE
```

not silent historical rewrite.

---

## GC-ROT17 · host group overlaps

Crop belongs to host groups H1 and H2.

Expected:

two memberships.

No assumption they form mutually exclusive categories.

---

## GC-ROT18 · no host Shannon

Acceptance rejects generic Shannon across overlapping host groups.

---

## GC-ROT19 · crop share with unknown years

8-year window, 5 known slots, maize count 3.

Expected:

```text
known share=60%
window lower bound=37.5%
coverage=62.5%
```

No “maize share of rotation =60%” without qualifier.

---

## GC-ROT20 · Shannon partial coverage

H computed on known slots.

Expected:

coverage shown separately.

No imputed unknown crop.

---

## GC-ROT21 · same-crop repeat vs short-return lineage

Immediate crop repeat and short interval feed one RETURN pressure.

No double penalty.

---

## GC-ROT22 · MEM_A host history + MEM_B disease

Can strengthen one biological mechanism.

No automatic two independent forces.

---

## GC-ROT23 · no disease from host history alone

Repeated Sclerotinia-host crops, but no MEM_B evidence.

Expected:

```text
host-continuity context available
disease pressure NOT OBSERVED/NOT PROVEN
```

---

## GC-ROT24 · no positive diversity force

5 unique crops, high H.

Expected:

```text
descriptor only
```

no SUPPORTS.

---

## GC-ROT25 · predecessor matrix belongs downstream

MEM_A exposes predecessor.

It does not run “good/avoid” matrix.

---

## GC-ROT26 · required return interval belongs downstream

MEM_A stores observed gap.

It does not store:

```text
required 7 years
```

as Field fact.

---

## GC-ROT27 · full interval list preserved

Three sunflower occurrences.

Expected:

all interval events retained.

No reduction to one min value only.

---

## GC-ROT28 · minimum interval with unknown elsewhere

At least one exact 4-year gap exists but another history section is unknown.

Expected:

```text
minimum confirmed exact gap may be 4
global true minimum completeness = PARTIAL
```

No claim that 4 is actual global min.

---

## GC-ROT29 · field split

Historical parent sequence inherited to two children with lineage.

No duplicate “independent observations”.

---

## GC-ROT30 · field merge

Parent histories conflict in same year.

Expected:

```text
MULTI_SPATIAL_HISTORY / unresolved whole-field sequence
```

not arbitrary winner.

---

## GC-ROT31 · planned future crop

Planned crop not yet executed.

Expected:

not included in persistent MEM_A.

---

## GC-ROT32 · executed crop

Plan later proven seeded/established through accepted execution evidence.

Expected:

becomes eligible historical crop episode.

---

## GC-ROT33 · no hidden rotation score

Acceptance rejects:

```text
Shannon
+ effective crops
+ family share
+ repeats
+ return interval
→ ROTATION SCORE
```

---

## GC-ROT34 · no severity→integer in MEM_A

No mapping:

```text
repeat=3 points
family concentration=2 points
```

---

## GC-ROT35 · same history, different candidate

Persistent MEM_A identical.

Layer-2 forces differ by candidate.

This proves compass/reostat separation.

---

# 28. IMPLEMENTATION DELTA VS LIVE RUNTIME

## 28.1 Live runtime today

Current `fieldFactor.ts` does:

```text
seasons sorted by year
crops = cropRaw list
repeats = count adjacent same crop
uniqueCrops = Set(crops).size
```

Then emits exactly one state:

```text
if repeats >0:
  ROTATION_REPEAT_PRESENT
else if uniqueCrops <=2:
  ROTATION_NARROW
else:
  ROTATION_DIVERSE
```

Direction:

```text
repeat → CONSTRAINS
otherwise → SUPPORTS
```

Causal text:

```text
crop alternation
→ common inoculum accumulation
→ depletion under one profile
```

## 28.2 Defects

### D1 — normative judgement in memory

`NARROW / DIVERSE` is not a fact-only state.

### D2 — positive force from diversity

`DIVERSE → SUPPORTS` violates Owner decision.

### D3 — same-crop repeat becomes automatic CONSTRAIN

Repeat itself is a fact; agronomic consequence is candidate/mechanism dependent.

### D4 — unknown-year structure not represented in MEM_A

Array sorting is not a calendar-slot model.

### D5 — `cropRaw` identity only

No per-slot governed crop identity/family mapping in MEM_A.

### D6 — no family facet

Current Field Factor loses the family structure already calculated in v0.1 workbook.

### D7 — no host-group facet

### D8 — no return interval event list

### D9 — no interval censoring

### D10 — no shares

### D11 — no Shannon/effective descriptors

### D12 — no transition facts

### D13 — no coverage

### D14 — no split/merge lineage

## 28.3 Important existing live asset to preserve

`rotation.ts` + `rotationUnknownYear.smoke.ts` already contain a stronger rule:

```text
UNKNOWN YEAR reaches reasoning
```

and:

```text
last known crop is not predecessor
```

Signal 10 must **reuse that semantic contract**, not invent a second unknown-year dialect.

## 28.4 Downstream seam already exists

`cropFitFromRotation.ts` already separates:

- return pressure;
- predecessor compatibility;
- shared inoculum;
- residue.

It explicitly places monoculture / short return in one return-pressure lineage.

Preserve that anti-double-count seam.

## 28.5 Return interval numeric fit

`cropFitScoring.ts` currently uses:

```text
gapYears / minReturnYears
```

within the return-interval mechanism.

Signal 10 does not accept/reject the whole crop comparator here.

But it fixes the input responsibility:

```text
MEM_A owns gapYears / exactness / censoring
Rotation rule owns minReturnYears
Mechanism owns fit/force
```

This separation is canonical.

---

# 29. ГОСПОДАРСТВО-ПІЛОТ v0.1 → EXPECTED v0.2 DELTA

## 29.1 Current v0.1 facts

Current `Rotation_Memory` workbook has:

```text
21 fields
8 known seasons each
2018–2025
```

All 21 are labelled:

```text
DIVERSE_SEQUENCE_OBSERVED
```

This is already less harmful than runtime `DIVERSE / SUPPORTS`, but still collapses useful structure.

## 29.2 Unique crop count

Across 21 fields:

```text
5 unique crops → 12 fields
4 unique crops → 9 fields
```

## 29.3 Same-crop consecutive runs

Current v0.1:

```text
max consecutive crop run = 1
for all 21 fields
```

Therefore:

```text
0 confirmed same-crop adjacent repeat events
```

under current 8-year dataset.

This is a fact.

It is not a positive force.

## 29.4 Crop Shannon H

Current values form only three patterns:

```text
H = 1.559581... → 12 fields
H = 1.386294... → 5 fields
H = 1.320888... → 4 fields
```

Effective crop numbers:

```text
4.756828... → 12
4.000000... → 5
3.746748... → 4
```

These are useful descriptors.

They should not become tiers of rotation quality.

## 29.5 Family structure reveals information hidden by crop diversity

Current family top share:

```text
62.5% → 16 fields
50.0% → 5 fields
```

In current workbook, the dominant botanical family is Poaceae.

So:

```text
high crop-name diversity
```

coexists with:

```text
family concentration
```

This is exactly why `DIVERSE_SEQUENCE_OBSERVED` is insufficient.

## 29.6 Family Shannon / effective family number

Derived from existing v0.1 family counts:

For `5 Poaceae / 2 Asteraceae / 1 Brassicaceae`:

```text
H_family ≈ 0.900256
effective families ≈ 2.460233
```

16 fields.

For `4 / 2 / 2`:

```text
H_family ≈ 1.039721
effective families ≈ 2.828427
```

5 fields.

These are **NEW DERIVATIONS FROM EXISTING WORKBOOK COUNTS**, mathematically deterministic.

They are allowed as v0.2 descriptors after family taxonomy provenance is formalized.

## 29.7 Expected v0.2 top-level output

Instead of:

```text
21 × DIVERSE_SEQUENCE_OBSERVED
```

expect:

```text
21 × SEQUENCE_OBSERVED
```

plus machine facets:

- crop counts;
- family counts;
- crop/family H;
- effective numbers;
- shares;
- repeat events/runs;
- return interval events;
- coverage;
- predecessor;
- host mapping readiness.

No field gets a GOOD/BAD rotation state.

---

# 30. SOURCE / AUTHORITY NOTES

## Project-derived facts

### Live `fieldFactor.ts`

Supports:

- current three-way state;
- current `repeats`;
- current `uniqueCrops`;
- current positive/negative direction defect.

### Live `rotationUnknownYear.smoke.ts`

Supports canonical unknown-year discipline:

- immediate predecessor is calendar `planningYear-1`;
- unknown year is not replaced by last known crop;
- unknown can block a “safe” conclusion;
- known recent occurrence can still prove a short-return concern under censoring.

### Live `rotation.ts`

Supports:

- noncompensatory rotation axes;
- normative return rules live outside Field Factor;
- UNKNOWN ≠ SAFE;
- required interval is rule data.

### Live `cropFitFromRotation.ts`

Supports:

- separate mechanism lineages;
- same-crop monoculture / short-return should not become duplicate pressure.

### Live `cropFitScoring.ts`

Supports:

- actual observed gap and normative min interval are different inputs;
- mechanism-local numeric ratio exists downstream.

### ГОСПОДАРСТВО-ПІЛОТ v0.1 workbook

Supports:

- Shannon H;
- effective crop number;
- top crop share;
- max consecutive repeat;
- family top share;
- crop counts;
- family counts;
- min known return intervals;
- 21/21 current state collapse.

## Standard mathematics

Shannon entropy and effective number:

```text
H = -Σ p ln p
N_eff = exp(H)
```

are mathematical descriptors.

No external agronomic authority is needed to calculate them.

Agronomic meaning is intentionally **not assigned by MEM_A**.

---

# 31. ACCEPTANCE VERDICT

`MEM_A_ROTATION_PATTERN` final v1 is accepted as a **fact-only, calendar-explicit, identity-aware rotation memory signal** provided implementation respects all of the following:

1. MEM_A stores facts/structural derivatives only.
2. No GOOD/BAD rotation state.
3. No `DIVERSE = SUPPORTS`.
4. No `NARROW = CONSTRAINS`.
5. Same-crop repeat is a fact, not automatically a force.
6. Calendar slots are explicit.
7. Missing year becomes `UNKNOWN_YEAR`.
8. UNKNOWN year is not fallow.
9. Confirmed fallow is distinct.
10. Last known crop is not substituted for unknown immediate predecessor.
11. Planned crop is not persistent memory until accepted as actual.
12. Multi-crop years are not silently flattened.
13. Cover crop does not automatically inflate primary-rotation diversity.
14. Raw crop identity survives normalization.
15. Crop identity uncertainty is explicit.
16. Botanical family is separate from crop identity.
17. Botanical family mapping is versioned/provenanced.
18. Current crop canon lacking family is an explicit Data Gap.
19. Host groups are separate from botanical family.
20. Host groups may overlap.
21. No generic Shannon across overlapping host groups.
22. Crop counts/shares carry window and denominator.
23. Family counts/shares carry mapped denominator.
24. Unknown years do not vanish from denominator semantics.
25. Shannon H is a descriptor only.
26. Effective crop number is a descriptor only.
27. Family Shannon/effective number are descriptors only.
28. Transition counts use exact adjacent calendar slots.
29. No transition inferred across unknown year.
30. Adjacent repeat-event count and max-run length are separate.
31. Crop and family repeat structures are separate.
32. Full return interval event list is preserved.
33. Normative minimum return interval is not stored as Field fact.
34. Exact and censored return intervals are distinct.
35. Unknown year may prevent a “safe” return conclusion.
36. Known evidence may still establish a short-return concern under censoring.
37. Last-known occurrence carries exactness.
38. Host continuity does not prove biological pressure.
39. MEM_A and MEM_B can support one named mechanism without double voting.
40. Same-crop repeat and short return share one recurrence lineage when they are the same cause.
41. MEM_A does not duplicate MEM_C Protection Legacy.
42. No rotation score.
43. No weighted/averaged severity.
44. No severity→integer decision mapping inside MEM_A.
45. Force is generated only in named downstream mechanisms.
46. Candidate change does not recalculate persistent MEM_A.
47. Field split/merge preserves lineage and spatial uncertainty.
48. Historical source corrections use lifecycle, not silent overwrite.
49. Every derived metric is replayable from exact year-slot refs.
50. ГОСПОДАРСТВО-ПІЛОТ v0.2 must replace one collapsed `DIVERSE_SEQUENCE_OBSERVED` state with the complete fact bundle.

---

# 32. NEXT SIGNAL

Після Owner review:

# `SIGNAL 11 · MEM_B_DISEASE`

Головна межа наступного signal:

> **“record exists” ≠ observed disease pressure; “no record” ≠ absence; weather/host sequence ≠ observed disease.**

Треба буде розвести:

```text
OBSERVED
RECURRENT_OBSERVED
NO_POSITIVE_RECORD
NOT_OBSERVED_WITH_COVERAGE
MODELLED / PROXY PRESSURE
UNKNOWN
```

і окремо закрити:

- object identity;
- scouting coverage;
- positive vs zero/absence semantics;
- recurrence math;
- severity/star provenance;
- crop/host denominator;
- raw occurrence vs modelled pressure;
- MEM_A host sequence bridge;
- disease-specific local calibration;
- no generic disease score;
- exact implementation delta vs current `RECURRING_PRESSURE` runtime.
