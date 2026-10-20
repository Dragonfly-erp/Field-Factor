<!-- FieldFactor · копія джерела із серпневого хендофу Agroplace (24–26.08.2026). ЧЕРНЕТКА-ДЖЕРЕЛО, НЕ АВТОРИТЕТ: не є погодженням, контрактом чи порядком робіт. Ідентифікатори господарства-пілота замасковано. SHA-256 оригіналу: 7217374c5102ca83a5976ccc89139b7bcbb9a4fbe15a0ae4bacba161c7e42845. Опис теки — ЩО_ТУТ.md, перелік — ІНДЕКС.md. -->

# AGROPLACE · FIELD FACTOR v1
# SIGNAL 09 · `CORE_E_OPERABILITY`
## Inherent field operability: access, geometry, obstacles, recurrent wet trafficability, field-caused delays, operation-specific semantics, evidence hierarchy та firewall від farm-resource logistics

**Дата:** 2026-08-25  
**Статус:** `FINAL v1 WORKING CONTRACT · OWNER-RESOLUTION ALIGNED · READY FOR OWNER REVIEW`  
**Порядок:** дев’ятий із 16 Signal Contracts  
**Top-level:** `FIELD_CORE / CORE_E / CORE_E_OPERABILITY`  
**Milestone:** останній `FIELD_CORE` Signal Contract  
**Не є runtime authorization:** реалізація після Final Signal Registry + Method/Parameter Registry + ГОСПОДАРСТВО-ПІЛОТ v0.2 validation.

---

# 0. ГОЛОВНИЙ ВЕРДИКТ

`CORE_E_OPERABILITY` у Field Factor v1 — це **не “складність поля”, не logistics score і не оцінка того, чи господарство встигає виконувати роботи.**

Його канонічне питання:

> **Чи має саме це поле стійкі внутрішні фізичні або просторові властивості та повторювані field-caused patterns, які обмежують доступ або виконання конкретних класів польових операцій?**

Final v1:

```text
CORE_E_OPERABILITY
├─ ACCESS / ENTRY
├─ HEADLAND / TURNING SPACE
├─ FIELD-GEOMETRY CONSTRAINTS
├─ PERMANENT / SEMI-PERMANENT OBSTACLES
├─ WET TRAFFICABILITY PATTERN
├─ RECURRENT IMPASSABILITY PATTERN
├─ FIELD-CAUSED OPERATION DELAY PATTERN
├─ POST-RAIN ENTRY-LAG EVIDENCE (optional when data exist)
├─ OPERATION-SPECIFIC APPLICABILITY
├─ SOURCE / PROVENANCE / COVERAGE
├─ SHARED LINEAGE
└─ UNKNOWN / DATA GAPS
```

### Головна межа

До `CORE_E` входить:

```text
FIELD-CAUSED, PERSISTENT OR RECURRENT
```

Не входить:

```text
FARM-CAUSED
CURRENT WEATHER
CURRENT RESOURCE AVAILABILITY
COMMERCIAL / ECONOMIC PRIORITY
```

Тобто:

```text
один вузький міст у поле
→ CORE_E

після кожного серйозного дощу поле стабільно просихає пізніше за інші
→ CORE_E recurrent pattern, якщо доведено

сьогодні після 40 мм у поле не заїхати
→ Layer 2 current context

немає вільного трактора
→ Operations / farm resources

підрядник приїхав запізно
→ Operations / logistics

дорого ганяти комбайн на це поле
→ Economics / logistics

поле далеко від сушарки
→ Logistics, NOT CORE_E
```

### Абсолютна заборона

```text
DIFFICULT_FIELD
OPERABILITY_SCORE
FIELD_COMPLEXITY_SCORE
```

як універсальний агрономічний state або hidden score — **заборонені**.

---

# 1. ПИТАННЯ СИГНАЛУ

## 1.1 Канонічне машинне питання

```text
What intrinsic or recurrent field-caused physical constraints on access and execution
have been established for this Field, for which operation classes do they apply,
with what evidence, coverage, recurrence and uncertainty,
and under which current contexts do they become active?
```

## 1.2 Людською мовою

Signal має дозволити відповісти:

1. Скільки реальних в’їздів має поле?
2. Чи є вузький/нестабільний/крутий access point?
3. Чи є постійний міст, труба, канава, ворота або інша фізична межа?
4. Чи має поле вузькі necks, гострі кути, внутрішні islands або відокремлені частини?
5. Чи є headland/turning-space constraints?
6. Чи є mapped permanent obstacles?
7. Чи є повторювані wet-entry проблеми?
8. Чи є реально зафіксована impassability / rutting / aborted operation?
9. Чи це повторюється для тієї самої operation class?
10. Чи затримка була спричинена саме полем, а не відсутністю техніки/людей?
11. Чи є достатній denominator — ми реально спостерігали можливості операції?
12. Чи є лише terrain/wetness proxy?
13. Який consumer може це використати?
14. За яких current conditions constraint активується?
15. Що залишається UNKNOWN?

---

# 2. OWNERSHIP / BOUNDARY

## 2.1 Що належить `CORE_E`

### Intrinsic structural facts

- access point geometry;
- entrance count;
- entrance usable width;
- bridge/culvert/gate limits;
- permanent ditch/gully/barrier;
- field necks / narrow corridors;
- irregular/acute geometry;
- islands/obstacles;
- headland / turning-space geometry;
- permanent slope/access geometry.

### Recurrent field behavior

- repeated wet-entry limitation;
- repeated machine impassability;
- repeated severe rutting linked to this Field;
- repeated field-caused delay;
- recurring post-rain entry lag where measured;
- repeated operation-specific constraint.

### Declared fallback

```text
DECLARED_OPERABILITY_CONSTRAINT
```

with:

- author;
- reason;
- operation scope;
- spatial scope;
- confidence;
- review date.

## 2.2 Що НЕ належить `CORE_E`

### Farm resources

- number of tractors;
- number of sprayers;
- combine count;
- workers;
- driver availability;
- contractor availability;
- dryer capacity;
- storage capacity;
- fuel;
- spare parts;
- dispatching;
- farm workload;
- competing fields;
- queue position.

### Economics / commerce

- field margin;
- product cost;
- fuel cost;
- distance cost;
- contractor price;
- priority customer;
- supplier.

### Current context

