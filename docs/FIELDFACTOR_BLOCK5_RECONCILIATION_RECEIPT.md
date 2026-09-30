# FIELDFACTOR · Block 5 reconciliation receipt

Status: OWNER-APPROVED / LOCKED
Block 5 v1.1: OWNER-APPROVED / LOCKED · 2026-09-30, after independent VERIFY_ONLY
Locked at review head: b5f27895dcad558d5722f218b130bc52195e796b
Baseline: REMOTE_BASELINE_VERIFIED / LOCAL_RECEIPT_COMPLETED
Date: 2026-09-30
Prepared by: ChatGPT (template) + CodeCode (local verification from actual working copies).

Implementation status: NOT IMPLEMENTED. No runtime, formula, money, UI or data change.

---

## A. Факти, перевірені через GitHub і локально

| Item | Result |
|---|---|
| Product origin/main | `69e38de5426043618a1d9fdd7b716e8640733b58` · VERIFIED after `git fetch` |
| Report origin/main | `1ae368170a05d2666dfb494a1a79135a093e7c3e` · VERIFIED after `git fetch` |
| Data origin/main | `114d19b8951a2a95d63bfdfe33d64002a035f601` · VERIFIED after `git fetch` |
| Lookup Report commit `1baf0c0` | **CORRECTED.** Template recorded a connector response `422 No commit found for SHA: 1baf0c0`. Local verification resolves it: full SHA `1baf0c01cb343417800276c2b6d18abfcca61dac`, present in the local Report clone, **not pushed to origin**. The 422 is explained by the commit being local-only, not by its absence. |
| Meaning of lookup | A remote connector cannot resolve unpushed local commits. This receipt records the local git evidence instead. |
| Catalog §15 | **P01/P02 remain OPEN.** D1 threshold family for P/K/Mg/S and D2 systematic sowing-window violation are carried forward unresolved. |
| Catalog §7 vs Report `_захист_роки` | **CONFLICT CONFIRMED read-only.** CW-01 proposed. Evidence in §H. |
| Report `_оранка` | **CONFLICT CONFIRMED read-only.** Reads a season count; share requires an explicit denominator. CW-02 proposed. Evidence in §H. |

### Changelog of corrections to the template

```
A-01  Report local HEAD lookup
      was:  422 No commit found for SHA: 1baf0c0
      now:  1baf0c01cb343417800276c2b6d18abfcca61dac, local-only, ahead 12
      basis: git rev-parse / git rev-list in the actual Report working copy
      class: mechanical error of a remote-only lookup, corrected with evidence
```

No semantic or method choice was made while correcting this.

---

## B. Повідомлення рецензента — статус після локальної перевірки

Reviewer reported: local Report HEAD `1baf0c0`, 12 unpushed commits, import `М.ПРИЧИНИ`,
count 19, Mg/N restored, code-uniqueness tests, within-type technology comparisons,
no-offsetting rule, field/season weather split, soil response curves.

Receipt state: **`REVIEWER_REPORTED / LOCAL_VERIFICATION_COMPLETED`**.

Every claim above that this GO required to be checked was checked against the working
copies and is recorded below with its evidence. Nothing was accepted on the strength of
the commit subject alone.

---

## C. Локальні факти трьох репозиторіїв

Credentials redacted from remote URLs. No secrets, tokens or unrelated private file
contents are printed. Only read-only metadata refresh (`git fetch`) was performed;
no source file in any working copy was modified.

### C.1. Product

```
repo_path                    C:\WORK D\FieldFactor
remote_url                   https://github.com/Dragonfly-erp/Field-Factor.git
current_branch               docs/fieldfactor-evidence-data-state-contract-v1-0
full_head_sha                10a7b1a1a91fd7e2842dfef23c33c621cede9174
origin_main_sha_after_fetch  69e38de5426043618a1d9fdd7b716e8640733b58
merge_base                   10a7b1a1a91fd7e2842dfef23c33c621cede9174
ahead_count / behind_count   0 / 1
tracked_dirty_paths          0
untracked_path_count         0
pending_commits[]            none
```

The single "behind" commit is the merge of PR #4, already on origin. The local branch is
the source branch of that merged PR. **No runtime work is pending in Product.**

### C.2. Report

