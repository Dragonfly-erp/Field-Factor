# Local yield-reference audit — preservation archive

**Status:** PROPOSED / RESEARCH / NO PRODUCT AUTHORITY
**Preservation date:** 2026-10-06
**Source worktree:** `C:\WORK D\FieldFactor` (registered legacy path: `C:/WORK D/Field-Factor`)
**Source branch / HEAD:** `docs/yield-reference-validation-2026-10-06` / `d91232f7ebca9beeed2b3a05f1e8bfcc5ed06dc0`

This archive keeps only safe, standalone audit/draft documents from a dirty local worktree. It does not accept their claims as product truth and does not change Y0–Y5, Screen 03, PAA, the legacy 80% baseline, or any canonical contract.

## Copied items

Each immediate child in this directory is `PROPOSED / RESEARCH / NO PRODUCT AUTHORITY`; original wording is retained. Trailing whitespace and duplicate final blank lines are normalized solely to satisfy repository whitespace checks. The source worktree remains the original and was not changed.

| Source file | Classification | Preservation reason |
|---|---|---|
| `FIELDFACTOR_00_02_DATA_POPULATION_AUDIT_V1.md` | UNIQUE_METHOD_AUDIT | Population/coverage audit evidence. |
| `FIELDFACTOR_FACTOR_DETAILS_MIGRATION_AUDIT_V1.md` | UNIQUE_METHOD_AUDIT | Factor-detail migration audit. |
| `FIELDFACTOR_FIELD_CROP_YEAR_RESERVE_DATA_AUDIT_V1.md` | UNIQUE_METHOD_AUDIT | `SANITIZED_FOR_PRIVACY`: field identifiers are replaced with `[FIELD_ID_REDACTED]`; the original stays local. |
| `FIELDFACTOR_INDEPENDENT_AUDIT_BRIEF_YIELD_LOSS_RESERVE_V1.md` | UNIQUE_METHOD_AUDIT | `SANITIZED_FOR_PRIVACY`: field identifiers are replaced with `[FIELD_ID_REDACTED]`; the original stays local. |
| `FIELDFACTOR_SCREEN_03_ENTRY_GATE_AUDIT_V1.md` | UNIQUE_METHOD_AUDIT | Screen 03 entry-gate audit. |
| `FIELDFACTOR_SCREEN_03_FIELD_READINESS_AUDIT_V1.md` | UNIQUE_METHOD_AUDIT | Field-card readiness audit. |
| `FIELDFACTOR_SCREEN_03_FIELD_STATUS_AUDIT_V1.md` | UNIQUE_METHOD_AUDIT | Field-status audit record. |
| `FIELDFACTOR_SCREEN_03_MONEY_DECISION_ENGINE_DESIGN_DRAFT_V1.md` | UNIQUE_RESEARCH | Design draft only; no runtime/UI change is implied. |
| `FIELDFACTOR_SCREEN_03_MONEY_DECISION_READINESS_AUDIT_V1.md` | UNIQUE_METHOD_AUDIT | Readiness audit; no economic engine is activated. |
| `FIELDFACTOR_SCREEN_03_TAB_AUDIT_V1.md` | UNIQUE_METHOD_AUDIT | Tab composition audit evidence. |
| `FIELDFACTOR_SCREEN_07_FINDINGS_AUDIT_V1.md` | UNIQUE_METHOD_AUDIT | Historical Screen 07 findings audit. |
| `FIELDFACTOR_SCREEN_CATALOG_AND_MIGRATION_AUDIT_V1.md` | UNIQUE_METHOD_AUDIT | Screen catalog/migration audit. |

## Not copied from the dirty worktree

| Source class | Count / scope | Classification | Reason |
|---|---:|---|---|
| Modified tracked runtime/UI/test files | 10 | UNKNOWN | Product/runtime changes are outside PR S; source is left untouched. |
| Untracked UI screenshots | 15 | PRIVATE_RAW_DATA | May expose farm-private report output; retained only in local source worktree. |
| Untracked local test/analysis scripts | 4 | UNKNOWN | Not promoted without separate code review and privacy/method assessment. |
| Ignored `робота/` and cache/private-data trees | 3,000+ material files | PRIVATE_RAW_DATA | Raw/private source, derived records, geometries and caches remain outside Git. |
| Runtime bytecode/cache trees | 15,000+ files | DUPLICATE | Regenerable local artefacts; not research preservation. |

**Privacy-safe receipt:** PRIVATE UNIQUE MATERIAL RETAINED OUTSIDE GIT.
**Source worktree touched by PR S:** NO.