- today’s rainfall;
- today’s soil moisture;
- forecast;
- current snow;
- current standing crop;
- exact current machinery choice.

### General management quality

- “manager is slow”;
- “farm usually starts late”;
- “operator does not like the field”.

---

# 3. WHY “OPERABILITY” IS OPERATION-SPECIFIC

A Field is not simply operable or inoperable.

The same Field can be:

```text
SPRAYING      → easy
SOWING        → limited after wet period
HARVEST       → difficult with heavy cart
FERTILIZATION → normal
TILLAGE       → difficult on one slope/neck
```

Therefore every consequential CORE_E constraint must carry:

```text
operation_scope
```

## 3.1 v1 operation classes

```text
GENERAL_ENTRY
TILLAGE
SOWING
FERTILIZATION
SPRAYING
HARVEST
IN_FIELD_TRANSPORT
OTHER
```

This is a stable classification vocabulary, not a score.

## 3.2 Machinery is context, not Field identity

A 4 m gate can be:

- passable for one machine;
- impossible for another.

Persistent CORE_E stores:

```text
ENTRY_USABLE_WIDTH = 4.0 m
```

Layer 2 compares it with:

```text
machine transport envelope
required clearance
turning geometry
operation
```

Do not store:

```text
ENTRY_BLOCKED
```

as universal truth unless the physical obstacle itself is universally impassable.

## 3.3 Equipment class can be evidence context

Historical event:

```text
combine class
sprayer class
tractor + implement
loaded grain cart
```

may be recorded to interpret what happened.

It does not become intrinsic Field Factor.

---

# 4. FOUR EVIDENCE FAMILIES — MUST STAY SEPARATE

Owner requirement is explicit: these four carriers cannot be merged into one “difficulty”.

## 4.1 `DECLARED_CONSTRAINT`

Example:

```text
"Після сильного дощу через східний в'їзд два дні не заходимо."
```

Carrier:

```yaml
evidence_kind: DECLARED
author:
declared_at:
reason:
operation_scope:
spatial_scope:
review_date:
confidence:
```

Legal v1 fallback:

```text
DECLARED_OPERABILITY_CONSTRAINT
```

This may influence decisions with bounded confidence.

It is not confirmed recurrent evidence.

## 4.2 `SPATIAL_TERRAIN_CANDIDATE`

Derived from:

- CORE_D slope;
- depression candidate;
- flow convergence;
- TWI;
- access geometry;
- polygon necks.

State:

```text
OPERABILITY_CONSTRAINT_CANDIDATE
```

It makes a mechanism relevant.

It does not prove actual delay or impassability.

## 4.3 `OPERATION_LOG_EVIDENCE`

Actual event fact:

```text
operation attempted
operation completed / aborted
entry succeeded / failed
start/end
rutting / slip / stop
reason code
machine class
weather/wetness context
operator observation
```

One event is an observation.

It is not automatically a recurrent Field property.

## 4.4 `CONFIRMED_RECURRENT_PATTERN`

A recurrent pattern requires:

```text
more than one temporally separated field event
+ operation/context comparability
+ coverage/denominator
+ field-caused attribution
+ alternative causes considered
```

There is **no universal “3 events = proven” rule**.

Exact evidence floor belongs to each mechanism and local calibration.

Semantic minimum:

```text
recurrent
→ cannot be one isolated episode
```

Maturity rises with:

- independent seasons;
- denominator;
- repeated causes;
- telemetry;
- manager confirmation;
- peer comparison;
- spatial repeatability.

---

# 5. THE CRITICAL DISTINCTION: FIELD-CAUSED DELAY VS FARM-CAUSED DELAY

A date difference is not operability evidence by itself.

Wrong:

```text
planned sowing 15 Apr
actual sowing 22 Apr
→ Field caused 7-day delay
```

Possible alternative causes:

- tractor busy;
- seed unavailable;
- staff unavailable;
- other field prioritized;
- rainfall affected entire farm;
- repair;
- contractor;
- crop decision changed.

## 5.1 Causal attribution state

Every delay/failed-operation observation needs:

```text
FIELD_CAUSE_CONFIRMED
FIELD_CAUSE_PROBABLE
CONFOUNDED
NON_FIELD_CAUSE
UNKNOWN_CAUSE
```

Only:

```text
FIELD_CAUSE_CONFIRMED
```

or governed repeated `FIELD_CAUSE_PROBABLE` evidence can become load-bearing CORE_E pattern.

## 5.2 Required cause taxonomy

Minimum:

```text
ACCESS_PHYSICAL
FIELD_WETNESS
FIELD_SOIL_BEARING
FIELD_SLOPE
FIELD_OBSTACLE
FIELD_GEOMETRY
FIELD_SURFACE_DAMAGE
WEATHER_FARM_WIDE
MACHINERY_UNAVAILABLE
LABOUR_UNAVAILABLE
INPUT_UNAVAILABLE
CONTRACTOR_DELAY
LOGISTICS
MANAGEMENT_PRIORITY
UNKNOWN
OTHER
```

This taxonomy exists to prevent resource failures from entering Field Factor.

---

# 6. DIRECT MEASUREMENTS / ATOMS

## 6.1 Access point atom

```yaml
access_point:
  access_id:
  geometry:
  field_id:
  source:
  assignment_origin:

  usable_width_m:
  surface_type:
  local_grade_pct:
  bridge_or_culvert:
  permanent_restriction:
  seasonal_restriction:

  evidence_kind:
  observed_at:
  uncertainty:
```

## 6.2 Geometry atom

From canonical CORE_D geometry:

- narrow neck width;
- minimum corridor width;
- isolated components;
- interior holes/islands;
- acute corners;
- perimeter/area;
- compactness descriptors;
- headland candidate geometry.

These remain geometry facts.

They do not become a universal field-shape score.

## 6.3 Obstacle atom

```yaml
obstacle:
  obstacle_id:
  type:
  geometry:
  permanence:
  source:
  observed_at:
  operation_scope:
  uncertainty:
```

Candidate types:

```text
DITCH
GULLY
POLE
TREE_LINE
ROCK
STRUCTURE
WATERCOURSE
EMBANKMENT
BRIDGE_LIMIT
POWER_INFRASTRUCTURE
OTHER
```

## 6.4 Operation event atom