```
repo_path                    C:\WORK D\FieldFactor\робота\_АІК_звіт
remote_url                   https://github.com/Dragonfly-erp/Field-Factor-Report.git
current_branch               main
full_head_sha                1baf0c01cb343417800276c2b6d18abfcca61dac
origin_main_sha_after_fetch  1ae368170a05d2666dfb494a1a79135a093e7c3e
merge_base                   1ae368170a05d2666dfb494a1a79135a093e7c3e
ahead_count / behind_count   12 / 0
tracked_dirty_paths          12
untracked_path_count         30
```

`ahead = 12` and `merge_base = origin/main` confirm a clean fast-forwardable divergence:
the local branch contains origin/main plus twelve commits, with no rebase or rewrite.

Tracked dirty paths were inspected read-only. Four of them are `.py` files whose diff is
**line endings only**: verified with `git diff --ignore-cr-at-eol --numstat`, which
reports `0` changed lines for each. The remaining dirty paths are generated
`pipeline/out/*.json` artifacts. The 30 untracked paths are analysis scripts and outputs
created during earlier sessions in this working copy; none of them is part of this
bounded docs scope and none was touched.

```
registry_import_present      VERIFIED_TRUE
registry_count_product       19 source keys (set inventory below, not an assumed number)
registry_count_report_origin 17 expected by the origin assertion
```

### C.3. Data

```
repo_path                    C:\WORK D\FieldFactor\робота\_АІК_база
remote_url                   https://github.com/Dragonfly-erp/Field-Factor-Data.git
current_branch               main
full_head_sha                114d19b8951a2a95d63bfdfe33d64002a035f601
origin_main_sha_after_fetch  114d19b8951a2a95d63bfdfe33d64002a035f601
merge_base                   114d19b8951a2a95d63bfdfe33d64002a035f601
ahead_count / behind_count   0 / 0
tracked_dirty_paths          0
untracked_path_count         0
pending_commits[]            none
```

Data is exactly at the verified remote baseline. No Block-5 semantic migration is
required there in this GO.

---

## D. Commit / method difference register

Twelve local Report commits, oldest first. Changed paths read with
`git diff-tree --name-status`. Classes assigned from the actual changed paths, not from
the subject line.

| # | Full commit | Changed paths | Class | Registry reuse | Numerical / method change | Blocks 1–4 compatibility | Integration disposition |
|---|---|---|---|---|---|---|---|
| 1 | `96b83d81a4c41fc33b5cabee1a65acdbfc4687f7` | `pipeline/build_розбір_причин.py` | method | introduces product-registry use for soil mechanisms | soil computed by response curve; seven mechanisms with codes | to be assessed per-claim in Block 6 | preserve; no automatic push |
| 2 | `bcc81b0587a77a685bdb62447fdbd02946d45cbd` | `pipeline/build_розбір_причин.py` | method | — | soil shortfall converted to centners | — | preserve; no automatic push |
| 3 | `67770332c789adfc60418448df45f766dfdb9799` | `pipeline/build_розбір_причин.py` | naming | — | none stated | — | preserve; no automatic push |
| 4 | `3c59fdfe570382b0da4929a40366a4b3f0f7e70a` | `pipeline/build_розбір_причин.py` | method | — | verdict source moved from sample card to aggregate | — | preserve; no automatic push |
| 5 | `63b1a9b50ea733de7890bab4f3490fc512523da0` | `pipeline/out/врожайність/калібровка_рівнів.json` (A), `pipeline/out/розбір_причин.json`, `report/qa/qa_03_1.json` | outputs | — | recalculation after response curve | — | preserve; no automatic push |
| 6 | `13c19a8ae85b0696fc37bf9158589ea3d265f7d8` | `pipeline/build_розбір_причин.py`, `pipeline/out/розбір_причин.json`, `pipeline/out/фактор_господарства.json`, `report/qa/qa_03_1.json` | mixed (method + outputs) | — | weather mechanisms split field vs season; positive difference receives no money | aligned in direction with Block 3 "plus receives no money"; per-claim assessment still required | preserve; no automatic push |
| 7 | `43c52860b67b340b0ec770cb882cb7f013b7b7b0` | `pipeline/build_розбір_причин.py`, `pipeline/out/розбір_причин.json` | mixed (method + outputs) | — | year dryness referenced against 30-year climate instead of neighbouring seasons | reference change — must be reconciled with Block 3 envelope reference rule | preserve; no automatic push |
| 8 | `3b156fc89b1bacb8659b390bb4101a63833701d9` | `pipeline/build_розбір_причин.py`, `pipeline/out/розбір_причин.json` | mixed (presentation + outputs) | — | named fields under each mechanism | — | preserve; no automatic push |
| 9 | `c0ea9c3d01ad0984a04da2f2289274fc81e08bd4` | `pipeline/build_розбір_причин.py`, `pipeline/out/розбір_причин.json` | mixed (method + outputs) | — | calibration treated as threshold check, not replacement | — | preserve; no automatic push |
| 10 | `6e91b16a8b414f44a04645e2cc526b29ff77c3a5` | `pipeline/build_розбір_причин.py`, `pipeline/out/розбір_причин.json` | mixed (method + outputs) | — | technology money from within-field-type comparison | reference change — must be reconciled with Block 3 envelope reference rule | preserve; no automatic push |
| 11 | `2aadae74c475aff35dca46d8375fc036be054659` | `pipeline/build_розбір_причин.py`, `pipeline/out/розбір_причин.json` | mixed (method + outputs) | — | no-offsetting rule at field-type level | — | preserve; no automatic push |
| 12 | `1baf0c01cb343417800276c2b6d18abfcca61dac` | `pipeline/build_розбір_причин.py`, `pipeline/out/розбір_причин.json` | mixed (presentation + outputs) | — | force states what it actually is, next to its name | directionally consistent with Block 3 §7 "FORCE ≠ PURE AGRONOMIC CAUSE" | preserve; no automatic push |

