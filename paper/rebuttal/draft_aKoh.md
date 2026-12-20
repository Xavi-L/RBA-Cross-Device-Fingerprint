Thank you for recognizing our "clear research question" and "good reproducibility." We will follow your suggestions by adding a concrete workflow in Sec. 1/3, citing and comparing BrowserFM and FP-Inconsistent in Sec. 2.1 and Table 1, and highlighting challenges and insights in Sec. 1 (see **Gen. §1–§4**).

### Q1: Practical Use Cases, Workflow & Single-Layer Advantage
We apologize for not giving a concrete scenario upfront. First, our use case is **RBA**, anti-automation, and ATO defense in cooperative hybrid apps (banking/e-commerce/content) running login/promo/checkout in WebView or linked browsers. Second, our **4-step single-request workflow (zero history)** runs: (1) *Capture*—Native reads RAM/IANA TZ, Host records geometry, H5 reads Web (+ optional browser); (2) *Bind*—server checks `session_id`/interval/receipt; (3) *Evaluate*—project only the 5–6 clauses' operands; (4) *Route*—`T`→block/CAPTCHA, `F`→allow, `U`/`FAILED`→step-up MFA/alert. Third, unlike Web-only checks that miss self-consistent spoofs (`deviceMemory=8` on 2 GiB) or flag legit changes, cross-layer checks get **18/18 vs. 0/18** mem (`W>8`: 6/18), **0/6 vs. 6/6** legit TZ FP, **0/66 vs. 6/66** geom. FP, and **2/2 vs. 0/2** p60 App TZ (FP 0/46 vs. 12/46).

### Q2: Unseen Attributes & Missing/Failed Collection (E2c + E3)
We apologize for not evaluating attribute removal and collection faults explicitly. First, for **new/excluded attributes (E2c)**, new signals plug in as modular 4-state atoms while the admission gate (train support + ≥90% MTC evaluability) rejects unsupported legacy fields rather than defaulting them to `F` (WebGL1/Webdriver). Masking attribute/relation groups and refitting under 3-fold LOEO (all **0/252 FP**, MTC f01 T=6/1/1):

|Masked Group|Atk T/126|Resilience / Takeover|
|---|---|---|
|Baseline (none)|105/126|Full 6/6/5 clauses|
|`drop_ua_platform`|78/126|**All 4 tool presets stay 9/9 (36/36)** via mem/MIME; only 3 UA/plat drop|
|`drop_mime_types`|**105/126**|**0 drop**—substitutes `plugins_count>0`|
|`drop_languages`|96/126|Only `languages-only` drops|
|`drop_memory`|96/126|Only `CPU+memory` drops; MTC disc U 51→3|
|`drop_timezone`|96/126|Only `timezone-only` drops|
|Random 20%/40%|**101.0/91.0**|3 seeds: 102,102,99 / 96,96,81 (0 FP)|

Second, for **inference faults (E3)**: (a) masking **166/177** unselected raw fields on `mtc/reserved` (117) yields **0/351** diffs; setting unselected atoms to `U`/`FAILED` keeps Integrated App at **105/21/0/0** while `APP_TREE` drops to 0/126 (`U`) or `FAILED`; (b) missing selected fields emit `U` and broken bindings emit `FAILED` (step-up MFA, no silent blind spots): dropping `user_agent` gives 78/0/48/0 (atk) & 0/0/252/0 (norm), vs. fail-open 48 FN, fail-closed 252 FP, `APP_TREE` **252/252 FP**. DST crossing routes 6/6 TZ attacks & 30/30 normals to `U`; random 10%/30% dropout (3 seeds: 378 atk/756 norm) gives 280/27/71/0 & 183/1/194/0 (atk) and 0/273/483/0 & 0/28/728/0 (norm, vs. `APP_TREE` 141 & 365/756 FP).

### W3: BrowserFM (MADWeb'25) & FP-Inconsistent (IMC'25)
We apologize for omitting direct comparison with these works. First, HybridGuard is **complementary**—not an adaptation—spanning a distinct cross-surface boundary and fault-aware criterion:

|Dim.|BrowserFM (MADWeb'25)|FP-Inconsistent (IMC'25)|HybridGuard|
|---|---|---|---|
|Scope|1 browser (~16k BOM)|1 browser (HTTP/JS)|**Cross-surface:** Native+Host+Web (+Browser)|
|Model|Static SPLE feature model|Spatial/temporal stats|**Zero-param invariants** + selection|
|History|None (offline)|Multi-request (temporal)|**Single-request** (zero history)|
|Spoof|1-browser configs|Spatial misses; temp. FPs|**Detected**; legit shifts 0 FP|
|Faults|No 4-state|Binary rules|**4-state** + MTC ≤5%/≥90%|

Second, in our **E4b** same-domain proxy evaluation (BrowserFM models ~16k offline BOM features; FP-Inconsistent mines proprietary traffic without Native ground truth):
- **Intra-Web Spatial** (`NW-006 OR LANG-FIRST OR W>8 OR same-Web viewport`): main 72/126 (0/252 FP), mem 6/18 (**0/12** on 4/8 GiB), TZ **0/6**, screen **0/6** (MTC 0/891).
- **Intra-Web Temporal** (`pre→change` jump): **0/N** cold-start coverage; with `t-1`, hits 18/18 mem, 6/6 TZ, 6/6 screen, **but 6/6 (100%) FP on legit TZ shifts and 16/18 (88.9%) FP on legit screen changes (`L1` rot. 4/6, `L2` layout 6/6, `L3` zoom 6/6)**—vs. our 0/6 TZ and 0/18 screen FP in one visit.

### Q3: Challenges & Insights
We apologize for not surfacing them explicitly; **Gen. §2** details our three Challenge→Insight pairs (C1/I1–C3/I3), to be highlighted in Sec. 1.