```yaml
operation_event:
  event_id:
  field_id:
  operation_class:

  planned_window_ref:
  attempt_time:
  actual_start:
  actual_end:

  result:
    COMPLETED
    PARTIAL
    ABORTED
    NOT_STARTED

  access_result:
    PASS
    LIMITED
    FAIL
    NOT_APPLICABLE

  machine_context:
    machine_class:
    implement_class:
    loaded_state:
    ground_pressure_or_axle_context_if_known:

  field_condition:
    observed_wetness:
    rut_depth_cm:
    wheel_slip_pct:
    stuck_event:
    operator_note:

  cause_code:
  cause_attribution:
  evidence_refs:
  uncertainty:
```

Most fields can remain null initially.

`EMPTY > INVENTED`.

## 6.5 Coverage atom

To say “no recurrent constraint observed”, we need real coverage.

```yaml
operation_coverage:
  field_id:
  operation_class:
  period:
  eligible_events:
  observed_events:
  source_coverage:
```

Absence of a delay record without coverage is:

```text
NO_POSITIVE_RECORD / UNKNOWN
```

not:

```text
NO_OPERABILITY_PROBLEM
```

---

# 7. ACCEPTABLE PROXIES

## 7.1 CORE_D terrain

May nominate:

- steep access;
- lower wet position;
- depression;
- convergence corridor;
- narrow geometry.

Proxy state:

```text
OPERABILITY_CANDIDATE_BY_TERRAIN
```

Force ceiling without actual evidence:

```text
MODERATE
```

unless independent evidence strengthens it.

## 7.2 CORE_B water/drainage

Poor declared drainage or recurrent wetness can make trafficability mechanism applicable.

It does not itself prove:

```text
ENTRY_DELAY
```

## 7.3 CORE_A texture/structure

Fine texture, compaction/structure evidence and actual surface condition can inform trafficability.

Again:

```text
soil property
≠ operation failure
```

## 7.4 Remote sensing

Repeated optical/SAR wet-zone persistence may support:

```text
WET_TRAFFICABILITY_CANDIDATE
```

but satellite wetness is not machinery bearing-capacity measurement.

## 7.5 Machine telemetry

Potential future high-value evidence:

- GNSS path gaps;
- aborted passes;
- repeated detours;
- speed collapse;
- wheel slip;
- repeated rut tracks;
- entry wait;
- operation start lag.

Requires validated telemetry semantics.

---

# 8. FIELD TRAFFICABILITY IS TEMPORALLY CONDITIONAL

FAO AGROVOC defines soil trafficability around soil bearing capacity and explicitly notes that it is temporally dependent on soil moisture.

Therefore:

```text
TRAFFICABILITY TODAY
```

cannot be a fixed CORE_E state.

CORE_E stores:

```text
RECURRENT_TRAFFICABILITY_PATTERN
```

Current decision uses:

```text
persistent pattern
× current moisture/weather
× machine context
× operation
→ active operability force
```

## 8.1 Wet soil is a context trigger

Extension evidence consistently shows:

- wet soils reduce machinery mobility/workability;
- heavy traffic on wet soils increases compaction/rutting risk;
- texture/structure affect the result.

This supports the mechanism.

It does **not** supply a universal soil-moisture threshold for AgroPlace v1.

## 8.2 No universal “field capacity = cannot enter” gate

Real farms often operate under suboptimal conditions.

Owner position is explicit in the wider product:

> wet trafficability is a risk/context question, not an automatic theoretical gate.

Therefore:

```text
soil at/near field capacity
→ trafficability/compaction mechanism becomes stronger
```

not automatically:

```text
BLOCK
```

unless actual operation/machine/safety contract establishes physical impossibility.

---

# 9. FACETS / STATES

# 9.1 `ENTRY_ACCESS`

Possible states:

```text
ENTRY_CONSTRAINT_CONFIRMED
ENTRY_CONSTRAINT_DECLARED
ENTRY_CONSTRAINT_CANDIDATE
ENTRY_NO_CONSTRAINT_OBSERVED_WITH_COVERAGE
ENTRY_UNKNOWN
```

Underlying facts remain measurable.

## 9.2 `HEADLAND_CONSTRAINT`

```text
HEADLAND_GEOMETRY_AVAILABLE
HEADLAND_CONSTRAINT_CONFIRMED
HEADLAND_CONSTRAINT_DECLARED
HEADLAND_CONSTRAINT_CANDIDATE
HEADLAND_UNKNOWN
```

No “good headland score”.

## 9.3 `GEOMETRY_CONSTRAINT`

```text
GEOMETRY_CONSTRAINT_CONFIRMED
GEOMETRY_CONSTRAINT_DERIVED
GEOMETRY_CONSTRAINT_UNKNOWN
```

Examples:

- narrow neck;
- disconnected section;
- acute corner;
- unusable corridor.

## 9.4 `OBSTACLE_CONSTRAINT`

```text
PERMANENT_OBSTACLE_CONFIRMED
OBSTACLE_DECLARED
OBSTACLE_CANDIDATE
OBSTACLE_UNKNOWN
```

## 9.5 `WET_TRAFFICABILITY_PATTERN`

```text
WET_TRAFFICABILITY_RECURRENT_CONFIRMED
WET_TRAFFICABILITY_RECURRENT_OBSERVED
WET_TRAFFICABILITY_DECLARED
WET_TRAFFICABILITY_CANDIDATE
NO_RECURRENT_WET_LIMITATION_OBSERVED_WITH_COVERAGE
WET_TRAFFICABILITY_UNKNOWN
```

## 9.6 `IMPASSABILITY_PATTERN`

```text
RECURRENT_IMPASSABILITY_CONFIRMED
RECURRENT_IMPASSABILITY_OBSERVED
ISOLATED_IMPASSABILITY_EVENT
DECLARED_IMPASSABILITY
IMPASSABILITY_UNKNOWN
```

## 9.7 `OPERATION_DELAY_PATTERN`

Per operation class:

```text
FIELD_DELAY_RECURRENT_CONFIRMED
FIELD_DELAY_RECURRENT_OBSERVED
FIELD_DELAY_DECLARED
FIELD_DELAY_ISOLATED
NO_FIELD_DELAY_OBSERVED_WITH_COVERAGE
FIELD_DELAY_UNKNOWN
```

## 9.8 `POST_RAIN_ENTRY_LAG`