**No commit is declared safe on the strength of its subject.** Commits 6, 7, 9, 10, 11
are mixed and change method. None of them is cleaned, split, squashed or rebased here.
Their integration requires a separate GO with per-claim evidence.

`pipeline/критерії.py` is **not touched by any of the twelve** (`git log origin/main..HEAD --
pipeline/критерії.py` returns 0 commits). Therefore the CW-01 and CW-02 findings hold for
both origin and local paths; see §H.

---

## E. Consumer closure

Caller inventory from the actual trees. Search scope is stated for every
`NO_ACTIVE_CONSUMER` claim.

| Group | Owner location | Verified callers | Status |
|---|---|---|---|
| M · mechanisms registry | Product `app/core/механізми.py` | Product: `app/core/інсайти.py`, `app/core/звіт_дані.py`, `app/core/площини_поля.py`, `app/core/посушливість.py`, `app/core/фактор_господарства.py`. Report: `pipeline/build_розбір_причин.py` (local HEAD, line 40 `from app.core import механізми as М`) | ACTIVE |
| R · Report causes | Report `pipeline/build_розбір_причин.py` | origin: local tuple `ПРИЧИНИ = (` at line 51; local HEAD: `ПРИЧИНИ = М.ПРИЧИНИ` at line 56 | DIVERGENT origin vs local |
| C · criteria | Report `pipeline/params/criteria_03.json` + `pipeline/критерії.py` | `pipeline/build_03.py`, `pipeline/build_03_вплив.py`, `pipeline/build_розбір_причин.py` | ACTIVE |
| A · Radar A | Product `app/core/фактор_поля/радар_а.py` | Report wrapper `pipeline/радар_а.py`; Product `build_field_factor.py` | ACTIVE |
| B · Radar B | Product `app/core/фактор_поля/радар_б.py` | Report wrapper `pipeline/радар_б.py`; Product `build_field_factor.py` | ACTIVE |
| L · planes money | Product `app/core/площини_поля.py` | `app/core/звіт_дані.py`, `app/core/фактор_господарства.py` | ACTIVE |
| P · priority_04 | Product `app/core/фактор_поля/params/priority_04.json`; Report `pipeline/params/priority_04.json` | read path not yet traced for the Report copy | **ROLE UNDETERMINED — do not delete** |
| T · field_factor_params | Product `app/core/фактор_поля/params/field_factor_params.json`; Report `pipeline/params/field_factor_params.json` | read path not yet traced for the Report copy | **ROLE UNDETERMINED — do not delete** |

Two identically named JSON files are **not** deleted and **not** declared stale until the
read path of each is established. Their observed version strings are recorded in §G.

---

## F. Method / parameter / run manifest

Parameter owners located by direct file read. Different threshold families are kept under
different rule IDs and are **not** merged.

