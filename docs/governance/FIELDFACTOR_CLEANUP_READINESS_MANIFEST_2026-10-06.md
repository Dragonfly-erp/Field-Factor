# FieldFactor cleanup readiness manifest — 2026-10-06

**Status:** OPERATIONAL / NON-DESTRUCTIVE INVENTORY / NO DELETE AUTHORITY
**Reference main:** `805fce66dc6972b6f585e529029f3a705cc30389`

`Ahead` and `behind` are compared with `origin/main` on 2026-10-06. `SAFE_DELETE_AFTER_OWNER_GO` means only that the ref is already an ancestor of main; it is not permission to delete. `SALVAGE_FIRST` and `UNCERTAIN_KEEP` require preservation/review first.

## Remote branches

| Branch | Tip | Behind / ahead | Unique commits | PR / receipt | Classification and reason |
|---|---|---:|---:|---|---|
| `origin/main` | `805fce6` | 0 / 0 | 0 | current base | ACTIVE_KEEP |
| `chore/post-merge-stabilization-2026-10-06` | `9f3f0a2` | 4 / 0 | 0 | merged PR #30 | SAFE_DELETE_AFTER_OWNER_GO |
| `docs/fieldfactor-architecture-action-registry-r1` | `54c2057` | 80 / 0 | 0 | merged history | SAFE_DELETE_AFTER_OWNER_GO |
| `docs/fieldfactor-block5-v1-1-review` | `edd4534` | 107 / 0 | 0 | merged history | SAFE_DELETE_AFTER_OWNER_GO |
| `docs/fieldfactor-canonical-catalog-v1-0` | `95b1061` | 115 / 0 | 0 | merged PR #2 | SAFE_DELETE_AFTER_OWNER_GO |
| `docs/fieldfactor-d01-method-lock-v1-0` | `079baec` | 105 / 0 | 0 | merged history | SAFE_DELETE_AFTER_OWNER_GO |
| `docs/fieldfactor-decision-architecture-v1` | `707fc21` | 82 / 0 | 0 | merged history | SAFE_DELETE_AFTER_OWNER_GO |
| `docs/fieldfactor-decision-traceability-v1` | `3acc83b` | 78 / 0 | 0 | merged history | SAFE_DELETE_AFTER_OWNER_GO |
| `docs/fieldfactor-evidence-data-state-contract-v1-0` | `10a7b1a` | 111 / 0 | 0 | merged PR #4 | SAFE_DELETE_AFTER_OWNER_GO |
| `docs/fieldfactor-governance-working-agreement-v1` | `143dc3a` | 65 / 0 | 0 | merged history | SAFE_DELETE_AFTER_OWNER_GO |
| `docs/fieldfactor-money-attribution-contract-v1-0` | `c5f4511` | 113 / 0 | 0 | merged PR #3 | SAFE_DELETE_AFTER_OWNER_GO |
| `docs/fieldfactor-operational-memory-v1` | `df6252b` | 78 / 0 | 0 | merged history | SAFE_DELETE_AFTER_OWNER_GO |
| `docs/fieldfactor-p4-gate-spatial-support-v1` | `5fa9c74` | 69 / 0 | 0 | merged history | SAFE_DELETE_AFTER_OWNER_GO |
| `docs/fieldfactor-route-reconciliation-r2` | `c090738` | 1 / 0 | 0 | merged PR #31 | SAFE_DELETE_AFTER_OWNER_GO |
| `docs/fieldfactor-semantic-contract-v1-1` | `e20e679` | 175 / 0 | 0 | merged PR #1 | SAFE_DELETE_AFTER_OWNER_GO |
| `docs/p4-r3-lock-dec018` | `6ab503f` | 63 / 0 | 0 | merged history | SAFE_DELETE_AFTER_OWNER_GO |
| `docs/p4-snapshot-sync-pr19` | `e08515d` | 61 / 0 | 0 | merged history | SAFE_DELETE_AFTER_OWNER_GO |
| `docs/package-0-master-plan-gate-amendment` | `2186988` | 57 / 0 | 0 | merged history | SAFE_DELETE_AFTER_OWNER_GO |
| `docs/post-merge-sync-p4-closed` | `901586d` | 50 / 0 | 0 | merged history | SAFE_DELETE_AFTER_OWNER_GO |
| `docs/post-merge-sync-package-2` | `25c5d29` | 39 / 0 | 0 | merged history | SAFE_DELETE_AFTER_OWNER_GO |
| `docs/yield-reference-validation-2026-10-06` | `d91232f` | 27 / 2 | 2 | Source B receipt | SALVAGE_FIRST — dirty source worktree is KEEP. |
| `docs/yield-reference-validation-v1-2026-10-06` | `c3b2025` | 26 / 0 | 0 | merged PR #28 | SAFE_DELETE_AFTER_OWNER_GO |
| `feat/p4-acidity-liming-vertical-slice` | `30c6d49` | 57 / 0 | 0 | merged history | SAFE_DELETE_AFTER_OWNER_GO |
| `impl/fieldfactor-b6-0-b6-1-canonical-foundation` | `2ad9474` | 102 / 0 | 0 | merged history | SAFE_DELETE_AFTER_OWNER_GO |
| `impl/fieldfactor-b6-2-b6-4-night-foundation` | `a737ce5` | 99 / 0 | 0 | merged history | SAFE_DELETE_AFTER_OWNER_GO |
| `impl/fieldfactor-b6-3-r1-money-gates` | `ec53e59` | 98 / 0 | 0 | merged history | SAFE_DELETE_AFTER_OWNER_GO |
| `impl/fieldfactor-b6-5a-r1-force-bridge` | `7741c7a` | 92 / 0 | 0 | merged history | SAFE_DELETE_AFTER_OWNER_GO |
| `impl/fieldfactor-b6-5a-r2-coverage-provenance` | `6a6f10b` | 91 / 0 | 0 | merged history | SAFE_DELETE_AFTER_OWNER_GO |
| `impl/fieldfactor-b6-5a-v2-report-payload` | `47c0f01` | 93 / 0 | 0 | merged history | SAFE_DELETE_AFTER_OWNER_GO |
| `impl/fieldfactor-b6-v-r1-verification-hardening` | `fe26cc6` | 95 / 0 | 0 | merged history | SAFE_DELETE_AFTER_OWNER_GO |
| `impl/package-2-factor-foundation` | `2f241ef` | 43 / 0 | 0 | merged history | SAFE_DELETE_AFTER_OWNER_GO |
| `research/package-2-decision-prep-2026-10-03` | `41193db` | 42 / 7 | 7 | Source A receipt | SALVAGE_FIRST — archive preserved; candidate decision pack remains review-only. |
| `work/report-ui-00-01-owner-approved` | `0e3127a` | 87 / 1 | 1 | Source C receipt | UNCERTAIN_KEEP — mixed old-base UI commit. |
| `work/report-ui-00-honest-headline` | `c6be88b` | 30 / 0 | 0 | merged history | SAFE_DELETE_AFTER_OWNER_GO |
| `work/report-ui-02-owner-approved` | `bd2145c` | 85 / 0 | 0 | merged history | SAFE_DELETE_AFTER_OWNER_GO |
| `work/screen03-preplanning-r2-2026-10-06` | `969c2cb` | 9 / 0 | 0 | merged PR #29 | SAFE_DELETE_AFTER_OWNER_GO |