Optional when enough events exist:

```text
ENTRY_LAG_DISTRIBUTION_AVAILABLE
ENTRY_LAG_RELATIVE_VERY_LOW
ENTRY_LAG_RELATIVE_LOW
ENTRY_LAG_RELATIVE_MID
ENTRY_LAG_RELATIVE_HIGH
ENTRY_LAG_RELATIVE_VERY_HIGH
ENTRY_LAG_UNKNOWN
```

This metric is operation/context-specific and always carries:

```text
reference_set
rain_event definition
operation_class
machine class/context
separation_confidence
```

No whole-field operability tier.

---

# 10. METHODS / PARAMETERS

Required Method Registry entries:

```text
OPE-M01  operation-class taxonomy
OPE-M02  field-vs-farm cause taxonomy
OPE-M03  access-point evidence
OPE-M04  entry usable-width measurement
OPE-M05  geometry-constraint derivation
OPE-M06  headland geometry
OPE-M07  obstacle registry
OPE-M08  operation-event schema
OPE-M09  operation coverage
OPE-M10  recurrence evidence contract
OPE-M11  cause-attribution contract
OPE-M12  wet-trafficability pattern
OPE-M13  impassability pattern
OPE-M14  field-caused delay pattern
OPE-M15  post-rain entry lag
OPE-M16  declared fallback
OPE-M17  terrain candidate mapping
OPE-M18  machinery-context interface
OPE-M19  current-wetness Layer-2 interface
OPE-M20  relative-group mapping
OPE-M21  separation confidence
OPE-M22  local calibration
OPE-M23  force mapping
OPE-M24  lifecycle / review expiry
```

## 10.1 No universal numeric threshold table in persistent Field Factor

We do not invent:

```text
entry width < 5 m = bad
headland < 20 m = bad
slope > 5% = difficult
delay > 2 days = strong
```

because all of these depend on:

- operation;
- machinery;
- safety clearance;
- context;
- local practices.

Numbers are stored raw.

Mechanisms compare them later.

---

# 11. MATURITY

## 11.1 Direct structural constraint

Mapped bridge/gate/ditch/obstacle:

```text
PROVEN / HIGH evidence
```

if geometry/identity is confirmed.

One direct observation can prove a permanent physical fact; recurrence is not required.

## 11.2 Declared constraint

```text
DECLARED_OPERABILITY_CONSTRAINT
maturity = PARTIAL / PROVISIONAL_LOCAL
```

Required:

- author;
- reason;
- operation scope;
- review date.

Can affect decisions.

Cannot hard-BLOCK by default unless an independently verifiable physical impossibility is named.

## 11.3 Spatial/terrain candidate

```text
DERIVED / PROXY
```

Can affect with force ceiling.

Does not become confirmed operability.

## 11.4 One operation event

```text
OBSERVED_EVENT
```

not recurrent state.

## 11.5 Recurrent pattern

Maturity depends on:

- repetition;
- coverage;
- context comparability;
- cause attribution;
- source quality.

No universal event count.

## 11.6 No negative record

Without coverage:

```text
UNKNOWN
```

With real repeated coverage:

```text
NO_RECURRENT_CONSTRAINT_OBSERVED_WITH_COVERAGE
```

This is still not eternal SAFE.

---

# 12. SHARED LINEAGE / DOUBLE COUNTING

## 12.1 `CORE_D → CORE_E`

Terrain is upstream.

Example:

```text
depression/TWI
→ wet trafficability mechanism
→ repeated operation outcome
```

Do not produce:

```text
TWI CONTRA
+
depression CONTRA
+
CORE_E wet delay CONTRA
```

as three votes.

### Correct

Terrain and operation outcome are:

```text
causal carrier + validating outcome evidence
```

for one mechanism.

Observed outcome can increase maturity/force confidence.

It does not create an extra independent negative.

## 12.2 `CORE_B → CORE_E`

Drainage/water behavior may explain wet-entry pattern.

Same rule:

```text
poor drainage
+
wet-entry recurrence
```

are not automatically two votes inside the same trafficability task.

## 12.3 `CORE_A → CORE_E`

Texture/structure/compaction can affect bearing and rutting.

If wet-soil structure mechanism already consumes these atoms, no duplicate penalties.

## 12.4 Generic delay must not stack on its cause

If:

```text
ENTRY_CONSTRAINT
```

causes a harvest delay, do not count:

```text
ENTRY penalty
+
GENERIC DELAY penalty
```

in the same operation decision.

`OPERATION_DELAY_HISTORY` is primarily **outcome/validation evidence** unless no more specific cause is established.

## 12.5 One obstacle, many operations

Same obstacle can affect:

- sowing;
- spraying;
- harvest.

This is one obstacle identity with multiple consumer bindings.

Not three independent obstacles.

---

# 13. CONTEXTUAL MECHANISMS / “ЩУПАЛЬЦЯ”

# 13.1 `ENTRY_FEASIBILITY`

Inputs:

```text
entry usable width / geometry
+ permanent obstacle
+ machine transport envelope
+ required safety clearance
+ operation
```

Outputs:

```text
INACTIVE
MINIMAL
WEAK
MODERATE
STRONG
VERY_STRONG
EXTREME
BLOCK
```

### Hard gate

A verified physical impossibility may legitimately produce:

```text
BLOCK
```

Example:

```text
verified bridge load/width
< required machine envelope
```

This is not a score.

It is a direct physical gate.

## 13.2 `HEADLAND_TURNING_CONSTRAINT`

Inputs:

```text
usable headland geometry
+ corner geometry
+ machine turning envelope
+ operation
```

May affect:

- overlap;
- missed area;
- maneuver count;
- execution complexity.

No universal field penalty.

## 13.3 `WET_TRAFFICABILITY_CONTEXT`

Inputs:

```text
recurrent wet-trafficability pattern
+ current wetness/rain
+ CORE_B drainage/water
+ CORE_D depression/TWI
+ CORE_A texture/structure
+ machine class / ground load
+ operation
```

This is the main reostat mechanism.

### Key rule

Current rain/moisture changes the **active force**.

It does not recalculate persistent CORE_E.

## 13.4 `FIELD_CAUSED_TIMING_TENSION`

Inputs:

```text
confirmed recurrent field delay pattern
+ operation
+ current decision window
+ crop phase / agronomic deadline
```