| parameter_id | Owner location | Applicable scope | Observed value / version | Source / approval |
|---|---|---|---|---|
| exploitable share 80 % | Product `app/core/фактор_поля/params/стеля_врожаю.json` → `пороги_розробника.досяжна_частка_потенціалу` | field loss envelope | `0.8` · file version `2026-09-27` | Owner decision recorded in the file |
| ceiling percentile | same file → `процентиль_стелі` | reference level | `90` | developer threshold in file |
| minimum fields for a reliable quantile | same file → `мінімум_полів_надійно` | reference cohort adequacy | `8` | developer threshold in file |
| maximum water loss clip | same file → `максимум_втрати_від_води` | FAO-33 clipping | `0.85` | developer threshold in file |
| Ky per crop | Product `app/core/водний_баланс.py` parameter file | water function | per-crop `ky` entries | FAO-33 table cited in file |
| soil response curves | Product `app/core/фактор_поля/params/відгук_на_рівень.json` | nutrient/acidity effect | per-indicator curves | named sources in file |
| Screen-04 presentation config | Product `app/core/фактор_поля/params/priority_04.json` | presentation | version `чернетка 2026-09-26 · контракт інструмента` | product copy |
| Screen-04 presentation config (Report copy) | Report `pipeline/params/priority_04.json` | unknown read path | version `чернетка 2026-09-21` | **role undetermined** |
| field factor params | Product `app/core/фактор_поля/params/field_factor_params.json` | compass/factor | version `1.1` | product copy |
| field factor params (Report copy) | Report `pipeline/params/field_factor_params.json` | unknown read path | version `1.0-кандидат` | **role undetermined** |

**Observation carried to Block 6, not resolved here:** method thresholds are spread over at
least four owner locations (`стеля_врожаю.json`, `відгук_на_рівень.json`, the water-balance
parameter file, `priority_04.json`), none of which currently emits a
`method_version` / `parameter_version` pair onto an attribution record. Two runs with
different parameter files can therefore produce different money under the same
`canonical_id` without any existing gate detecting it. Recorded as a requirement, not
implemented.

`P01` and `P02` from Catalog §15 are carried forward **unresolved**.

---

## G. Source-set completeness

Sets of source keys were compared, not only counts.

```
Product mechanisms        19 / 19   codes: П1 П2 П3 П4 П5 Т1 Т2 Т3 Т4 Т5 Т6 Т7
                                            Г1 Г2 Г3 Г4 Г5 Г6 Г7
                          codes unique: TRUE     keys unique: TRUE
                          Mg (Г5) present: TRUE  N (Г2) present: TRUE
Report origin assertion   chk("причин у картці", len(ПРИЧИНИ), 17)
Report local assertion    chk("причин у картці", len(ПРИЧИНИ), 19)
                          + chk("у кожного механізму є код")
                          + chk("коди не повторюються")
criteria                  25 / 25   enumerated from criteria_03.json
Radar A                    7 / 7
Radar B                    5 / 5
Screen-04 levers          21 / 21   w1–w5, s1–s8, t1–t8
Screen-04 problems        18 / 18   pw1, pw0, ps0–ps6, pt1–pt9
Screen-04 tools           15 / 15   x_seed … x_moa
```

**The mechanism count of record is the Product registry, not the Report assertion.** A
gate that counts from the Report origin assertion would read 17 and pass falsely.

### Extension ID audit

```
new IDs proposed               55   (table rows §5 = 55, #### headings = 55, union = 55)
duplicates inside extension     0
collisions with base Catalog    0   (base catalog carries 183 distinct IDs)
by type   indicator 23 · action 11 · violation 7 · state 5 · cause 4
          signal 2 · practice 2 · exposure 1
by domain protection 24 · tillage 19 · sowing 12
new CAUSE slots                 4
   cause.non_carryover_pesticide_phytotoxicity
   cause.mechanical_root_restriction
   cause.crust_limited_emergence
   cause.seed_viability_limitation
reuse list (§2)                45 IDs, all present in base Catalog v1.0
generic cause.protection_failure present   NO
```

#### REVIEW-R01 · spray water alkalinity / final mixture pH canonical closure

Незалежний огляд знайшов один вузький внутрішній розрив повноти. Мова приймання вже
вимагала, щоб water pH, hardness, alkalinity і water-vs-final-mixture не зливалися, але
чернетка v1.1 несла канонічні ID лише під два з цих понять — `indicator.spray_water_ph`
і `indicator.spray_water_hardness`. Отже онтологія забороняла злиття, не давши machine
identity двом claims із чотирьох.

