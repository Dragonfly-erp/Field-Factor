# FieldFactor preservation receipt — 2026-10-06

**Status:** OPERATIONAL / PRESERVATION RECEIPT / NO PRODUCT AUTHORITY
**Base examined:** `origin/main` = `805fce66dc6972b6f585e529029f3a705cc30389`
**Purpose:** preserve unique, potentially useful work before Y0 without making any method, runtime, UI, product, data or Owner-decision change.

## A. `research/package-2-decision-prep-2026-10-03`

| Item | Recorded result |
|---|---|
| Source identity | `research/package-2-decision-prep-2026-10-03` |
| Tip | `41193dba1b90747333b317b756cd8eb992f5bcda` |
| Unique commits | 7: `e08e81f`, `6dec60d`, `8d91521`, `c94453b`, `fa1db17`, `28e4c87`, `41193db` |
| Exact unique artifacts | 29; listed and classified in `docs/research/2026-10-03-package-2-decision-prep/README.md` |
| Preserved files | 29 privacy-safe docs/CSV files in `docs/research/2026-10-03-package-2-decision-prep/` |
| Not preserved | None; source branch is also retained. |
| Privacy state | One bare field-code tail was `SANITIZED_FOR_PRIVACY` as `[FIELD_ID_REDACTED]`; no raw farm record, field ID, geometry, operation row, identity-linked lab row or private snapshot was copied. |
| Authority state | Every copied item is PROPOSED / RESEARCH / NO PRODUCT AUTHORITY. |
| Remaining uncertainty | `24_OWNER_DECISION_PACK.md` is a POSSIBLE_OWNER_DECISION candidate only. No DEC number or decision-log entry is created. |
| Safe-delete status | SALVAGE_INCOMPLETE until independent review of the candidate decision pack; no deletion is authorized here. |

## B. Dirty yield-reference worktree

| Item | Recorded result |
|---|---|
| Source identity | Actual path `C:\WORK D\FieldFactor`; registered Git worktree path still says `C:/WORK D/Field-Factor`. |
| Source branch / HEAD | `docs/yield-reference-validation-2026-10-06` / `d91232f7ebca9beeed2b3a05f1e8bfcc5ed06dc0` |
| Unique tracked commits | 2 relative to `origin/main` ancestry: `9d638e9` (Screen 03) and `d91232f` (yield-reference program). They are historical/overlapping paths; current main has later merged Screen 03 and yield-program material. They are not cherry-picked or promoted. |
| Modified tracked files | 10: `app/core/звіт_дані.py`, `app/main.py`, seven `app/web/*` files, and `перевірки/екран_06.py`; all left in place and classified UNKNOWN for PR S. |
| Untracked files | 31: 12 audit/draft documents, 15 UI screenshots, 4 local scripts. |
| Materially relevant ignored files | Private/raw `робота/` and derived/cache trees plus runtime bytecode. No ignored data were opened, copied, cleaned or changed. |
| Preserved files | 12 audit/draft documents in `docs/research/2026-10-06-yield-reference-local-audit/`; two documents are `SANITIZED_FOR_PRIVACY` by replacing field identifiers with `[FIELD_ID_REDACTED]`. Exact list and classifications are in that directory’s `README.md`. |
| Not preserved | Runtime/UI/test edits (scope), screenshots (potential private report output), local scripts (method/code review needed), and ignored private/raw data. |
| Privacy state | PRIVATE UNIQUE MATERIAL RETAINED OUTSIDE GIT. |
| Authority state | Copied audits are PROPOSED / RESEARCH / NO PRODUCT AUTHORITY. |
| Remaining uncertainty | The 10 edits and 4 scripts require a separate bounded review; screenshots and private data are not candidates for Git. |
| Safe-delete status | KEEP — source worktree is dirty and no cleanup action is authorized. |

## C. `work/report-ui-00-01-owner-approved`

| Item | Recorded result |
|---|---|
| Source identity / tip | `work/report-ui-00-01-owner-approved` / `0e3127a90e84d95931df42a5f5f8852a6c07d869` |
| Unique commit | `0e3127a feat: implement owner-approved report screen 02` |
| Changed source files | `app/web/звіт.css`, `app/web/звіт.js` (513 insertions, 77 deletions in the source commit). |
| Comparison with current main | Current main has later changes to those files and additional Screen 03 files; direct reuse is not safe. |
| Classification | MIXED — historical approved visual intent may remain useful, but the code sits on an old base and can carry obsolete semantics. |
| Unique visual value | Possible: composition/styling choices in the original Screen 02 change; not accepted by this receipt. |
| Unique functional value | No reusable function is established without a separate current-code comparison. |
| Conflicting legacy semantics | Possible due to later report route, Screen 03 and current-cycle changes; no code is merged or copied. |
| Future action | Keep branch as UNCERTAIN_KEEP. If a future UI package needs it, make a visual migration receipt and obtain any required Owner visual approval before implementation. |
| Safe-delete status | UNCERTAIN. |

## Privacy, no-loss and scope controls

- **Actual PR #32 identity:** branch `chore/fieldfactor-preservation-salvage-2026-10-06-privacy-safe-r2`, worktree `C:\workspace\fieldfactor-preservation-salvage-2026-10-06-privacy-safe-r2`, head `d33a5904af5da7aeb2a4932e673ef9e185b26687`.
- **Quarantine local refs/worktrees retained, not deleted:** `chore/fieldfactor-preservation-salvage-2026-10-06` / `C:\workspace\fieldfactor-preservation-salvage-2026-10-06` / `5e006e4c07e14b93fad77ae8490365b3533b1ab0` is DIRTY and has three privacy-rejected copied documents; `chore/fieldfactor-preservation-salvage-2026-10-06-privacy-safe` / `C:\workspace\fieldfactor-preservation-salvage-2026-10-06-privacy-safe` / `5a5f9f701bf944db22c64224da64c61ca3870cc1` is CLEAN and has one remaining privacy-rejected audit document. Neither ref was pushed or deleted. Neither contains useful material not already preserved in actual PR #32; prohibited identifiers are intentionally not preserved in Git.
- The two preserved archives contain only documents/CSV assessed as privacy-safe; the repository privacy guards are the acceptance gate.
- No runtime, UI, Screen 03, calculations, data manifest, raw private data, canonical contract, DEC entry, Owner decision log, Planning, Zones, CEC/K13 or Y-stage method definition is changed.
- No branch, remote branch, worktree, file, source commit or private source was deleted, reset, cleaned, stashed, rebased or overwritten.
- The dirty source worktree was inspected read-only before and after preservation; its Git status must remain unchanged.

## Historical-route hygiene observation

`docs/звіт/АУДИТ_ДОЛЯ.md` contains historical GO-3/GO-4 closure destinations. A short current-route banner is added without changing the historical audit findings. The governing current-cycle route remains: Report / FieldFactor → G · ГОТОВНІСТЬ ДО ПЛАНУВАННЯ → STOP; Y5 and Planning each require separate future Owner GO.

## Cleanup readiness

The non-destructive branch/worktree manifest is `docs/governance/FIELDFACTOR_CLEANUP_READINESS_MANIFEST_2026-10-06.md`. Its classifications are informational only and do not authorize deletion.