Example:

```text
2-day delay
```

may be:

- irrelevant for one operation;
- severe near a critical sowing/protection window.

Therefore delay duration has no universal force.

## 13.5 `OBSTACLE_EXECUTION_CONSTRAINT`

Inputs:

```text
obstacle geometry
+ operation path
+ machine
```

Can be local/zone-specific.

## 13.6 `GEOMETRY_EXECUTION_CONSTRAINT`

Inputs:

```text
field necks / disconnected sections / corners
+ operation width/turning
+ path planning
```

## 13.7 `OPERABILITY_ZONE_CANDIDATE`

Stable repeated operationally different zones can justify:

```text
zonal execution planning
```

not automatic agronomic prescription.

---

# 14. 7-LEVEL FORCE MAPPING

Global vocabulary:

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

## 14.1 No universal `CORE_E` force

Wrong:

```text
Field A operability = STRONG CONTRA
```

Correct:

```text
Field A
× HARVEST
× heavy loaded cart
× wet context
→ VERY_STRONG wet-trafficability tension

same Field
× SPRAYING
× dry context
→ MINIMAL
```

## 14.2 Evidence-family ceilings

### Spatial proxy only

```text
max = MODERATE
```

unless independent operational evidence exists.

### Declared constraint

```text
max = STRONG
```

by default.

Can be higher only when declaration refers to a directly verifiable physical condition.

### Recurrent observed event pattern

Can support:

```text
STRONG / VERY_STRONG
```

depending on operation/context.

### Confirmed structural impossibility

Can support:

```text
EXTREME / BLOCK
```

inside the matching operation.

## 14.3 Force does not equal frequency

A rare constraint can be EXTREME when it activates.

A frequent minor inconvenience can remain WEAK/MODERATE.

Keep separate:

```text
recurrence
severity/force
confidence
```

## 14.4 Small operational forces can break ties

Only:

- within same task;
- causally relevant;
- independent lineage;
- after higher-priority tasks.

No global aggregation.

---

# 15. RELATIVE GROUPS — ALLOWED PER METRIC, NOT PER FIELD

Owner 5-group rule can apply to metrics such as:

```text
post-rain entry lag
operation speed loss
maneuver burden
field-caused delay frequency
```

when method and cohort are comparable.

Groups:

```text
VERY_LOW
LOW
MID
HIGH
VERY_HIGH
```

Always with:

```text
reference_set
separation_confidence
n
operation_class
method_version
```

Forbidden:

```text
OPERABILITY VERY_HIGH
```

without naming the metric.

---

# 16. LOCAL CALIBRATION

CORE_E is especially suitable for farm-local calibration because:

- machines are known;
- operators know recurring problem zones;
- rain events repeat;
- telemetry can accumulate;
- operation timings are observable.

## 16.1 What can be calibrated

- time-to-entry after comparable rain;
- machine-class-specific wet trafficability;
- entry width/turning constraints;
- rutting/slip thresholds;
- headland geometry impact;
- delay probability by operation;
- field-relative drying lag;
- proxy→actual mapping from CORE_D/CORE_B.

## 16.2 What cannot be learned from simple lateness

```text
Field harvested later
```

does not prove operability limitation.

Need cause attribution.

## 16.3 Farm-relative calibration example

```text
same farm
same operation class
comparable rain event
similar machine context
```

Then:

```text
time until first successful entry
```

can become useful relative evidence.

## 16.4 Lifecycle

```text
LOCAL EVENTS
→ pattern candidate
→ causal review
→ backtest
→ Owner/Operations validation
→ LOCAL_MAPPING@version
```

No silent learning.

---

# 17. RECALCULATION TRIGGERS

Persistent CORE_E candidate recalculates on:

- new mapped access point;
- access reconstruction;
- bridge/culvert/gate change;
- new permanent obstacle;
- obstacle removal;
- drainage infrastructure change;
- field split/merge;
- geometry authority change;
- new relevant operation logs;
- new repeated wet-entry evidence;
- new telemetry;
- accepted local calibration;
- declared constraint review/update;
- recurring pattern no longer supported by recent evidence.

## 17.1 Does NOT recalc from

- today’s rain;
- tomorrow’s forecast;
- current crop;
- current machinery availability;
- current labour;
- contractor booking;
- fuel price;
- market pressure.

Those change Layer 2 / Operations.

---

# 18. REVIEW / PERSISTENCE

Not all facets have same persistence.

## 18.1 Structural

Access/obstacles/geometry:

```text
event-driven
```

Review when physical layout changes.

## 18.2 Recurrent wet trafficability

Review:

```text
after meaningful new operation evidence
```

and after:

- drainage modification;
- major tillage/system change if mechanism depends on it;
- field geometry change.

## 18.3 Declared constraint

Must carry:

```text
review_date
```

and cannot survive indefinitely without review.

Recommended product behavior:

```text
due for review
```

not silent deletion.

## 18.4 Snapshot lifecycle

```text
RECALCULATE
→ CANDIDATE
→ delta vs CURRENT
→ HUMAN CONFIRM
→ CURRENT
→ prior CURRENT = SNAPSHOT
```

---

# 19. DATA GAPS / DATA OWNERS

## 19.1 Current ГОСПОДАРСТВО-ПІЛОТ state

Current Field Factor evidence package explicitly leaves:

```text
CORE_E = UNKNOWN / NOT IMPLEMENTED
```

There is no authoritative:

- operation telemetry;
- access registry;
- delay-cause log;
- recurring impassability data.

## 19.2 Existing Field History is insufficient

Current history contains:

- sowing date;
- harvest date;
- tillage;
- seasonal operations/products.

But it does not establish:

- planned/available operation window;
- first attempt;
- failed attempt;
- why delayed;
- field vs resource cause;
- entry pass/fail;
- rut/slip;
- denominator/coverage.

Therefore current Field History **cannot be mined into CORE_E by intuition**.

## 19.3 Current geometry is only upstream candidate evidence

CORE_D already found:

```text
geometry assignment / passport-coordinate conflict
```

Until geometry authority is resolved:

```text
access/headland derivations = HOLD / PROXY
```

## 19.4 Data Gap registry

### `DG-OPE-01 · ACCESS_REGISTRY`

Need:

- entrance points;
- usable widths;
- bridges/culverts/gates;
- permanent access constraints.

