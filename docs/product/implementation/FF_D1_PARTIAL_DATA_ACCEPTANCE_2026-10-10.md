> **SUPERSEDED · ІСТОРИЧНИЙ RECEIPT.** Цей файл фіксує виміри СТАРОГО
> HEAD-а і більше не описує чинний стан D1. Заголовки «FINAL»,
> «ACCEPTANCE» чи «GO» у ньому стосуються того моменту, а не сьогодні.
> Чинний стан, присуди, покриття й відкриті питання —
> `FF_D1_CURRENT_HEAD_ACCEPTANCE_2026-10-11.md`.
> Файл не видалено свідомо: він несе аудиторський слід конкретного
> HEAD-а. Класифікація за директивою координатора `#6108397864` §6.

# FIELDFACTOR · D1 · PARTIAL DATA ACCEPTANCE · 2026-10-10

Status: OWNER CLARIFICATION / BOUNDED IMPLEMENTATION ADDENDUM. Applies immediately to PR #70. General design principle for all nine directions; implementation remains D1 ONLY. Not a replacement for LOCKED Evidence/Missing/Data-State Contract.

## Owner rule
Every farm and every field may have different available datasets: yield history, operations, weather, whole-field soil, zone soil, or any combination. No mandatory "complete field profile" is allowed as a gate for ALL calculations. Each numerical component checks ONLY its actual required inputs, attempts eligible local or global fallback, returns source/evidence/coverage, and leaves missing components absent with a precise reason. Do not interpret missing as zero, missing as no problem, or external transfer as measured-local.

## Independent feature availability
- Yield history without operations: preserve yield/Y4 where Y4 itself is eligible; no inference of planted hybrid or seeding rate from yield.
- Yield + weather without soil: use available weather context, but do not invent texture, nutrient or zonal characteristics.
- Yield + operations without lab: run relevant documented hybrid/rate comparisons when valid; missing soil lowers transferability or blocks only an evidence rule that truly requires soil.
- Yield + soil without operations: soil and yield analysis remain available; genotype/rate historical attribution is NOT established without recorded treatment. No synthetic hybrid or rate.
- Zone soil without operation detail: zones can inform context if identity/area/time validity pass, but do not manufacture whole-field treatment or genotype.
- Whole-field soil only: field context, not invented zones.
- Operation history without yield: recorded practices and applicability diagnostics remain; physical yield effect or UAH only where a separately supported valid yield baseline exists.
- Price absent: keep physical t/ha; UAH null with explicit price reason.
- Y4 missing: do not manufacture historical Y4-based loss; independent forward response can be displayed ONLY with an independently justified baseline, not a fabricated yield.
- Sparse records / one comparator / observational confounding: confidence appropriately limited; one field comparison cannot be HIGH.
- Unknown genotype: genotype-specific effect null; independently documented seeding-rate component may still run.
- Known genotype but no verified genotype characteristics/comparator: keep identity fact, no invented genotype penalty; evidence-based generic scenario separately tagged if genuinely applicable.

## Output schema invariant
For EACH component G (genotype) and R (rate), return:
availability: PRESENT/ABSENT/UNUSABLE; origin; temporal validity; local coverage n/N at proper grain; eligible evidence IDs; evidence strength; applicability; calculated numeric value OR typed missing reason; explanation of fallback.
The direction may be PARTIAL: a computed rate effect must survive a missing hybrid and vice versa.
No universal minimum-data completeness percentage or arbitrary mandatory soil/operations/yield triple for all nine directions.

## Tests — mandatory on this PR
Create a matrix of synthetic farms with deliberately orthogonal missing layers:
1. yield only
2. yield + weather
3. yield + operations
4. yield + field soil
5. yield + zonal soil
6. yield + operations + no soil
7. operations + no yield
8. yield + operations + no price
9. yield + operations + unknown genotype but valid rate
10. yield + known genotype + unknown rate
11. complete data
12. independent second farm with different climate and crop
13. mixed fields within same farm with different source layers
14. legitimate computed zero vs missing vs not applicable
15. changing soil/zone availability does not change immutable Y4/P2 or falsely create genotype identity.

Check each returns meaningful surviving components, no cross-field leakage, no implicit zero, no unexpected exception, and truthful denominators. Real-source receipt must include coverage by availability class, not only 22-field deep cohort. Do not promise D1 money for 133/133: report supported numerator/denominator and reasons. All 133 remain navigable even if not all are numerically evaluable.

## Scope
No additional direction implementation, no redesign, no new Y4, no P2 changes, no new data upload. Executor MUST read this addendum with both prior D1 documents before code, and cite its test matrix in PR receipt. Stop only for a genuine source/contract contradiction or private-data risk, not merely incomplete farm records.
