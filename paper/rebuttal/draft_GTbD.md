Thank you for the concise, focused review. We address Q3, Q2, then Q1 with new offline experiments and audits. See **General §1–§4** for shared tables/terms.

### Q3. Cross-Layer Attribution vs. `W > 8 GiB` (E0 + E5)
**1) Was `W>8 GiB` automatically available/admissible? No.** Per Sec. 3.4, numeric thresholds expand strictly from controlled training folds. Because all 3 emulators report `total_memory_gb ∈ [1.925, 1.953] GiB`, the only expanded `device_memory` threshold is `2.0` (`W>2.0`). On `mtc/discovery` (630), `W>2.0` fires **554/579** defined records (51 U, 95.7%), exceeding `⌊630×0.05⌋=31`, and is **rejected 3/3 folds** by `MTC_SET_NORMAL_BUDGET`. `R_WEB8` (`W>8 GiB`) is an external W3C-spec comparator, not a train-expanded candidate.

**2) Counterfactual admission (E5):** Injecting `R_WEB8` under identical 3-fold LOEO, encoders, and constraints—both `CONTROL_LE` (`ctrl`) and `CATALOG_CONDITION` (`cat`, matching `R_REL`'s quality):

|Variant|Main T|FP|Mem/18|TZ FP/30|MTC f01|`R_REL`|`R_WEB8`|
|---|---|---|---|---|---|---|---|
|`Web-only`|96/126|0|0/18|6|8/1/2|0/3|0/3|
|`Web-only+R_WEB8`|105/126|0|**6/18**|6|8/1/2|0/3|3/3|
|`Full`|105/126|0|**18/18**|0|6/1/1|3/3|0/3|
|`Full+R_WEB8`|105/126|0|**18/18**|0|6/1/1|**3/3**|**0/3**|

*(Same for `ctrl`/`cat`.)* Even with equal `CATALOG_CONDITION` quality, the selector **picks `R_REL` 3/3 and `R_WEB8` 0/3** (covers 4 vs. 2 training configs).

**3) Masking & heterogeneous-RAM proof:** Per Sec. 5.2, the 9 `resource-pair` rows (`W=16`) alone cannot separate `R_REL` from `R_WEB8`. Instead: (a) across 126 attacks, `R_REL` fires **36/126 vs. `R_WEB8` 18/126**, uniquely catching 9/9 Playwright + 9/9 Puppeteer (`W=8`, masked by UA/platform); (b) memory-only specialist: **18/18 vs. 6/18** (catching all 12/12 `4/8 GiB` spoofs); (c) on MTC 891, `W=8` occurs on **507/891** normal records (`R_REL`: 0/826, 65 U). No static threshold rejects `W=8` on a 2 GiB device while accepting `W=8` on a 12 GiB device.

### Q2. `HybridGuard` vs. `Integrated App` & Implementation
See **Gen. §3** (code names → App. A.5): **HybridGuard** is the framework; **Integrated App** is the core main-benchmark detector (intra-view + Native mem/TZ). **Host Geometry** is separate (legacy 378/MTC 891 lack Host–Web snapshots); **Linked-Browser** (`+C1`) applies only when paired (60 rows).

**Implementation details** (→ Sec. 3.4 & App. A.5):
- *Pool/admission:* 50 base + 3 relations → 65/65/56 atoms (quantiles 0.25/0.5/0.75) → **63/63/54** admitted (≥90% MTC evaluability; ≥3 triplets, ≥2 attack triplets).
- *Selector (`OP05`):* Deterministic 2-stage (`SPARSE` greedy OR → `RETENTION` keep/swap), ≤8 clauses, complexity ≤16. Maximizes `MacroTPR−0.005×complexity` s.t. clean ≤8 (`⌊168×0.05⌋`), MTC `disc` ≤31, coverage ≥90%. Tie-breaks: macro TPR, diversity, clean alarms, min coverage, complexity, quality, structural key.
- *Runtime/clauses:* 60s cap/stage; actual **0.33–0.48s** (`SPARSE`), **0.19–0.24s** (`RETENTION`). All 3 folds pick Native–Web TZ, Native–Web mem, `mime_types_count>0`, `RSR-LANG-FIRST-v1`, `CAT:NW-006`; f01/f02 add `inner_height>710` (100% of the 8 f01/f02 MTC alarms; f03: 0).

### Q1. Generalization to Unseen Devices & Configs (E0–E2, E6)
1. **Model-disjoint MTC 891 (E0):** 44/40 manufacturers, 868 models, 17 releases (5.1.1–17; 16 APIs); Native RAM `≤2:15, ≤4:183, ≤8:500, >8:193` (not 891 distinct physical devices). Overlap with `disc` (630): **0/142** (`dev`), **0/116** (`res`; 0 `dev`∩`res`).
2. **Reserve replay (E1):** `app_only_177` (654 rows, `SOURCE_AUDIT.md`, 28/27 mfr., 320 models, 0 refits): 4/584 (U=70) (f01/f02; all `inner_height>710`), 0/584 (f03); **0/191 (U=40)** on 107 unseen-vs-`disc` models (231 rows); **0/19 (U=34)** on 14 unseen-vs-891 models incl. `ZUK` (53 rows). *(Gen. §4: prior `CAP8__WEBGL50` diagnostic replay, not untouched blind test.)*
3. **Unseen recipes/families (E2, doubly held out, 0 FP):** LORO 72/81→**81/81** (shared/invariant w/ prior), 81/126→**90/126** (all 14); LOFO **36/36** (boundary→tool), 45/72→**54/72** (tool→boundary).
4. **Semi-synthetic stress test (E6):** On `dev+res` (247/261 mem), `R_REL` gets 0 base FP, **223/223** upward spoofs (**38/38** `W≤8`) vs. `W>8` 185/223 (**0/38**), `W>4`/`W>2` (150/231 FP). On TZ (261), `R_TZ` gets **1,305/1,305** web-only & **0/1,305** sync-legit FP vs. `web_off>-480` 783/1,305 FP (full 891: same pattern; see hbDB). *Scope:* Emulators and cloud device farms are mainstream spoofing carriers; E6 tests real-device baselines via semi-synthetic counterfactuals, with end-to-end physical-device tampering as core future work.
