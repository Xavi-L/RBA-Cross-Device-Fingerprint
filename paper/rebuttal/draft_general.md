We thank the AC and reviewers for their constructive feedback. Per rules, the manuscript stays frozen (no PDF edits/new links). Offline experiments (**E0–E6**) use **0 new collection** in an isolated directory without altering frozen artifacts, using only the 1,509 released records plus two MTC reserve views in `SOURCE_AUDIT.md` (`app_only_177`, 654; `partial`, 11). Under host tzdb 2026f (vs. 2026c), **E0** confirms **0/22,626** mismatches across all six primary schemes.

### §1. Cross-Layer Benefits & No-MTC-Cap
Table 3 understates cross-layer value because presets also fire UA/platform checks, and static thresholds misclassify legit shifts. **No MTC cap is not single-layer**: it keeps both Native–Web relations and drops only the ≤31/630 cap, firing **891/891 (100%) MTC alarms (630/144/117) in 3/3 folds** (Table 5) and 14/46 p60 FP.

|Dimension|Comparator|Detection|Normal / Legit FP|
|---|---|---|---|
|Native–Web mem (`R_REL`)|Web-only / `W>8`|Main **105 vs 96**; rule **36 vs 18**; spec. **18/18 vs 0/18** (`W>8`: 6/18)|Ctrl 0/252; spec. 0/48; MTC 0/826 (65 U)|
|Native–Web TZ (`R_TZ`)|No tz / Web-only|Main 105/126; p60 App TZ **2/2 vs 0/2**|Legit TZ **0/6 vs 6/6**; p60 **0/46 vs 12/46**|
|Host–Web geom. (sep.)|`inner_height>710`|v15 **6/6 vs 6/6** (f03: 0/6; same-Web: 0/6)|Normal **0/66 vs 6/66** (6/6 layout)|
|App–Browser TZ (`C1`)|Integrated App|p60 **7/14 vs 2/14** (Browser TZ **5/5 vs 0/5**; macro 0.50 vs 0.25)|p60 0/46; MTC +0 (disc U 51→63)|

### §2. Scenario, Threat Model & Challenges→Insights
**Scenario:** Cooperative hybrid apps (finance/e-commerce/content) run login/promo/checkout in WebView (or linked browsers) for RBA and anti-automation. On one request, the server checks bound Native+Host+Web payloads: `T`→block/challenge; `F`→allow; `U`/`FAILED`→step-up MFA/re-collect/alert.

**Threat model:** We do *not* assume Native/Host is immutable. As defense-in-depth, HybridGuard raises cost from cheap **non-root** Web tampering (CDP, MITM/JS injection, non-root WebView wrappers, paired-browser extensions) to coordinated root/Frida/Xposed hooking across Native+Host+Web. **Excluded standalone:** rooted attackers hooking all layers consistently (needs Play Integrity/Key Attestation/RASP).

**Challenges → Insights** (→ Sec. 1):
1. **C1 (API asymmetry) → I1:** Cross-layer APIs differ semantically (GiB vs. power-of-two `deviceMemory`; IANA ID vs. inverted offset; physical vs. CSS pixels). Zero-param envelopes, time-aligned offsets, and quantized bounds catch spoofs while allowing legit shifts.
2. **C2 (Low-diversity overfitting) → I2:** Few debuggable emulators invite shortcuts. Dual constraints on unlabeled MTC (alarm ≤5%, coverage ≥90%) prune them.
3. **C3 (Partial observability/faults) → I3:** Legacy probes, DST crossings, and broken bindings require 4-state outputs plus on-demand operand projection to avoid silent binary errors.

### §3. Unified Terminology (→ Camera-Ready)
Internal code names move to App. A.5. **Atom:** 4-state predicate (50 base + 3 relations → 65/65/56 expanded). **Admission:** train support + ≥90% MTC evaluability (63/63/54). **Clause:** signed literal (OR, ≤8 clauses, complexity ≤16). **4-State/`EMPTY_MODEL`:** `FAILED`>`T`>`U`>`F`; no feasible clause → `EMPTY_MODEL`.

|Canonical Name|Role|Moved Code Names|
|---|---|---|
|HybridGuard|Overall framework|—|
|Integrated App|Core detector (6/6/5 clauses)|`APP_FULL`,`B_REL_TZ`,`Full`|
|No-MTC-Cap Ablation|Same pool (w/ Native), no cap|`A_NO_MTC_CAP`|
|Web-Only Ablation|Drops Native mem/TZ|`A_APP_WEB_ONLY`|
|Host Geometry Module|Separate (legacy lacks geom.)|`v15` condition|
|Linked-Browser Ext.|Optional `+C1` (paired)|`App+C1`,`PAIRED_BASE`,`App-plus-Browser`|

### §4. New Offline Experiments (E0–E6)
- **E0:** 0/22,626 tzdb parity; MTC 891 (44 raw/40 casefold manufacturers, 868 models, 17 Android releases 5.1.1–17 / 16 APIs) is 100% model-disjoint (0/142, 0/116); all 8 f01/f02 alarms are `inner_height>710` (f03: 0).
- **E1:** `app_only_177` (654) & `partial` (11), 0 refits (*disclosure:* never in Integrated App training/selection/dev; 2026-10-02 `CAP8__WEBGL50` diagnostic replay, not untouched blind test; PVsN/hbDB/GTbD).
- **E2:** Doubly held-out LORO/LOFO & Leave-Attribute-Out (PVsN/aKoh/GTbD).
- **E3:** Fault injection; 166/177 unselected fields masked → 0/351 diffs (PVsN/aKoh).
- **E4:** 45 ML variants + Spatial/Temporal proxies (hbDB/aKoh).
- **E5:** `R_REL` beats injected `R_WEB8` 3/3 folds (GTbD).
- **E6:** semi-synthetic counterfactual stress test on MTC baselines; end-to-end physical-device tampering is core future work (hbDB/GTbD).