## Worktrees

| Path | Branch / HEAD | State | Unique-work preservation | Classification |
|---|---|---|---|---|
| `C:\WORK D\FieldFactor` | `docs/yield-reference-validation-2026-10-06` / `d91232f` | DIRTY | Source B receipt; docs copied, private/code material retained outside Git | ACTIVE_DIRTY_KEEP |
| `C:\WORK D\Field-Factor-p4-gate-spatial-support` | `docs/fieldfactor-p4-gate-spatial-support-v1` / `5fa9c74` | CLEAN | merged history | PRUNABLE_AFTER_OWNER_GO |
| `C:\WORK D\Field-Factor-p4-impl` | `feat/p4-acidity-liming-vertical-slice` / `30c6d49` | CLEAN | merged history | PRUNABLE_AFTER_OWNER_GO |
| `C:\WORK D\Field-Factor-p4-lock` | `docs/p4-r3-lock-dec018` / `6ab503f` | CLEAN | merged history | PRUNABLE_AFTER_OWNER_GO |
| `C:\WORK D\Field-Factor-pkg0` | `docs/package-0-master-plan-gate-amendment` / `2186988` | CLEAN | merged history | PRUNABLE_AFTER_OWNER_GO |
| `C:\WORK D\Field-Factor-pkg2` | `impl/package-2-factor-foundation` / `2f241ef` | CLEAN | merged history | PRUNABLE_AFTER_OWNER_GO |
| `C:\WORK D\Field-Factor-research` | `research/package-2-decision-prep-2026-10-03` / `41193db` | CLEAN | Source A archive created; candidate decision pack review remains | ACTIVE_CLEAN_KEEP |
| `C:\WORK D\Field-Factor-snapshot-sync` | `docs/p4-snapshot-sync-pr19` / `e08515d` | CLEAN | merged history | PRUNABLE_AFTER_OWNER_GO |
| `C:\WORK D\Field-Factor-sync-p4-closed` | `docs/post-merge-sync-p4-closed` / `901586d` | CLEAN | merged history | PRUNABLE_AFTER_OWNER_GO |
| `C:\WORK D\Field-Factor-sync-pkg2` | `docs/post-merge-sync-package-2` / `25c5d29` | CLEAN | merged history | PRUNABLE_AFTER_OWNER_GO |
| `C:\WORK D\Field-Factor-writer-A-authority-r1` | `docs/fieldfactor-architecture-action-registry-r1` / `54c2057` | CLEAN | merged history | PRUNABLE_AFTER_OWNER_GO |
| `C:\WORK D\Field-Factor-writer-A-governance` | `docs/fieldfactor-governance-working-agreement-v1` / `143dc3a` | CLEAN | merged history | PRUNABLE_AFTER_OWNER_GO |
| `C:\WORK D\Field-Factor-writer-A-memory` | `docs/fieldfactor-operational-memory-v1` / `df6252b` | CLEAN | merged history | PRUNABLE_AFTER_OWNER_GO |
| `C:\WORK D\Field-Factor-writer-B-traceability` | `docs/fieldfactor-decision-traceability-v1` / `3acc83b` | CLEAN | merged history | PRUNABLE_AFTER_OWNER_GO |
| `C:\workspace\ff-yield-reference-pr` | `docs/yield-reference-validation-v1-2026-10-06` / `c3b2025` | CLEAN | merged PR #28 | PRUNABLE_AFTER_OWNER_GO |
| `C:\workspace\fieldfactor-route-reconciliation-r2` | `docs/fieldfactor-route-reconciliation-r2` / `c090738` | CLEAN | merged PR #31 | PRUNABLE_AFTER_OWNER_GO |
| `C:\workspace\fieldfactor-screen03-r2` | `chore/post-merge-stabilization-2026-10-06` / `9f3f0a2` | CLEAN | merged PR #30 | PRUNABLE_AFTER_OWNER_GO |
| `C:\workspace\fieldfactor-preservation-salvage-2026-10-06` | `chore/fieldfactor-preservation-salvage-2026-10-06` / `5e006e4` | DIRTY | First local preservation attempt; three copied documents triggered the privacy guard. Useful archive/receipt content is represented by actual PR #32; prohibited identifiers are not preserved in Git. | QUARANTINE_KEEP |
| `C:\workspace\fieldfactor-preservation-salvage-2026-10-06-privacy-safe` | `chore/fieldfactor-preservation-salvage-2026-10-06-privacy-safe` / `5a5f9f7` | CLEAN | Second local attempt; one audit document still contains privacy-rejected field-code tails. All useful content is represented by actual PR #32 with identifiers redacted. | QUARANTINE_KEEP |
| `C:\workspace\fieldfactor-preservation-salvage-2026-10-06-privacy-safe-r2` | `chore/fieldfactor-preservation-salvage-2026-10-06-privacy-safe-r2` / `d33a590` | CLEAN | **Actual open PR #32**: privacy-safe preservation archive, receipt and cleanup manifest. | ACTIVE_KEEP |
| 5 stale `Temp/claude/.../scratchpad` records | detached / historical refs | missing path; Git marks `prunable` | no source path exists; verify exact refs before any owner-approved prune | PRUNABLE_AFTER_OWNER_GO |

No branch or worktree is deleted by this manifest or by PR S.