```
REVIEW-R01 · spray water alkalinity / final mixture pH canonical closure
reason      acceptance language already required the concepts to remain distinct,
            but v1.1 review draft lacked two corresponding canonical indicator IDs

added       indicator.spray_water_alkalinity   INDICATOR
            indicator.spray_mixture_ph         INDICATOR
new Causes added                        0
generic cause.protection_failure        still absent
money eligibility changed               NO · both NOT_A_HISTORICAL_LOSS_OWNER
universal thresholds introduced         NO
default PRESENT/ABSENT/0/effect coefficients   NO
counts      53 → 55 · indicator 21 → 23 · protection 22 → 24
            tillage 19 unchanged · sowing 12 unchanged · Cause slots 4 unchanged
sources     [A8] Penn State Extension · Water Quality Toolkit — pH ≠ alkalinity ≠ hardness
            [A9] Penn State Extension · Proper Tank Mixing Procedures — source water
                 vs prepared tank mixture with buffers/conditioners
source limit  both verified reachable; [A8] is greenhouse/nursery scope and [A9] gives
              product-dependent label-referred figures — no numeric pH range from either
              is carried into FieldFactor
```

D00 та висновки про 12 локальних Report-комітів цим ремонтом не переписані.

Five MOA criteria keep distinct `механізм` dimensions in the source configuration —
`DMI`, `MBC`, `QoI`, `ACCase`, `ALS` with thresholds 4, 4, 3, 3, 4 — and are **not**
collapsed into one undifferentiated number by this document.

No new slot is given a default `PRESENT`, `0` or loss coefficient.

---

## H. CW-01 and CW-02 · read-only evidence

Both conflicts were verified in code, at origin **and** in the local working copy. The
twelve pending commits do not touch `pipeline/критерії.py`.

### CW-01 · seasons with use ≠ consecutive streak

```
Report pipeline/критерії.py, line 286 (origin and local, identical):

def _захист_роки(d, поле, критерій, поріг=None):
    """Років із шести, у яких на полі був цей механізм."""
    ...
    return int(r["років_" + критерій["механізм"]]) >= п
```

The docstring and the read key both denote **the number of seasons in which the MOA was
used**, not the longest consecutive run. Catalog §7 routes five criteria into
`indicator.moa_streak_length`. **BLOCK 2 CROSSWALK CONFLICT — CONFIRMED.**

Source configuration, `criteria_03.json`, five criteria of `тип: "захист_роки"`:

```
тріазоли_років      механізм DMI     поріг 4   "≥ 4 років із 6"
тіофанат_років      механізм MBC     поріг 4
стробілурини_років  механізм QoI     поріг 3
accase_років        механізм ACCase  поріг 3
als_років           механізм ALS     поріг 4
```

Proposed narrow amendment, exactly as specified in the extension: a separate
seasons-with-use ID; the existing streak ID is left unchanged, not renamed and not
redefined. Count thresholds are not applied to streak and the reverse.

### CW-02 · ploughing season count ≠ share ≠ passes

```
Report pipeline/критерії.py, line 264 (origin and local, identical):

def _оранка(d, поле, критерій, поріг=None):
    ...
    return int(d.оранка_років.get(поле, 0)) >= int(критерій["параметри"]["сезонів"])
```

Source configuration:

```
оранка_3            параметри.сезонів = 3   "Оранка 3 і більше сезонів із шести"
оранка_на_легкому   параметри.сезонів = 3   + texture condition
```

The output is a **season count**. The previous crosswalk names
`indicator.ploughing_share` and does not preserve the source statistic.
**CONFIRMED.** Thresholds are not changed by this document; the amendment preserves the
count and admits a share only with a known denominator.

Both amendments take normative force only upon approval of the extension document. The
locked Catalog v1.0 is not edited; superseded mappings are recorded in the companion
document only.

---

## I. Additional verified live facts

Recorded read-only, supporting the debt register. Nothing was changed.

```
criteria carrying two forces        3 of 25
   гранулометрія · органіка · ЄКО  →  ["погода", "ґрунт"]
   force distribution: (погода,ґрунт) 3 · (погода) 1 · (ґрунт) 5 · (технологія) 16

screen_04.json field "площина"      53 occurrences
   values: погода 9 · ґрунт 21 · технологія 23
   i.e. the field currently carries Force, not the five legacy planes

app/core/площини_поля.py            carries field money
   symbols: втрати_показників, частки_ґрунту, розкласти, по_полях
   flag: гроші_читаються

parameter duplicates                field_factor_params.json  1.1  vs  1.0-кандидат
                                    priority_04.json  2026-09-26  vs  2026-09-21
```

