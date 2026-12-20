Thank you for recognizing our approach as "intuitive and makes sense" and our reporting as "pretty transparent and upfront about the costs." We will follow your suggestions by sharpening Sec. 2.3's threat model, moving internal code names to App. A.5, and defining `atom`, `admission`, and 4-state rules in Sec. 3.1 (see **Gen. §1–§4**).

### Q1: Threat Model & Root/Frida
We apologize for not making our defense-in-depth role clearer in Sec. 2.3. First, in cooperative hybrid apps (banking/e-commerce RBA), sensitive flows run in WebView/H5 (or linked browsers) where servers check JS fingerprints. Four cheap, **non-root** surfaces alter only Web while Native/Host stay intact: (1) CDP, (2) MITM/JS injection, (3) non-root WebView wrappers, and (4) paired-browser extensions/stealth drivers (and the server never trusts Native blindly alone). Second, for Root/Frida/Xposed, HybridGuard creates **cost asymmetry**, pushing attackers from trivial Web spoofing to costly multi-layer hooking; rooted full-stack hooking is complemented by Play Integrity/RASP.

### Q2: Cross-Layer Value Beyond +9 & Unseen Recipes (E2)
We apologize for letting Table 3 obscure cross-layer depth. First, beyond Table 3's +9 (**Gen. §1**), across 126 attacks `R_REL` fires **36/126** vs. 18/126 for `W>8` (catching 9/9 Playwright + 9/9 Puppeteer, `W=8`, masked by UA/platform). On specialists/p60: mem 18/18 vs. 0/18 (`W>8`: 6/18), legit TZ FP 0/6 vs. 6/6, Host geom. FP 0/66 vs. 6/66, p60 App TZ 2/2 vs. 0/2 (FP 0/46 vs. 12/46).

Second, on unseen recipes (**E2**), we hold out **both** outer env *and* target recipe(s) from training/quantile fitting (MTC 630 kept; full refit matches frozen model 3/3), comparing data-driven reselection vs. keeping both zero-param invariants (`R_REL`,`R_TZ`) as a feasible prior (**0/252 FP**):

|Doubly Held-Out Split|Rec.|Data-Driven|+ Prior|
|---|---|---|---|
|LORO: shared/invariant|9|72/81|**81/81** (TZ 0→9/9)|
|LORO: isolated single-attr|3|9/27|9/27 (mime 9/9; lang/scr 0/9)|
|LORO: all non-probe|12|81/108|**90/108**|
|LORO: all 14|14|81/126|**90/126**|
|LOFO: 8 boundary→4 tool|4|**36/36**|**36/36**|
|LOFO: 4 tool→8 boundary|8|45/72|**54/72** (TZ 0→9/9)|

Zero-param invariants generalize zero-shot (**81/81**), while unseen isolated spoofs (lang/screen) need training examples—confirming our invariant focus (mime hits 9/9 via Stealth).

### Q3: Interpreting 0/252 FP (+ E1)
We apologize for not distinguishing our normal cohorts' roles clearer. First, 0/252 is a **within-run baseline/restoration check** (`pre` clean, `post` restored), not a cross-device FPR. Second, cross-device evidence comes from: (1) **MTC 891** (not 891 distinct physical devices; 44/40 mfr., 868 models, 17 releases), 100% model-disjoint (`dev` 0/142, `res` 0/116 vs. `disc`); (2) legit dynamic shifts (6 TZ, 6 layout/zoom/rotation each, 2 browser lang); (3) **E1 `app_only_177`** (654 rows, 0 refits, `SOURCE_AUDIT.md`, 28/27 mfr., 320 models): **4/584 (U=70)** (f01/f02; all `inner_height>710`), **0/584 (U=70)** (f03) vs. 654/654 No-MTC-Cap; **0/191 (U=40)** on 107 unseen-vs-`disc` models (231 rows); **0/19 (U=34)** on 14 unseen-vs-891 models incl. `ZUK` (53 rows). *(Gen. §4: prior `CAP8__WEBGL50` diagnostic replay, not untouched blind test.)*

### Q4: Where `U`/`FAILED`/`EMPTY_MODEL` Act (E1 + E3)
We apologize for not foregrounding where 4-state decisions act. First, all-zero counts occur only on the clean 378-row main set; 4-state rules already govern: (1) MTC 891 (**65/891 U**, 51/8/6; `+C1` `disc` U 51→63); (2) admission (WebGL1/Webdriver 891/891 U rejected <90%); (3) selection (`S12` rejected at 566/630, 89.84%<90%); (4) `v16-DEGRADE` (`U` in 304 ms while legacy stays `F`). Second, on **E1 `partial`** (11 rows missing WebView/Web), Integrated App emits **FAILED=11** (`Web-only`: **U=11**). On **E3** (378 ctrl, own fold):

|Fault|Atk (126)|FO FN|Norm (252)|FC FP|`APP_TREE` Norm|
|---|---|---|---|---|---|
|baseline|105/21/0/0|21|0/252/0/0|0|0/252/0/0|
|drop mem (`0`)|96/0/30/0|30|0/0/252/0|252|0/252/0/0|
|drop `user_agent`|78/0/48/0|48|0/0/252/0|252|**252/0/0/0**|
|DST crossing|96/0/30/0|30|0/0/252/0|252|0/252/0/0|
|binding mismatch|0/0/0/126|126|0/0/0/252|252|0/0/0/252|
|unselected→U/FAIL|**105/21/0/0**|21|**0/252/0/0**|0|atk **0/126**/FAIL|

*(T/F/U/FAIL; FO/FC=fail-open/closed.)* Masking **166/177** unselected raw fields on `mtc/reserved` (117) gives **0/351** diffs; mem-spec shifts 18 T→U, TZ-spec shifts 6 T→U under DST. On `app_only_177`, `APP_TREE` forces F=654 (U=0) despite 80 `U` rows (its wrapper propagates `FAILED=11` on `partial`).
