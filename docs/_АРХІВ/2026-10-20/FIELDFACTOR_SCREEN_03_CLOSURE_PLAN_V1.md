# FIELDFACTOR · SCREEN 03 · CLOSURE PLAN V1

**Status:** WORKING / OWNER DIRECTION CAPTURED / NOT LOCKED  
**Date:** 2026-10-07  
**Scope:** Screen 03 · Фактор поля  
**Purpose:** close Screen 03 as a usable field-decision surface before moving to later screens.

---

## 1. Product end state

Screen 03 must let a consultant open one field and understand:

1. what is happening on the field;
2. where the strongest problems / constraints are;
3. what historical shortfall can be defensibly attributed;
4. what remains unattributed / unknown;
5. what future actions have a supported upside;
6. where zoning / precision management changes the address or cost of an action;
7. how strong the evidence is;
8. what goes next to Planning.

The existing radial **Гроші й рішення** view remains the primary one-field decision surface.

Future representations:

- **Field view** — one field, radial / drill-down;
- **Table view** — all fields, same metrics, sortable/filterable;
- **Map view** — one selected metric visualised spatially.

These are THREE VIEWS OF ONE CALCULATION TRUTH.

The table and map must not become separate calculation engines.

---

## 2. Existing radial model

The current Screen 03 radial interface contains large field-work directions, e.g.:

- Водний режим
- Культура / гібрид / норма
- Сівба
- Система живлення
- Ротація
- Захист
- Обробіток ґрунту
- Вапнування / ґрунтове середовище
- Точне управління

Internal structure may differ by direction.

Do not force every direction into the same agronomic substructure.

Example:

**Культура / гібрид / норма** may later need to stay one combined decision family rather than three independent tools.

That detailed decomposition is OPEN until its own evidence and planning seam are ready.

---

## 3. Three independent values on each direction

Each direction may carry three separate meanings.

### A. Severity / priority

The radial red signal from the centre answers:

> how serious / relevant is this direction for this field?

It is NOT historical money.

It may be high even when money is unknown.

### B. Historical minus

Where supported:

```
historical attributed loss
− UAH/ha
− UAH/field where area is valid
```

This must come only from the canonical historical loss ledger.

A diagnostic signal alone does not receive historical causal money.

### C. Future plus

Where supported:

```
future opportunity
+ UAH/ha
+ UAH/field where eligible area is valid
```

This is NOT automatically the mirror image of the historical minus.

The historical effect and future action effect are separate claims.

---

## 4. Missing numbers are valid

Not every direction will have both a minus and a plus.

Valid states include:

```
severity: HIGH
historical loss: NOT ESTABLISHED
future opportunity: NOT ESTABLISHED
```

or:

```
historical loss: NOT ESTABLISHED
future opportunity: +2 000…3 500 UAH/ha
```

or:

```
historical loss: −1 800 UAH/ha
future opportunity: NOT ESTABLISHED
```

MISSING ≠ ZERO.  
UNKNOWN ≠ SAFE.

The UI must not make absent evidence look like a zero effect.

---

## 5. Historical minus channel

Historical red numbers use the already approved historical money logic.

```
physical shortfall envelope
=
Σ valid booked Cause claims
+
UNATTRIBUTED
```

Rules:

- no forced distribution to 100% named causes;
- no double counting;
- no cascade duplication;
- no money for indicator/state/signal merely because it is present;
- the same effect claim cannot be booked twice.

Each booked cause must have a presentation owner so the radial UI knows where to show it.

Example:

```
cause.phosphorus_limitation
→ Система живлення

cause.water_stress
→ Водний режим
```

Presentation ownership does NOT change causal ownership.

---

## 6. Future opportunity has at least two economic channels

### Channel 1 · YIELD UPSIDE

Already compatible with PREPLANNING_GROSS:

```
conditional ΔY [t/ha]
× current same-crop reference price [UAH/t]
=
gross yield opportunity [UAH/ha]
```