---

## J. Debt disposition

`D00` is introduced as the highest-priority entry.

| ID | Implementation state | Integration state | Contract compliance |
|---|---|---|---|
| **D00** · Report pending work not on origin | 12 commits exist locally | **PENDING_INTEGRATION** — not pushed under this GO | n/a until integrated |
| **D01** · Report 17 vs Product 19 | **VERIFIED_LOCAL_FIX** — local asserts 19 | **NOT_INTEGRATED** — origin still asserts 17 | not yet assessed per-claim |
| **D02** · local Report `ПРИЧИНИ` registry | **VERIFIED_LOCAL_FIX** — `ПРИЧИНИ = М.ПРИЧИНИ` | **NOT_INTEGRATED** | registry source unified locally; Cause-role compliance per Blocks 1–3 still unassessed |
| **D12** · Mg missing from Report cause registry | **VERIFIED_LOCAL_FIX** — Г5 present via product registry | **NOT_INTEGRATED** | `cause.magnesium_limitation` eligibility still requires effect evidence per Blocks 3–4 |

**None of D01, D02, D12 is CLOSED**, because origin is unchanged and per-claim contract
compliance has not been demonstrated. `D12` carries its own state and is not folded into a
blanket statement.

`D03`–`D11` and `D13`–`D16` were **not** re-audited in full under this GO and are **not**
declared unchanged. The facts recorded in §I confirm at least `D03`, `D05`, `D06`, `D07`,
`D08` and `D13` as still live; the remainder keeps its prior state pending Block 6 audit.

---

## K. Docs-only result

```
product_docs_base_sha              69e38de5426043618a1d9fdd7b716e8640733b58
isolated_branch                    docs/fieldfactor-block5-v1-1-review
isolation_method                   separate git worktree; no checkout, reset,
                                   stash, clean, rebase or squash of any existing
                                   working copy
changed_paths                      EXACT_ALLOWLIST_ONLY (3 new markdown files)
locked_contract_blobs_unchanged    VERIFIED — blob hashes at origin/main:
   74f87ea4d295a50bb65d2a47d6415a5c725cae6e  FIELDFACTOR_SEMANTIC_CONTRACT_V1_1.md
   1708f07f16191b919a23a4f4584b511e01486445  FIELDFACTOR_CANONICAL_CATALOG_V1_0.md
   204895704e31b37ebbe14ded99af4547323a21cf  FIELDFACTOR_MONEY_ATTRIBUTION_CONTRACT_V1_0.md
   5299465c72020e516786043501dcae49042ceb56  FIELDFACTOR_EVIDENCE_DATA_STATE_CONTRACT_V1_0.md
original_working_copies_preserved  VERIFIED — Product, Report and Data left on their
                                   original branches and HEADs
runtime_report_data_changed        NO
pending_runtime_commits_pushed     NO
PR_created                         NO
merge                              NO
deploy                             NO
```

Static documentation checks only. No build script was run, no `out/*.json` regenerated, no
agronomic calculation performed, no data import executed. This is **DOC_STATIC_PASS**, not
a runtime PASS.

---

## L. Closing status

`D00` remains **PENDING_INTEGRATION**: the twelve Report commits are preserved untouched
and require a separate GO. `D01`, `D02` and `D12` are **VERIFIED_LOCAL_FIX**, never
**VERIFIED_CLOSED**, because origin is unchanged and the defined tests have not been run
against an integrated state.

`P01` and `P02` remain open. The proposed amendments `CW-01` and `CW-02` remain proposals
recorded in the companion extension document and do not alter the locked Catalog v1.0.

Sources: locked Blocks 1–4 at Product `69e38de5426043618a1d9fdd7b716e8640733b58`;
Report `pipeline/критерії.py`, `pipeline/params/criteria_03.json`,
`pipeline/build_розбір_причин.py` at origin `1ae368170a05d2666dfb494a1a79135a093e7c3e`
and at local `1baf0c01cb343417800276c2b6d18abfcca61dac`; Product
`app/core/механізми.py`, `app/core/площини_поля.py`,
`app/core/фактор_поля/params/*`. No farm outputs were recalculated.