Data Owner:

```text
Operations / field manager
+ Spatial Data Owner
```

### `DG-OPE-02 · OBSTACLE_REGISTRY`

Need mapped permanent/semi-permanent obstacles.

### `DG-OPE-03 · OPERATION_LOG`

Need structured operation attempt/completion log.

### `DG-OPE-04 · CAUSE_CODES`

Need field-vs-farm delay cause.

### `DG-OPE-05 · COVERAGE`

Need denominator: operations that were actually observed.

### `DG-OPE-06 · WET_TRAFFICABILITY`

Need repeated wet-entry / impassability observations.

### `DG-OPE-07 · TELEMETRY`

Inventory available machine logs:

- GNSS;
- start/stop;
- speed;
- wheel slip;
- tracks;
- rut annotations;
- operator messages.

### `DG-OPE-08 · GEOMETRY_AUTHORITY`

Inherited from CORE_D.

### `DG-OPE-09 · DECLARED_FALLBACK`

Until logs exist, collect bounded Owner/field-manager declarations.

## 19.5 Data Owners

### Raw operation evidence

```text
Operations / farm workspace execution layer
```

### Access/obstacles/geometry

```text
Data Foundation / Spatial evidence
```

### Method / state mapping

```text
Field Factor Method Owner = Owner
```

### Runtime consumer

```text
Field Factor canonical input service
```

---

# 20. DECLARED FALLBACK CONTRACT

Owner explicitly approved manual fallback.

Minimum machine shape:

```yaml
declared_operability_constraint:
  constraint_id:
  field_id:

  facet:
    ENTRY_ACCESS
    HEADLAND
    GEOMETRY
    OBSTACLE
    WET_TRAFFICABILITY
    IMPASSABILITY
    OPERATION_DELAY
    OTHER

  operation_scope: []

  spatial_scope:
  statement:
  reason:

  author_id:
  declared_at:
  review_date:

  evidence_refs: []
  confidence:
  uncertainty:

  status:
    CURRENT
    REVIEW_DUE
    RETIRED
```

## 20.1 Declaration is not a free-form shortcut

Forbidden:

```text
"поле складне"
```

Valid:

```text
"Північний в'їзд після тривалого дощу повторно непридатний для навантаженого зерновоза;
користуємося східним в'їздом."
```

This gives:

- location;
- operation;
- condition;
- mechanism clue.

## 20.2 Declared absence

Owner saying:

```text
"проблем нема"
```

is not enough to emit:

```text
NO_CONSTRAINT_OBSERVED_WITH_COVERAGE
```

It can be stored as declaration, not measured absence.

---

# 21. GOLDEN CASES

## GC-OPE01 · current runtime

Input:

```text
no CORE_E data
```

Expected:

```text
CORE_E_OPERABILITY emitted
state/facets = UNKNOWN
Data Gaps present
```

Forbidden omission of the signal.

---

## GC-OPE02 · one narrow bridge, measured

Input:

```text
bridge clear width = 3.2 m
verified geometry
```

Persistent:

```text
ENTRY physical fact confirmed
```

No universal limitation yet.

---

## GC-OPE03 · machine fits

Context:

```text
machine transport width + clearance < 3.2 m
```

Expected:

```text
ENTRY_FEASIBILITY = INACTIVE/MINIMAL
```

---

## GC-OPE04 · machine does not fit

Context:

```text
verified required width > bridge clearance
```

Expected:

```text
ENTRY_FEASIBILITY = BLOCK
```

for that machine/operation.

---

## GC-OPE05 · one wet failure

One failed entry after extreme rain.

Expected:

```text
ISOLATED_EVENT
```

not recurrent Field property.

---

## GC-OPE06 · repeated wet failures

Multiple temporally separated comparable events, field cause confirmed.

Expected:

```text
WET_TRAFFICABILITY_RECURRENT_OBSERVED/CONFIRMED
```

depending on coverage/evidence.

---

## GC-OPE07 · no issue record, no coverage

Expected:

```text
UNKNOWN
```

not “no problem”.

---

## GC-OPE08 · real coverage without failures

Expected:

```text
NO_RECURRENT_WET_LIMITATION_OBSERVED_WITH_COVERAGE
```

Still not eternal SAFE.

---

## GC-OPE09 · delay because tractor unavailable

Expected:

```text
NON_FIELD_CAUSE
```

Does not enter CORE_E pattern.

---

## GC-OPE10 · delay because contractor arrived late

Same: not CORE_E.

---

## GC-OPE11 · farm-wide rain delay

All fields blocked similarly.

Expected:

```text
WEATHER_FARM_WIDE context
```

No field-specific recurrent delay inferred.

---

## GC-OPE12 · field lags peers after same rain

Same farm, comparable fields/operation, repeated field-specific lag.

Expected:

```text
ENTRY_LAG pattern candidate
```

with reference set and separation confidence.

---

## GC-OPE13 · slope proxy only

CORE_D shows steep access.

Expected:

```text
ENTRY_CONSTRAINT_CANDIDATE
```

force ceiling MODERATE.

No confirmed delay.

---

## GC-OPE14 · depression/TWI proxy only

Expected:

```text
WET_TRAFFICABILITY_CANDIDATE
```

not impassability.

---

## GC-OPE15 · depression + repeated telemetry stop

One named mechanism.

No TWI penalty + telemetry penalty as two votes.

---

## GC-OPE16 · declared constraint

Valid author/reason/review date.

Expected:

```text
DECLARED_OPERABILITY_CONSTRAINT
```

usable with lower evidence.

---

## GC-OPE17 · “field difficult”

Free text only.

Expected:

```text
REJECT / DATA_GAP_FOR_STRUCTURED_REASON
```

No load-bearing state.

---

## GC-OPE18 · permanent pole

Mapped pole affects sprayer path.

Expected obstacle facet.

No whole-field difficulty state.

---

## GC-OPE19 · headland

Small headland affects a long implement but not a compact sprayer.

Expected operation-specific forces differ.

---

## GC-OPE20 · same field, dry context

Wet-trafficability pattern exists, current soil dry.

Expected:

```text
wet mechanism INACTIVE/MINIMAL
```

Persistent pattern remains.

---

## GC-OPE21 · same field, wet context

Expected force rises.

This proves reostat.

