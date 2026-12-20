Thank you for recognizing our paper as "well motivated and has strong practical relevance" with "a strong design choice" and "logically structured" design. We will follow your suggestions by moving the 14-recipe taxonomy to Sec. 3/4, clarifying `No MTC cap`, and adding broader baselines (see **Gen. §1–§4**).

### Q2: Clarifying `No MTC cap` & Cross-Layer Necessity
We apologize for not making Tables 3/5 clearer. First, **No MTC cap is not single-layer**—it keeps both Native–Web relations and drops only the ≤31/630 cap, picking shortcuts (`hardware_concurrency>1`, `DPR>2.625`) that add only +3 screen hits (105→108) while firing **891/891 (100%) MTC alarms (630/144/117) in 3/3 folds**, 14/46 p60 FP, and **654/654** on **E1** `app_only_177`. Second, beyond Table 3's +9 (**Gen. §1**), `R_REL` fires 36/126 vs. 18/126 for `W>8` (Playwright/Puppeteer masked by UA/plat); on specialists/p60: mem **18/18 vs. 0/18** (`W>8`: 6/18), legit TZ FP **0/6 vs. 6/6**, geom. FP **0/66 vs. 6/66**, p60 App TZ **2/2 vs. 0/2** (FP 0/46 vs. 12/46).

### Q1: 3 Emulators × 14 × 3 & Representativeness
We apologize for not explaining the carrier rationale clearer. First, emulators and cloud device farms are mainstream spoofing carriers, enabling verified `pre→change→post` runs across API 29/30 (WebView 91) and API 36 (WebView 134) where MTC forbids tampering/CDP. Second, we pair them with:
1. **MTC 891** (44/40 mfr., 868 models, 17 releases 5.1.1–17/16 APIs; not 891 distinct physical devices): `dev` (0/142) & `res` (0/116) are **100% model-disjoint** from `disc`.
2. **E1 `app_only_177`** (654 rows, 0 refits, `SOURCE_AUDIT.md`, 28/27 mfr., 320 models): **4/584 (U=70)** (f01/f02; `inner_height>710`), **0/584** (f03); **0/191 (U=40)** on 107 unseen-vs-`disc` models (231); **0/19 (U=34)** on 14 unseen-vs-891 models incl. `ZUK` (53). *(Gen. §4: prior `CAP8__WEBGL50` diagnostic replay.)*
3. **E6 semi-synthetic counterfactual stress test on MTC baselines** *(end-to-end physical-device tampering is core future work)*: On 891 MTC (826 mem), `R_REL` gets 0 base FP, **795/795** upward spoofs (**162/162** `W≤8`) vs. `W>8` (633/795, **0/162**) & `W>4`/`W>2` (507/785 FP); on TZ (891), `R_TZ` gets **4,456/4,456** web-only & **0/4,456** sync-legit FP (**0/4,455** across 5 IANA cities) vs. `web_off>-480` (2,675/3,564 FP).

### Q3: Linked Browser Beyond Timezone
On the 60 released paired records, language relation `C2` is **not** ineffective (macro TPR rises 0.25 `S0`→0.50 `S1`→0.75 `S2`→1.00 `S12`); it was **rejected by pre-registered constraints**: (1) 2 *legit browser language changes* triggered `C2`, pushing `B2-B` FP to **2/34 > ⌊34×0.05⌋=1**; (2) `S12` adds 1 `U`, lowering MTC `disc` coverage from 567/630 (90.0%) to **566/630 (89.84%<90%)**.

### Q4: Basis for the 14 Recipes
We apologize for introducing them in Table 3; we will move this taxonomy into Sec. 3/4: (1) **4 tool presets** (Playwright, Puppeteer, CDP, Stealth); (2) **8 boundary probes** (UA, Platform, UA+Plat, Lang, Plugins/MIME, TZ, CPU+Mem, Screen); (3) **2 observability probes** (Webdriver, WebGL pair) verifying the 90% gate exposes blind spots.

### Q5: Decision-Tree Rationale & 45 ML Baselines (E4a)
We apologize for not motivating baselines further. `App tree` (`DT_d3`) shares the exact 3-fold LOEO, weights (1/2 atk, 1/4 clean, 1/4 MTC), and 63/63/54-atom `T/F/U` one-hot encoding. We added **45 ML variants**: DT (`d∈{1,2,3,5,8,None}`), LR (L1/L2, `C∈{0.1,1,10}`), RF-100, GBDT-100, HGBDT under `τ=0.5`, MTC-only (`≤31`), and **dual calibration** (`_dcal`: `MTC≤31` & clean `≤8`). `DT_d3` matches frozen `App tree` 3/3 (`f01/f02/f03`):

|Model|Main T|FP|Mem|TZ|TZ Legit|P60 FP|Size (f01)|
|---|---|---|---|---|---|---|---|
|**Integrated App**|**105**|**0**|18/18/18|6/6/6|**0/0/0**|**0/0/0**|**6/6/5 clauses**|
|`DT_d3` (`App tree`)|72|0|0/0/0|0/0/0|0/0/0|2/2/2|5 leaves|
|`DT_d5`/`d8`/`dNone`|90/114/114|0/84/84|0/18/18|6/6/6|6/6/0..2|14/14/2..34|7/10/12 leaves|
|`LR_L1_C10_dcal`|54|0|0/0/0|0/0/0|0/0/0|0/0/0|3 nnz|
|`LR_L2_C10`(`_dcal`)|100(101)|0|18/18/17(11)|6/6/6|5/6/4(6/6/4)|0/0/0|125 nnz|
|`RF_100`|108|0|18/18/18|6/6/6|4/5/3|1/1/0|100 trees, 2,018 lv|
|`GBDT`/`HGBDT`|114/102|84/84|18/18/18|6/6/6;0/0/2|0/0/2|10/10/34;12/12/44|637 lv / 1,506 nd|

*(With `sum(w)=1`, `LR_L1` `C≤1` zeros weights; MTC-only calibration gives 228–252 FP for non-degenerate models.)* Even with `_dcal`, deep trees/GBDT/HGBDT incur 84/252 FP; `RF_100` reaches 108/126 but needs 2,018 leaves & flags 4/5/3 legit TZ shifts; **all** ML models force binary outputs on **73/891** MTC & **15/126** outer records with `U`.