Possible examples:

- sowing timing;
- hybrid / crop fit;
- nutrient correction;
- liming;
- supported rotation response;
- other action-specific responses.

This is gross opportunity, not final net profit.

### Channel 2 · SPATIAL COST AVOIDANCE

Required for **Точне управління** and other spatially targetable actions.

Concept:

```
uniform variable cost
− targeted / zonal variable cost
=
spatial cost-avoidance opportunity
```

Example:

Field = 62 ha.  
Action is agronomically needed only on 18 ha.

```
uniform action area = 62 ha
targeted action area = 18 ha
avoidable area = 44 ha
```

If the action cost per hectare / rate is authoritative:

```
precision opportunity
=
cost of unnecessary uniform treatment avoided
```

For variable-rate cases:

```
uniform cost
=
field_area × uniform_rate × unit_cost

zonal cost
=
Σ(zone_area × zone_rate × unit_cost)

spatial cost avoidance
=
uniform cost − zonal cost
```

IMPORTANT:

The yield response belongs to the agronomic action.

The cost avoidance created by addressing the action only where needed belongs to **Точне управління**.

Do not book the same benefit twice.

---

## 7. Precision management boundary

The existence of zones means:

> the action may be spatially addressable.

Zones alone do NOT automatically create money.

A numeric precision-management plus requires all relevant pieces:

- real zone geometry / eligible area;
- meaningful within-field difference for the action;
- action that can actually be varied spatially;
- valid rate / intensity or treatment/no-treatment rule;
- authoritative variable cost where cost avoidance is calculated.

Without those:

```
PRECISION_ADDRESSABLE = YES
MONEY = NOT ESTABLISHED
```

This distinction is mandatory.

---

## 8. Future opportunities are not automatically additive

Alternative or interacting actions MUST NOT be summed by default.

Example:

```
hybrid change      + ...
sowing date        + ...
seeding rate       + ...
```

does NOT imply:

```
TOTAL = sum(all three)
```

The radial parent direction may instead show:

```
3 supported scenarios
best supported range ...
```

or another non-additive summary.

Additivity requires explicit evidence of non-overlap.

The same rule applies to spatial + agronomic effects.

---

## 9. Drill-down format

Opening a direction should eventually reveal concrete addresses.

Example: **Система живлення → P**

```
STATE
8.5 mg/kg · low · measured

HISTORICAL
−1 150 UAH/ha
or NOT ESTABLISHED

FUTURE
+0.18…0.37 t/ha
+1 600…3 300 UAH/ha

AREA
field: 62 ha
eligible / zonal: 18 ha, where valid

EVIDENCE
origin / strength / transferability

READINESS
money eligible / diagnostic only / blocked

NEXT STEP
Planning → Nutrition
```

Every direction may use a different agronomic internal decomposition, but the decision language stays consistent.

---

## 10. One backend truth for radial, table and map

The UI must consume structured results rather than calculate them.

Minimum long-form decision payload concept:

```
farm_id
canonical_field_id
area_ha

crop
season

presentation_level
direction_id
factor_id
cause_id
action_id

metric_id
value
unit
sign
status

historical_loss_uah_ha
historical_loss_uah_field

yield_opportunity_low_uah_ha
yield_opportunity_central_uah_ha
yield_opportunity_high_uah_ha

spatial_cost_avoidance_uah_ha
spatial_cost_avoidance_uah_field

eligible_area_ha
spatial_support

money_eligible
evidence_origin
evidence_strength
confidence

method_version
snapshot_id
calculated_at
```

Not every row carries every field.

Null / unknown stays explicit.

---

## 11. Future table view

The future table is a multi-field view of the same truth.

Primary grain:

```
one row = one field
```

Primary grouped columns may follow the radial directions.

A compact direction cell may show:

```
− historical loss
+ future opportunity
evidence/readiness state
```

The table should support drill-down level changes, e.g.:

```
Напрямки
Фактори
Дії
```

