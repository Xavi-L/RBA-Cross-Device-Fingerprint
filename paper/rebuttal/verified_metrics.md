# HybridGuard (Submission 55) — Verified Metrics Ledger (Single Source of Truth)

- **Generated (UTC)**: `2026-12-17T08:31:41.472471+00:00`
- **Generator**: `deliverables/cross_endpoint_four_view_comparison_v1/.runtime/bin/python -B deliverables/rebuttal_submission55_v1/build_verified_metrics.py`
- **Active host tzdb**: `2026f` (frozen pin: `2026c`); live-vs-frozen parity = **`0/22626`** mismatches across all 6 primary schemes (`RETENTION`/`FITTED`).
- **Isolation**: `0` new data collections; `0` edits to frozen deliverables or `dataset_release/`.
- **Policy**: `app_resource_constrained_extension_v1` (54 rows) is **excluded from rebuttal by default** (not in the 1,509 public release or `SOURCE_AUDIT.md`).

---

## 0. Audit Corrections Caught vs Earlier Plan Draft

- **`manufacturer` counts (P2 registry `profile.manufacturer`)**: `paired_244` (1,028) and `primary_891` have **`44` raw / `40` casefold** distinct manufacturers (earlier plan wrote 47), **`868`** models, **`16`** API levels (`22–37`), and **`17`** Android release strings (`5.1.1–17`).
- **`reserve_app_only_177` (654) `manufacturer` count**: **`28` raw / `27` casefold** distinct manufacturers (earlier plan wrote 30), **`320`** models, **`15`** API levels (`22–36`), `v11: 519, v9: 135`.
- **`reserve_partial` (11) `APP_TREE` behavior**: Because `APP_TREE` runs through the shared `tree.py` wrapper which guards against `FAILED` atom cells, it outputs **`FAILED=11`** (matching `APP_FULL`'s `FAILED=11`, while `A_APP_WEB_ONLY` outputs `U=11`). The crisp forced-binary contrast on missing atoms is on `app_only_177` (654), where `APP_FULL` reports `U=70` while `APP_TREE` forces `F=654 (U=0)` despite `80` records having `>=1` missing (`U`) atom (and `73/891` MTC / `15/126` outer controlled records).
- **`E2a` LORO `plugins-mime-only`**: Caught **`9/9`** when held out because the stealth tool preset shares the `mime_types_count` signal.
- **`E4a` `LR_L1` & threshold calibration**: Under exact `APP_TREE` weights (`sum(w)=1`), `LR_L1` at `C=0.1, 1.0` shrinks all weights to `0` (`C=10.0` keeps `3` nonzero weights). MTC-only calibration (`_cal`, `MTC disc <= 31/630`) pushes thresholds below emulator clean scores (`252/252` FP); we therefore also report **dual-budget calibration (`_dcal`)** enforcing both `MTC disc <= 31/630` and `controlled train clean <= 8/168`.

---

## 1. E0 — MTC Cohorts, Disjointness, Alarm Attribution & Frozen Baselines

### 1.1 MTC Cohort Denominators (Never Mix 1,028 vs 891)

| Cohort | N | Manufacturers (raw/cf) | Models | APIs (range) | Releases | Native RAM `<=2 / <=4 / <=8 / >8` |
| :--- | ---: | :---: | ---: | :---: | ---: | :---: |
| `paired_244` (all) | 1028 | 44 / 40 | 868 | 16 (22–37) | 17 | 16 / 223 / 574 / 215 |
| `primary_891` (public release) | 891 | 44 / 40 | 868 | 16 (22–37) | 17 | 15 / 183 / 500 / 193 |
| `reserve_app_only_177` | 654 | 28 / 27 | 320 | 15 (22–36) | 15 | 24 / 188 / 333 / 109 |
| `reserve_partial` | 11 | 1 / 1 | 2 | 2 (27–28) | 2 | 0 / 11 / 0 / 0 |

- **891 web `device_memory`**: `{'0.0': 65, '1.0': 1, '2.0': 40, '4.0': 278, '8.0': 507}`
- **1,028 web `device_memory`**: `{'0.0': 73, '1.0': 1, '2.0': 46, '4.0': 340, '8.0': 568}`
- **891 split model disjointness**: `dev` vs `disc` overlap **`0/142`**; `res` vs `disc` overlap **`0/116`**; `dev` vs `res` overlap **`0`** (100% model-disjoint).
- **Emulator Native `total_memory_gb`**: `{'webgl1-fresh-api29_swiftshader-v1': {'1.9532': 126}, 'webgl1-fresh-api30_swiftshader-v1': {'1.937': 126}, 'webgl1-fresh-api36_swiftshader-v1': {'1.9252': 126}}`
- **Non-UTC+8 records (`web_timezone_offset > -480`)**: `paired_244` = **`4`** (`Asia/Phnom_Penh` ×2, `America/New_York` ×1 repeat, `GMT` ×1); `primary_891` = **`3`** (`2` discovery, `1` reserved).
- **`APP_FULL` MTC 891 alarms**: f01 **`8`** (`6` disc / `1` dev / `1` res), f02 **`8`** (`6/1/1`), f03 **`0`** — **100% triggered solely by `inner_height > 710` (`CONTROL:...inner_height:LE:710.0:NEGATIVE`)**.
- **`Web-only` `device_memory <= 2.0:NEGATIVE` rejection**: `T=554/579` (`U=51`) on `mtc/discovery`, rejected by `MTC_SET_NORMAL_BUDGET` (`>31`) in **3/3 folds**.
- **Tool presets (`w6-tool-*`)**: `054` = Playwright (`deviceMemory=8, hc=16`), `055` = Puppeteer (`deviceMemory=8, hc=10`), `056` = CDP (`deviceMemory=16, hc=48`), `058` = Stealth (`deviceMemory=2` unchanged, `hc=12`, WebGL vendor/renderer).

### 1.2 Frozen `memory_relation_validation_v1` & `timezone_relation_validation_v1` & `screen_geometry_closeout_v1`

- **Memory (`R_REL` vs `R_WEB8`)**: main attack `126`: `R_REL=36` vs `R_WEB8=18` (`0/252` normal); specialist observable `18`: `R_REL=18` vs `R_WEB8=6` (`0/48` normal); MTC 891 `R_REL=0/826` (`65 U`: `51/8/6`).
- **Timezone specialist**: `web_only` observable `6`: `R_TZ=6/6`, `R_ABS=6/6`; `normal_system_change` `6`: **`R_TZ=0/6` vs `R_ABS=6/6`**; all confirmed normal `30`: **`R_TZ=0/30` vs `R_ABS=6/30`**.
- **Screen geometry v15**: observable intervention `6`: `R_HOST_GEOMETRY=6/6`, `R_HEIGHT710=6/6`, `R_SAME_WEB=0/6`; confirmed normal `66`: **`R_HOST_GEOMETRY=0/66` vs `R_HEIGHT710=6/66`** (all 6 on `L2` layout change).
- **Screen geometry v16**: `1` record (`v16-DEGRADE`) outputs `U` with `GEOMETRY_MODULE_unavailable:web_binding_mismatch_or_missing` (out of 12: `R_HOST_GEOMETRY` `T=3, F=8, U=1, FAILED=0`).
- **Linked-browser extension (paired 60)**: `S0` macro `0.25` (feasible), `S1 (App+C1)` macro `0.50` (feasible, MTC `disc` defined `567/630 = 90.0%`, `U` `51->63`), `S2 (App+C2)` macro `0.75` (infeasible: `B2-B` normal `2/34 > 1`), `S12` macro `1.00` (infeasible: `B2-B` `2/34 > 1` AND MTC `disc` defined `566/630 = 89.84% < 90%`).

---

## 2. E1 — Frozen Replay on `reserve_app_only_177` (654) & `reserve_partial` (11)

> **Mandatory disclosure**: reserve_app_only_177 (654) never entered B_REL_TZ / App177 selection, training, or development evaluation, and is documented in dataset_release/hybridguard_v1/SOURCE_AUDIT.md. However, it was previously evaluated in a diagnostic replay (deliverables/mtc_cap8_replay_v1, 2026-10-02) using early unconstrained CAP8__WEBGL50 models, so it is reported as a frozen historical reserve replay rather than an untouched blind test set.

- Key parity vs `paired_244`: `177` `app.*` keys, **`0`** diffs.
- **`reserve_app_only_177` (all 654)**: `APP_FULL` = **`4/584 (U=70) ; 4/584 (U=70) ; 0/584 (U=70)`** (all 4 alarms in f01/f02 are **`inner_height > 710`**); `A_NO_MTC_CAP` = **`654/654`** (3/3 folds); `APP_TREE` = `0/654 (U=0)` (`80` rows have `>=1` missing atom).
- **Unseen models vs `discovery 630` (`107` models, `231` rows)**: `APP_FULL` = **`0/191 (U=40)`** (3/3 folds); `A_NO_MTC_CAP` = `231/231`.
- **Unseen models vs all `primary 891` (`14` models, `53` rows, new brand `ZUK`)**: `APP_FULL` = **`0/19 (U=34)`** (3/3 folds); `A_NO_MTC_CAP` = `53/53`.
- **`reserve_partial` (11 rows: `9` disc, `2` res, missing `webview_data` + `web_data`)**: `APP_FULL` = **`0/0 (U=0, FAILED=11)`**; `A_APP_WEB_ONLY` = **`0/0 (U=11, FAILED=0)`**; `APP_TREE` = `0/0 (U=0, FAILED=11)`.

---

## 3. E2 — Generalization Stress Tests (Doubly Held-Out LORO/LOFO & Leave-Attribute-Out)

- Full-fold selector parity vs frozen `APP_FULL`: **`3/3` exact clause match**.
- **E2a LORO (unseen env + unseen recipe, `0/252` FP throughout)**:
  - Shared-signal / invariant-backed (9 recipes, 81 atk): data-driven **`72/81`** → with zero-param prior **`81/81`** (adds `timezone-only` `0/9 -> 9/9`).
  - All 12 non-probe recipes (108 atk): data-driven **`81/108`** → with prior **`90/108`** (only `languages-only` `0/9` & `screen-metrics-only` `0/9` remain missed).
  - All 14 recipes (126 atk): data-driven **`81/126`** → with prior **`90/126`**.
- **E2b LOFO (unseen env + unseen family, `0` FP throughout)**:
  - `boundary8 -> tool4`: **`36/36`** (both data-driven and prior).
  - `tool4 -> boundary8`: **`45/72`** → with prior **`54/72`** (adds `timezone-only` `9/9`).
- **E2c Leave-Attribute-Out (3-fold LOEO, all `0/252` FP, MTC f01 `T` = `6/1/1`)**:
  - `drop_ua_platform`: **`78/126`** — **all 4 tool presets remain `9/9` (`36/36`)** via memory/MIME defense-in-depth; only the 3 UA/platform-only boundary recipes drop to `0/9`.
  - `drop_mime_types`: **`105/126`** (0 drop; selector substitutes `plugins_count > 0`).
  - `drop_languages`: **`96/126`**.
  - `drop_memory`: **`96/126`** (MTC `disc` `U` drops `51 -> 3`).
  - `drop_timezone`: **`96/126`**.
  - Random atom masking (3 seeds): `20%` → mean **`101.0/126`** (`102, 102, 99`, `0` FP); `40%` → mean **`91.0/126`** (`96, 96, 81`, `0` FP).

---

## 4. E3 — Fault Injection (4-State vs Binary & On-Demand Projection)

- **Raw-field projection isolation (`mtc/reserved`, 117)**: masking **`166/177`** unselected `app.*` fields yields **`0/351`** state diffs across 3 folds.
- **`drop_unselected_atoms_to_U`**: `APP_FULL` stays **`105/21/0/0`** (`0` diffs); `APP_TREE` collapses to **`0/126` (`126` silent FN)**.
- **`drop_unselected_atoms_to_FAILED`**: `APP_FULL` stays **`105/21/0/0`** (`0` diffs); `APP_TREE` outputs **`FAILED`** on `126/126` attacks, `252/252` normals, `117/117` MTC reserved.
- **`drop_user_agent`**: `APP_FULL` outputs `78 T / 0 F / 48 U` (attack) and `0 T / 0 F / 252 U` (normal) — **`0` silent FN/FP**; fail-open gets `48` FN, fail-closed gets `252` FP, and `APP_TREE` explodes to **`252/252` FP** on normal.
- **`drop_device_memory_zero` / `null` / `drop_native_total_memory`**: `mem_eff` (18) goes `18 T -> 18 U` (`0` silent FN vs fail-open `18` FN); controlled attack `96 T / 0 F / 30 U`, normal `0/0/252/0`.
- **`dst_transition_crossing`** (`America/New_York` 2026-03-08 06:55–07:05 UTC, `TIMEZONE_DEVICE_INTERVAL_CROSSES_OFFSET_CHANGE`): `tz_eff` `6 T -> 6 U`, `tz_norm` `30 F -> 30 U`, controlled attack `96/0/30/0`, normal `0/0/252/0`.
- **`binding_session_mismatch` / `binding_time_session_mismatch` / `operand_type_corrupt_mime_str`**: **`FAILED`** on `126/126` attack, `252/252` normal, `117/117` MTC reserved (non-short-circuiting).
- **`random_selected_10pct` (pooled 3 seeds: 378 atk / 756 norm)**: `APP_FULL` atk `280/27/71/0` (fail-open `98` FN), norm `0/273/483/0` (fail-closed `483` FP, `APP_TREE` `141/756` FP).
- **`random_selected_30pct` (pooled 3 seeds: 378 atk / 756 norm)**: `APP_FULL` atk `183/1/194/0` (fail-open `195` FN), norm `0/28/728/0` (fail-closed `728` FP, `APP_TREE` `365/756` FP).

---

## 5. E4 — Diverse ML Baselines (E4a) & Spatial/Temporal Proxies (E4b)

### 5.1 Key E4a Baselines (Shared 63/63/54 Atom T/F/U One-Hot; All ML `supports_U_FAILED=False`, forcing binary on `73/891` MTC & `15/126` outer controlled)

| Model | Main `T/126` | Main FP/252 | MTC `disc` | Mem Eff (18) | TZ Eff (6) | TZ Legit FP (6) | P60 Norm FP (46) | Complexity (f01) |
| :--- | ---: | ---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **`APP_FULL` (4-state)** | **`105`** | **`0`** | `6/6/0` | `18/18/18` | `6/6/6` | **`0/0/0`** | **`0/0/0`** | `6/6/5 clauses` |
| `DT_d3` | `72` | `0` | `0/0/0` | `0/0/0` | `0/0/0` | `0/0/0` | `2/2/2` | `leaves=5, nodes=9, depth=3` |
| `DT_d5` | `90` | `0` | `0/0/0` | `0/0/0` | `6/6/6` | `6/6/0` | `14/14/2` | `leaves=7, nodes=13, depth=5` |
| `DT_d8` | `114` | `84` | `0/0/0` | `18/18/18` | `6/6/6` | `6/6/2` | `14/14/34` | `leaves=10, nodes=19, depth=8` |
| `DT_dNone` | `114` | `84` | `0/0/0` | `18/18/18` | `6/6/6` | `6/6/2` | `14/14/34` | `leaves=12, nodes=23, depth=9` |
| `LR_L1_C10.0_dcal` | `54` | `0` | `0/0/0` | `0/0/0` | `0/0/0` | `0/0/0` | `0/0/0` | `nonzero_weights=3, total_features=189` |
| `LR_L2_C10.0` | `100` | `0` | `0/0/0` | `18/18/17` | `6/6/6` | `5/6/4` | `0/0/0` | `nonzero_weights=125, total_features=189` |
| `LR_L2_C10.0_dcal` | `101` | `0` | `1/0/0` | `18/18/11` | `6/6/6` | `6/6/4` | `0/0/0` | `nonzero_weights=125, total_features=189` |
| `RF_100` | `108` | `0` | `0/0/0` | `18/18/18` | `6/6/6` | `4/5/3` | `1/1/0` | `trees=100, total_leaves=2018` |
| `GBDT_100` | `114` | `84` | `0/0/0` | `18/18/18` | `6/6/6` | `0/0/2` | `10/10/34` | `trees=100, total_leaves=637` |
| `HGBDT` | `102` | `84` | `2/2/1` | `18/18/18` | `0/0/2` | `0/0/2` | `12/12/44` | `iterations=100, total_nodes=1506` |

### 5.2 E4b Intra-Web Spatial & Temporal Proxies

- **Intra-Web Spatial** (`CAT:NW-006 OR RSR-LANG-FIRST-v1 OR R_WEB8 OR REL:SCREEN_VISUAL_EXCEEDS_LAYOUT`): main `72/126` (`0/252` FP), mem spec **`6/18`** (`0/12` on `4/8 GiB`, `6/6` on `16 GiB`), TZ eff **`0/6`**, screen eff **`0/6`**, MTC `0/891`.
- **Intra-Web Temporal** (`pre -> change` jump): **`0/N`** single-visit cold-start coverage; with prior `t-1`, detects `18/18` mem, `6/6` TZ, `6/6` screen, **but triggers `6/6` (100%) FP on legitimate system timezone changes and `16/18` (88.9%) FP on legitimate screen changes (`L1: 4/6, L2: 6/6, L3: 6/6`)** (vs HybridGuard `0/6` TZ legit FP and Host Geometry `0/18` screen legit FP in a single visit).

---

## 6. E5 — Counterfactual Admission of `R_WEB8` (`W > 8 GiB`)

- `web_only_base`: `96/126` main, `0/18` mem spec, `6/30` TZ spec FP.
- `web_only + R_WEB8` (both `CONTROL_LE` & `CATALOG_CONDITION`): `105/126` main, **`6/18`** mem spec (misses all `12/12` `4/8 GiB`), `6/30` TZ spec FP, MTC `disc/dev/res` `8/1/2` (f01).
- `full + R_WEB8` (both `CONTROL_LE` & `CATALOG_CONDITION`): `105/126` main, **`18/18`** mem spec, `0/30` TZ spec FP, MTC `6/1/1` (f01) — **selector picks `R_REL` `3/3` folds and `R_WEB8` `0/3` folds even when given identical `CATALOG_CONDITION` quality**.

---

## 7. E6 — Semi-Synthetic Counterfactual Stress Test on Real-Device MTC Baselines

> **Disclaimer**: Semi-synthetic counterfactual stress test on real-device MTC baselines. Quantifies structural boundary differences across heterogeneous real-device RAM and timezone distributions; does NOT replace end-to-end real-device attacks.

- **Memory (`dev+res`, `247/261` evaluable)**: baseline FP `R_REL=0, W>8=0, W>4=150, W>2=231`; all upward spoofs (`223` pairs): **`R_REL=223/223`** vs `W>8=185/223`; within-spec `W<=8` (`38` pairs): **`R_REL=38/38`** vs **`W>8=0/38`**.
- **Memory (`all 891`, `826/891` evaluable)**: baseline FP `R_REL=0, W>8=0, W>4=507, W>2=785`; all upward spoofs (`795` pairs): **`R_REL=795/795`** vs `W>8=633/795`; within-spec `W<=8` (`162` pairs): **`R_REL=162/162`** vs **`W>8=0/162`**.
- **Timezone (`dev+res`, `261/261` evaluable)**: baseline FP `R_TZ=0` vs `web_off>-480=1`; web-only spoof (`1,305` pairs): **`R_TZ=1,305/1,305`** vs `web_off>-480=783/1,305`; sync legit fixed-delta FP: **`0/1,305`** vs `783/1,305`; sync legit 5-IANA-city FP: **`0/1,305`** vs `1,044/1,305`.
- **Timezone (`all 891`, `891/891` evaluable)**: baseline FP `R_TZ=0` vs `web_off>-480=3`; web-only spoof (`4,456` pairs): **`R_TZ=4,456/4,456`** vs `web_off>-480=2,675/4,456`; sync legit fixed-delta FP: **`0/4,456`** vs `2,675/4,456`; sync legit 5-IANA-city FP: **`0/4,455`** vs `3,564/4,455`.
