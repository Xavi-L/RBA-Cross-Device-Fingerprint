Thank you for the thorough review, appreciation of our transparency, and willingness to accept. See **General §1–§4** for shared tables.

### Q1. Threat Model & Root/Frida
In cooperative hybrid apps (banking/e-commerce RBA), sensitive flows run in WebView/H5 (or OAuth-linked browsers), and servers verify JS-reported fingerprints. Four cheap, **non-root** surfaces alter only Web while leaving Native/Host intact: (1) CDP/remote debugging, (2) MITM/JS injection, (3) non-root multi-account/repackaged WebView wrappers, and (4) paired-browser spoofing extensions/stealth drivers. (Per Sec. 2.3, the server never trusts Native blindly alone—it checks cross-layer consistency.)

HybridGuard adds **defense-in-depth via cost asymmetry**, pushing attackers from cheap non-root Web spoofing to costly cross-layer hooking. Rooted attackers using Frida/Xposed to **simultaneously and consistently** hook Native+Host+Web cannot be caught by consistency alone; they are **explicitly excluded standalone** and require Play Integrity/Key Attestation + RASP. We will sharpen Sec. 2.3.

### Q2. Beyond +9 & Unseen Recipes (E2)
**Beyond Table 3's +9 (Gen. §1):** Table 3 masks single-rule depth: across 126 attacks, `R_REL` fires **36/126** vs. 18/126 for `W>8` (uniquely catching 9/9 Playwright + 9/9 Puppeteer, `W=8`, hidden by UA/platform). On specialists/p60: mem 18/18 vs. 0/18 (`W>8`: 6/18), legit TZ FP 0/6 vs. 6/6, Host geom. FP 0/66 vs. 6/66, p60 App TZ 2/2 vs. 0/2 (FP 0/46 vs. 12/46).

**Doubly held-out recipes (E2):** Excluding **both** outer env *and* target recipe(s) from training and quantile fitting (MTC 630 kept; full refit matches frozen model 3/3), we compare data-driven reselection vs. keeping both zero-param invariants (`R_REL`,`R_TZ`) as a feasible prior (**0/252 FP**):

|Doubly Held-Out Split|Rec.|Data-Driven|+ Prior|
|---|---|---|---|
|LORO: shared/invariant|9|72/81|**81/81** (TZ 0→9/9)|
|LORO: isolated single-attr|3|9/27|9/27 (mime 9/9; lang/scr 0/9)|
|LORO: all non-probe|12|81/108|**90/108**|
|LORO: all 14|14|81/126|**90/126**|
|LOFO: 8 boundary→4 tool|4|**36/36**|**36/36**|
|LOFO: 4 tool→8 boundary|8|45/72|**54/72** (TZ 0→9/9)|

*Limit:* Supervised selection misses unseen isolated spoofs (languages/screen), showing why zero-param invariants generalize zero-shot (mime hits 9/9 via Stealth).

### Q3. Interpreting 0/252 FP (+ E1)
0/252 is **not** a cross-device FPR; it is a **within-run baseline/restoration sanity check** (`pre` clean, `post` restored). Cross-device evidence comes from: (1) **MTC 891** (not 891 distinct physical devices; 44/40 manufacturers, 868 models, 17 releases), 100% model-disjoint (`dev` 0/142, `res` 0/116 vs. `disc`); (2) legit dynamic shifts (6 TZ, 6 layout/zoom/rotation each, 2 browser language); (3) **E1 `app_only_177`** (654 rows, 0 refits, `SOURCE_AUDIT.md`, 28/27 mfr., 320 models): **4/584 (U=70)** (f01/f02; all `inner_height>710`), **0/584 (U=70)** (f03) vs. 654/654 No-MTC-Cap; **0/191 (U=40)** on 107 unseen-vs-`disc` models (231 rows); **0/19 (U=34)** on 14 unseen-vs-891 models incl. `ZUK` (53 rows). *(Gen. §4: prior `CAP8__WEBGL50` diagnostic replay, not an untouched blind test.)*

### Q4. Where `U`/`FAILED`/`EMPTY_MODEL` Act (E1 + E3)
All-zero counts occur only on the clean, complete 378-row main set. They already act in 4 places: (1) MTC 891: **65/891 U** (51/8/6; `+C1` lifts `disc` U 51→63); (2) admission: WebGL1/Webdriver (891/891 U) rejected <90%; (3) selection: `S12` rejected at 566/630 (89.84%<90%); (4) runtime fault `v16-DEGRADE` returns `U` in 304 ms (2 attempts) while legacy atoms stay `F`.

On **E1 `partial`** (11 rows missing WebView/Web), Integrated App outputs **FAILED=11** (`Web-only`: **U=11**). On **E3** (378 ctrl, own fold):

|Fault|Atk (126)|FO FN|Norm (252)|FC FP|`APP_TREE` Norm|
|---|---|---|---|---|---|
|baseline|105/21/0/0|21|0/252/0/0|0|0/252/0/0|
|drop mem (`0`)|96/0/30/0|30|0/0/252/0|252|0/252/0/0|
|drop `user_agent`|78/0/48/0|48|0/0/252/0|252|**252/0/0/0**|
|DST crossing|96/0/30/0|30|0/0/252/0|252|0/252/0/0|
|binding mismatch|0/0/0/126|126|0/0/0/252|252|0/0/0/252|
|unselected→U/FAIL|**105/21/0/0**|21|**0/252/0/0**|0|atk **0/126**/FAIL|

*(T/F/U/FAIL; FO/FC=fail-open/closed.)* Masking **166/177** unselected raw fields on `mtc/reserved` (117) gives **0/351** diffs. Mem-spec shifts 18 T→U; TZ-spec shifts 6 T→U under DST. On `app_only_177`, `APP_TREE` forces F=654 (U=0) despite 80 `U` rows (its wrapper propagates `FAILED=11` on `partial`).

**W2:** See **Gen. §3**; camera-ready moves internal code names to App. A.5 and defines core primitives in Sec. 3.1.
