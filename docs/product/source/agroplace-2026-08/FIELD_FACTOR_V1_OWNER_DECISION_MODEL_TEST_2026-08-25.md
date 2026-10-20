<!-- FieldFactor · копія джерела із серпневого хендофу Agroplace (24–26.08.2026). ЧЕРНЕТКА-ДЖЕРЕЛО, НЕ АВТОРИТЕТ: не є погодженням, контрактом чи порядком робіт. Ідентифікатори господарства-пілота замасковано. SHA-256 оригіналу: 9c1d67ea71497137e9e59319ce66fe75c157029e6856e808051414f95f7eff1a. Опис теки — ЩО_ТУТ.md, перелік — ІНДЕКС.md. -->

# AGROPLACE · FIELD FACTOR v1
# OWNER DECISION — MODEL_TEST VALIDATION PLANE
## 2026-08-25

```yaml
artifact_type: FIELD_FACTOR_V1_OWNER_DECISION_MODEL_TEST
status: OWNER_DECISION__FINAL
scope: VALIDATION_PLANE_ONLY
runtime_authorization: false
production_calibration_authorization: false
repository: Dragonfly-erp/agroplace-weather
owner_decision_date: 2026-08-25
```

This record preserves an explicit Owner decision already made during Field Factor v1 validation. It does not create a new Signal Contract, mechanism, score, production threshold or runtime authorization.

1. **`MODEL_TEST` is a validation plane, not a persistent `data_class`.** Underlying test records remain `SYNTHETIC_TEST` (or an explicitly mixed scenario). A real ГОСПОДАРСТВО-ПІЛОТ field identity may be referenced only as a non-persistent test slot; synthetic values never become that field's REAL history.
2. **MODEL_TEST is allowed only for realistically obtainable agronomic/production inputs that are absent from the current ГОСПОДАРСТВО-ПІЛОТ substrate.** Examples include operation logs, measured access geometry, sample coordinates/methods, scouting coverage, exact application records, weather history/classification inputs and controlled comparator evidence.
3. **MODEL_TEST may not hide an unknown mechanism, impossible/nonsensical input, contract contradiction, hidden score, duplicate causal vote or epistemic laundering.** Such a requirement is `MODEL_REQUIREMENT_DEFECT → HOLD`.
4. **REAL ГОСПОДАРСТВО-ПІЛОТ is immutable with respect to MODEL_TEST.** Synthetic values never become REAL/OBSERVED field history or production calibration evidence by implication, merge or export.
5. **`MTF-*` Force cells are test scaffolds only.** They may provide deterministic ordinal outputs needed to exercise Force/Gate/HOLD/UNKNOWN/INACTIVE plumbing, but they are not production calibration. `DO_NOT_INVENT_FORCE_CELLS` remains binding for `CANONICAL_PRODUCTION`; no sum, average, weighting, normalization or implied promotion is allowed.
6. **`yearClassifier/v1` is permitted only as a MODEL_TEST binding for `HISTORICAL_STRESS_RESPONSE_CONTEXT`.** It does not become production Field Factor authority through this decision; the production stress-classifier slot remains governed by its accepted contract and maturity requirements.
7. **Replacing MODEL_TEST inputs with production evidence is later hardening, not a redesign.** Replacement must use governed provenance/lifecycle semantics; any material method, maturity, identity, assignment or reference-set change requires the accepted lifecycle path and human review where required.

## Non-claims

```text
MODEL_TEST != REAL_ГОСПОДАРСТВО-ПІЛОТ
MODEL_TEST != CANONICAL_PRODUCTION
TEST_FORCE_BAND != PRODUCTION_THRESHOLD
SYNTHETIC_TEST != CALIBRATION_EVIDENCE
NO RUNTIME GO
NO NEW SIGNAL
NO NEW MECHANISM
NO SCORE
```

# STOP
