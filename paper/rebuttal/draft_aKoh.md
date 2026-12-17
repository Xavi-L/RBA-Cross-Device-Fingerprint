Thank you for the constructive review and for noting our clear research question and reproducibility. See **General §1–§4** for shared tables/terms.

### Q1. Use Cases, Workflow & Single-Layer Advantage
**Scenario & 4-step workflow (single request, zero history):** Cooperative Android hybrid apps (banking/e-commerce/content) run login/coupon/checkout in WebView (or linked browsers) for **RBA**, anti-automation, and ATO defense: (1) **Capture:** Native SDK reads hardware/OS baselines (RAM, IANA TZ); Host records WebView geometry; H5 probe collects Web reports (+ optional browser). (2) **Bind:** Server checks `session_id`, interval, and receipt. (3) **Evaluate:** Project only the 5–6 selected clauses' operands against zero-param invariants and constrained intra-view rules. (4) **Route:** `T`→block/CAPTCHA; `F`→allow; `U`/`FAILED`→step-up MFA/re-collect/alert.

**Vs. single-layer (Gen. §1):** Web-only checks miss *internally consistent* spoofs (e.g., `deviceMemory=8` on a 2 GiB phone) and confuse legit shifts with attacks. Cross-layer checks achieve **18/18 vs. 0/18** memory-only (`W>8`: 6/18), **0/6 vs. 6/6** FP on legit TZ shifts, **0/66 vs. 6/66** FP on Host geometry (6/6 layout FP for `inner_height>710`), and **2/2 vs. 0/2** p60 App TZ (FP 0/46 vs. 12/46).

### Q2. Unseen Attributes & Missing/Failed Collection (E2c + E3)
**1) New/excluded attributes (E2c):** New attributes plug in as modular 4-state atoms; the admission gate (train support + ≥90% MTC evaluability) rejects unsupported legacy attributes rather than defaulting to `F` (e.g., WebGL1/Webdriver). Masking attribute/relation groups and refitting under 3-fold LOEO (all **0/252 FP**, MTC f01 T=6/1/1):

|Masked Group|Atk T/126|Resilience / Takeover|
|---|---|---|
|Baseline (none)|105/126|Full 6/6/5 clauses|
|`drop_ua_platform`|78/126|**All 4 tool presets stay 9/9 (36/36)** via mem/MIME; only 3 UA/plat recipes drop|
|`drop_mime_types`|**105/126**|**0 drop**—substitutes `plugins_count>0`|
|`drop_languages`|96/126|Only `languages-only` drops|
|`drop_memory`|96/126|Only `CPU+memory` drops; MTC disc U 51→3|
|`drop_timezone`|96/126|Only `timezone-only` drops|
|Random 20%/40%|**101.0/91.0**|3 seeds: 102,102,99 / 96,96,81 (0 FP)|

**2) Collection failures at inference (E3):**
- *Unselected fields:* Masking **166/177** unselected raw fields on `mtc/reserved` (117) gives **0/351** diffs. Setting unselected atoms to `U`/`FAILED` keeps Integrated App at **105/21/0/0**, while `APP_TREE` drops to 0/126 (`U`) or `FAILED` on all rows.
- *Selected fields:* Missing/ambiguous inputs emit `U`, broken bindings emit `FAILED` (no silent blind spot). Dropping `user_agent` gives 78/0/48/0 (atk) and 0/0/252/0 (norm), vs. fail-open 48 FN, fail-closed 252 FP, `APP_TREE` **252/252 FP**. DST crossing routes 6/6 TZ attacks and 30/30 normals to `U`. Random 10%/30% dropout (3 seeds: 378 atk/756 norm) gives 280/27/71/0 & 183/1/194/0 on attacks and 0/273/483/0 & 0/28/728/0 on normals (vs. `APP_TREE` 141 & 365/756 FP).

### W3. BrowserFM (MADWeb'25) & FP-Inconsistent (IMC'25)
HybridGuard is **complementary**, not an adaptation—differing in boundary, modeling, and semantics:

|Dim.|BrowserFM (MADWeb'25)|FP-Inconsistent (IMC'25)|HybridGuard|
|---|---|---|---|
|Scope|1 browser (~16k BOM)|1 browser (HTTP/JS)|**Cross-surface:** Native+Host+Web (+Browser)|
|Model|Static SPLE feature model|Spatial/temporal stats|**Zero-param invariants** + selection|
|History|None (offline)|Multi-request (temporal)|**Single-request** (zero history)|
|Spoof|1-browser configs|Spatial misses; temp. FPs|**Detected**; legit shifts 0 FP|
|Faults|No 4-state|Binary rules|**4-state** + MTC ≤5%/≥90%|

**Proxy comparison (E4b):** Since BrowserFM models ~16k offline BOM features and FP-Inconsistent mines proprietary HTTP/JS traffic without Android Native ground truth, we evaluate transparent proxies in the same domain:
- **Intra-Web Spatial** (`NW-006 OR LANG-FIRST OR W>8 OR same-Web viewport`): main 72/126 (0/252 FP), mem 6/18 (**0/12** on 4/8 GiB), TZ **0/6**, screen **0/6** (MTC 0/891).
- **Intra-Web Temporal** (`pre→change` jump): **0/N** single-visit coverage. With `t-1`, hits 18/18 mem, 6/6 TZ, 6/6 screen, **but 6/6 (100%) FP on legit TZ shifts and 16/18 (88.9%) FP on legit screen changes (`L1` rot. 4/6, `L2` layout 6/6, `L3` zoom 6/6)**—vs. our 0/6 TZ and 0/18 screen FP in one visit.

Camera-ready will cite both works and expand Sec. 2.1/Table 1.

### Q3. Challenges & Insights
See **Gen. §2** (C1/I1–C3/I3); we will place them prominently in Sec. 1.