---

## GC-OPE22 · repeated rutting, unknown cause

Expected:

```text
OBSERVED_EVENTS
cause_attribution=UNKNOWN
```

No confirmed CORE_E pattern yet.

---

## GC-OPE23 · repeated rutting + wetness + same field

May confirm wet-trafficability mechanism.

---

## GC-OPE24 · geometry split

Field split changes:

- access point assignment;
- headland geometry;
- obstacle ownership.

Expected:

```text
new CANDIDATE
```

No blind copy of parent CORE_E.

---

## GC-OPE25 · field merge

Two sets of entrances/obstacles preserved spatially.

No average state.

---

## GC-OPE26 · new drainage

Persistent wet-trafficability pattern becomes review/recalculation candidate.

Not instantly deleted.

---

## GC-OPE27 · machine fleet changes

CORE_E persistent structural facts unchanged.

Contextual machine feasibility changes.

---

## GC-OPE28 · more tractors bought

No CORE_E change.

---

## GC-OPE29 · dryer expanded

No CORE_E change.

---

## GC-OPE30 · field far from farm

No CORE_E change.

Distance/logistics elsewhere.

---

## GC-OPE31 · current forecast wet

No persistent CORE_E recalculation.

Layer 2 only.

---

## GC-OPE32 · generic delay + known narrow access

No double count:

```text
access mechanism
```

owns the force.

Delay is validation evidence.

---

## GC-OPE33 · one obstacle used by sowing and harvest

One obstacle identity, multiple consumer bindings.

---

## GC-OPE34 · no hidden score

Acceptance rejects:

```text
access severity
+ wetness severity
+ geometry severity
+ obstacle severity
+ delays
→ OPERABILITY SCORE
```

---

## GC-OPE35 · relative lag ranking

Allowed:

```text
harvest post-rain entry lag = VERY_HIGH relative to farm
```

with:

- reference set;
- n;
- method;
- separation confidence.

Forbidden:

```text
Field operability = VERY_LOW
```

without metric.

---

## GC-OPE36 · source conflict

Manager says access is fine; telemetry shows recurrent failed entry.

Expected:

```text
EVIDENCE_CONFLICT
```

not averaging.

---

## GC-OPE37 · declared constraint review overdue

Expected:

```text
REVIEW_DUE
```

not silent persistence or deletion.

---

## GC-OPE38 · hard gate from proxy

Terrain proxy says bridge/neck may be narrow.

Expected:

```text
NO BLOCK
```

until physical dimension/evidence confirms.

---

# 22. IMPLEMENTATION DELTA VS LIVE RUNTIME

## 22.1 Current live registry gap

Current live `SIGNAL_KEYS` contains:

```text
CORE_A_TEXTURE
CORE_B_WATER_BEHAVIOUR
CORE_C_...
CORE_D_RELIEF
MEM_A...
...
```

but **no `CORE_E` key**.

This is the one missing canonical top-level signal from the agreed 5+5 Field Factor.

Final addition:

```text
CORE_E_OPERABILITY
```

This is a real product implementation gap, not a UI naming issue.

## 22.2 Current runtime has no CORE_E input shape

`FieldPassportV1` currently has:

- field ID/name;
- area;
- texture;
- slope/aspect;
- drainage;
- irrigation;
- rating.

No:

- access points;
- obstacles;
- headland geometry;
- operation logs;
- coverage;
- delay causes;
- telemetry;
- declared operability contract.

## 22.3 Current Field History cannot safely backfill CORE_E

It includes:

- sowing date;
- harvest date;
- tillage;
- applications.

But it lacks causal-operability evidence.

Therefore:

```text
DO NOT infer operability from date scatter
```

## 22.4 Current CORE_D must remain upstream only

After Signal 08 implementation:

```text
slope
TWI
depression
geometry
```

may feed CORE_E candidate mechanisms.

They cannot pre-populate:

```text
OPERABILITY_LIMITATION_CONFIRMED
```

## 22.5 Required runtime input additions

Conceptual minimum:

```yaml
FieldOperabilityInputV1:
  access_points: []
  obstacles: []
  geometry_constraint_refs: []
  terrain_candidate_refs: []

  declared_constraints: []

  operation_events: []
  operation_coverage: []

  telemetry_refs: []
```

## 22.6 Required signal shape

```yaml
CORE_E_OPERABILITY:
  facets:
    ENTRY_ACCESS:
    HEADLAND:
    GEOMETRY_CONSTRAINT:
    OBSTACLE_CONSTRAINT:
    WET_TRAFFICABILITY:
    IMPASSABILITY:
    OPERATION_DELAY:

  evidence_refs:
  coverage:
  shared_lineage:
  consumer_bindings:
  data_gaps:
  lifecycle:
```

No one compound `state_code` is allowed to erase facet differences.

## 22.7 UI implication

Screen 03 should be able to show:

```text
Operability
  Access       confirmed constraint
  Wet entry    unknown
  Obstacles    none observed with coverage
  Harvest      declared recurring delay
```

not:

```text
Operability 62/100
```

---

# 23. ГОСПОДАРСТВО-ПІЛОТ v0.1 → EXPECTED v0.2

## 23.1 Today

Current calculation correctly says:

```text
CORE_E = UNKNOWN
```

for all 21 fields.

This is not a defect.

It is an honest representation of missing evidence.

## 23.2 After Signal 09 contract but before data acquisition

Expected:

```text
21/21:
  CORE_E_OPERABILITY exists
  major facets = UNKNOWN
  provenance = EMPTY/UNKNOWN
  Data Gaps emitted
```

Possible fallback only where Owner/field manager supplies declarations.

## 23.3 We do NOT fabricate from current passport

Current:

```text
drainageRaw
slopeRaw
aspectRaw
```

do not become operability states.

They can populate:

```text
candidate mechanism readiness
```

only.

## 23.4 First useful ГОСПОДАРСТВО-ПІЛОТ acquisition batch

A bounded first batch should collect:

```text
21 fields:
- primary entry point
- alternative entry if any
- permanent access constraint
- permanent obstacle
- declared wet-entry issue
- declared recurring delay by operation
- author + review date
```

This is enough to move CORE_E from pure UNKNOWN to meaningful `DECLARED / STRUCTURAL` v1 without waiting for years of telemetry.

## 23.5 Second maturity layer