Exact table UX is LATER.

Do not build it before Screen 03 field view is accepted.

---

## 12. Future map view

The future map answers ONE spatial question at a time.

Examples:

```
P historical attributed loss
P future gross opportunity
water-stress historical loss
sowing-timing opportunity
precision cost avoidance
unattributed historical loss
reference money readiness
```

Map rule:

```
SELECT metric
→ colour / symbolise fields
→ click field
→ open the same Screen 03 dossier
```

The map MUST NOT aggregate or recalculate a different answer.

---

## 13. Closure sequence

### 03-A · Physical result foundation

Current dependency: PR #44 R1.

Must finish:

- canonical field entity;
- target-safe type;
- defensible attainable reference;
- signed deviation;
- shortfall / outperformance;
- reference readiness / money eligibility.

NO historical red money before this is accepted.

### 03-B · Farm price authority

Implement farm-scoped Consultant / Farm Settings for:

- same-crop current price;
- date;
- source;
- VAT status;
- price basis;
- version/snapshot.

No silent crop substitution.

### 03-C · Historical loss ledger

Connect valid historical Cause claims to the physical shortfall envelope.

Output:

- attributed historical loss;
- UNATTRIBUTED residual;
- presentation owner;
- evidence / readiness.

This feeds radial red minus values.

### 03-D · Future yield opportunity

Build the action-response registry / Decision Case seam.

Output where supported:

- conditional ΔY;
- horizon;
- low/central/high where supported;
- same-crop price;
- gross opportunity;
- eligible area;
- evidence / transferability / risk.

This feeds green yield-upside values.

### 03-E · Spatial opportunity / precision management

Extend future opportunity economics with the explicitly separate channel:

```
SPATIAL COST AVOIDANCE
```

Required seams:

- zone / eligible-area truth;
- action spatial addressability;
- variable-rate or treatment/no-treatment rule;
- authoritative action variable cost where money is calculated;
- no double count with yield upside.

This feeds **Точне управління**.

### 03-F · Presentation aggregation

Create one deterministic presentation layer:

```
Cause → direction
Action → direction
Spatial opportunity → Точне управління
```

It must:

- deduplicate;
- preserve non-additivity;
- expose not-established states;
- produce the same payload for radial/table/map.

### 03-G · Final Screen 03 radial implementation

Fill the existing **Гроші й рішення** radial view with:

- severity;
- historical minus where supported;
- future plus where supported;
- drill-down to concrete addresses;
- evidence/readiness;
- next step.

No material redesign without Owner visual checkpoint.

---

## 14. Definition of Screen 03 DONE

Screen 03 is considered closed when the consultant can open any field and:

1. see all agreed work directions;
2. see severity / priority;
3. see historical minus where defensible;
4. see UNATTRIBUTED / NOT ESTABLISHED honestly where not defensible;
5. see future plus where a supported action exists;
6. see precision-management plus where spatial cost avoidance is supported;
7. drill into the exact factor/action behind the number;
8. see evidence / confidence / readiness;
9. see eligible area where spatially supported;
10. pass the direction to Planning without Screen 03 pretending to be final prescription;
11. obtain the same numbers later in the table and map without recalculation.

It is NOT required that every direction has both a red and green number.

It IS required that every shown number has one traceable calculation owner.

---

## 15. Explicitly not decided here

This working plan does NOT finalise:

- the internal decomposition of complex families such as Culture × Hybrid × Seeding Rate;
- final additive rules for interacting future actions;
- final prescription logic;
- final nutrient rates;
- final product / active ingredient / machine choice;
- final Screen 03 visual composition beyond the Owner-described radial behaviour;
- the detailed table UX;
- the detailed map UX.

Those remain separate bounded decisions.

---

## 16. Working principle

Close Screen 03 by building the smallest number of shared calculation seams necessary for a real consultant decision.

Do not close it by producing documentation for every future possibility.

**One truth · one calculation · multiple views.**