Then ingest:

```text
operation logs / telemetry
```

to validate or falsify declarations.

This is the correct progressive elaboration path.

---

# 24. SOURCE / AUTHORITY NOTES

## `SRC-FAO-TRAFFICABILITY`

FAO AGROVOC concept: **soil trafficability**.

Use:

- trafficability is about soil bearing capacity;
- it is temporally dependent on soil moisture;
- excessive load can cause harmful compaction.

Implication:

```text
current trafficability belongs to Field × current moisture × machine context
```

not a timeless scalar Field property.

## `SRC-FAO-WORKABILITY`

FAO Soil Qualities: **Workability (SQ7)**.

Use:

- workability depends on interacting texture, structure, organic matter, consistence/bulk density, stones/rock and moisture;
- constraints differ by management/machinery context.

Implication:

```text
no universal operability threshold
```

and:

```text
soil/terrain atoms belong in a bundle.
```

## `SRC-ISU-WET-SOILS`

Iowa State Extension soil moisture / field operations guidance.

Use:

- wet soil can restrict machinery mobility;
- operation on wet soil increases compaction/rutting risk;
- moisture and texture/structure matter.

Role:

```text
mechanism support
```

not a Ukraine production gate or universal moisture threshold.

## Project authority

- `AGROPLACE_FIELD_FACTOR_REGISTRY_GOVERNANCE_CONTRACT_BLOCK5_2026-08-24.md`
- `FIELD_FACTOR_V1_FINAL_RESOLUTION_SWEEP_2026-08-25.md`
- `FIELD_FACTOR_THREE_MODELS_REVIEW_2026-08-24.md`
- `FIELD_FACTOR_V1_SIGNAL_08_CORE_D_RELIEF_2026-08-25.md`
- `AGROPLACE_BLOCK8_1_FIELD_FACTOR_CALCULATION_AUDIT_PROOF_2026-08-24.md`
- current live Field Factor registry/runtime.

---

# 25. ACCEPTANCE VERDICT

`CORE_E_OPERABILITY` final v1 is accepted as an **operation-specific, field-caused, evidence-governed multi-facet signal** provided implementation respects all of the following:

1. `CORE_E_OPERABILITY` is added as the missing 16th stable top-level Signal key.
2. CORE_E describes the Field, not farm resources.
3. Machinery quantity is excluded.
4. Labour is excluded.
5. Contractors are excluded.
6. Dryer/storage are excluded.
7. Budget/economics are excluded.
8. General farm logistics are excluded.
9. Current weather does not recalc persistent CORE_E.
10. Current soil wetness is Layer 2 context.
11. Operation semantics are explicit.
12. One universal `DIFFICULT_FIELD` state is forbidden.
13. One universal `OPERABILITY_SCORE` is forbidden.
14. Access, headland, geometry, obstacles, wet trafficability and delays remain separate facets.
15. Structural facts may be confirmed from direct measurement without recurrence.
16. One operational failure is not a recurrent Field property.
17. Recurrent means temporally repeated; exact evidence floor is mechanism-specific.
18. Coverage/denominator is required for meaningful absence claims.
19. `NO POSITIVE RECORD` is not `NO CONSTRAINT`.
20. `DECLARED_OPERABILITY_CONSTRAINT` is a legal v1 fallback with author/reason/review date.
21. Free-text “field difficult” is not load-bearing evidence.
22. Terrain/CORE_D creates candidates, not confirmed operability.
23. CORE_B/CORE_A can feed trafficability mechanisms without duplicate votes.
24. Generic delay does not stack on a known specific cause.
25. Field-caused delay is separated from resource-caused delay.
26. Delay duration has operation/window-specific meaning, not one universal force.
27. Equipment class may be evidence/context but is not intrinsic Field identity.
28. Verified physical impossibility may create an operation-specific BLOCK.
29. Proxy-only terrain evidence cannot hard-BLOCK.
30. Wet trafficability force is current-context dependent.
31. Relative 5-group rankings are allowed per metric, never as whole-field operability tier.
32. Local calibration is farm/operation specific and versioned.
33. Field split/merge recomputes spatially; states are not copied.
34. Declared states have review lifecycle.
35. Raw operation events remain immutable evidence.
36. No hidden sum/average/weighted severity.
37. No commercial/economic factor can change the agronomic operability conclusion.
38. ГОСПОДАРСТВО-ПІЛОТ stays UNKNOWN until real declarations/operation evidence are acquired.
39. A bounded declaration-first acquisition is sufficient for initial v1; telemetry is the maturity upgrade, not a release prerequisite.
40. After this Signal Contract, the `FIELD_CORE` specification is structurally complete at the signal-contract layer.

---

# 26. FIELD_CORE COMPLETION CHECK

With Signal 09 complete, the v1 CORE contract set is:

```text
CORE_A_TEXTURE
CORE_B_WATER_BEHAVIOUR

CORE_C_PH
CORE_C_BASE_SATURATION
CORE_C_ORGANIC_MATTER
CORE_C_NUTRIENT_SUPPLY
CORE_C_SOIL_ANALYSIS

CORE_D_RELIEF
CORE_E_OPERABILITY
```

Important:

This means **signal-contract architecture for `FIELD_CORE` is complete**.

It does NOT yet mean:

- runtime implemented;
- ГОСПОДАРСТВО-ПІЛОТ v0.2 recalculated;
- methods fully authorized;
- all Data Gaps closed.

Those come after all 16 signals + registries.

---

# 27. NEXT SIGNAL

The next bounded document is the first `FIELD_MEMORY` signal:

# `SIGNAL 10 · MEM_A_ROTATION_PATTERN`

Its central rule:

> **MEM_A stores crop-sequence facts and structural derivatives; it does not decide whether the rotation is “good”, “healthy” or “diverse”.**

Main tasks:

- actual crop sequence;
- explicit UNKNOWN years;
- predecessor;
- return intervals by crop;
- crop-family / host-family sequence;
- consecutive repeats;
- crop share in window;
- source/provenance;
- no `DIVERSE = SUPPORTS`;
- Rotation Engine / Layer 2 owns agronomic interpretation;
- shared lineage with disease/pest/weed/Protection memory;
- exact implementation delta vs current `ROTATION_REPEAT_PRESENT / ROTATION_NARROW / ROTATION_DIVERSE`.
