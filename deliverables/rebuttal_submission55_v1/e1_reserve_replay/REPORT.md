# E1: Frozen-Model Replay on `reserve_app_only_177` (654) & `reserve_partial` (11)

- Generated (UTC): `2026-12-17T08:17:35.850423+00:00`
- Repro command: `deliverables/cross_endpoint_four_view_comparison_v1/.runtime/bin/python -B deliverables/rebuttal_submission55_v1/e1_reserve_replay/run.py`
- Active tzdb: `2026f` (frozen pin: `2026c`)
- Refits: `0`
- **Disclosure**: reserve_app_only_177 (654) never entered B_REL_TZ / App177 selection, training, or development evaluation, and is documented in dataset_release/hybridguard_v1/SOURCE_AUDIT.md. However, it was previously evaluated in a diagnostic replay (deliverables/mtc_cap8_replay_v1, 2026-10-02) using early unconstrained CAP8__WEBGL50 models, so it is reported as a frozen historical reserve replay rather than an untouched blind test set.

## 1. Inventory & Key Parity

- `app_only_177`: `N=654`, brands=`28`, models=`320`, APIs=`15`, collector versions=`{'11': 519, '9': 135}`.
- App key parity vs `paired_244`: `177` keys, `0` rows with diff.
- Unseen vs `discovery 630`: `107` models, `231` records.
- Unseen vs all `primary 891`: `14` models, `53` records, new brands=`['ZUK']`.
- `reserve_partial`: `N=11`, splits=`{'discovery': 9, 'reserved_validation': 2}`, load_issues=`0`, adapt_errors=`0`.

## 2. Replay Results (fold 01 ; fold 02 ; fold 03 — `T/defined (U, FAILED)`)

### All `reserve_app_only_177` (N=654)

| Scheme | Fold 01 ; Fold 02 ; Fold 03 |
| :--- | :--- |
| `APP_FULL` | 4/584 (U=70, FAILED=0) ; 4/584 (U=70, FAILED=0) ; 0/584 (U=70, FAILED=0) |
| `A_NO_MTC_CAP` | 654/654 (U=0, FAILED=0) ; 654/654 (U=0, FAILED=0) ; 654/654 (U=0, FAILED=0) |
| `A_APP_WEB_ONLY` | 4/630 (U=24, FAILED=0) ; 4/630 (U=24, FAILED=0) ; 0/630 (U=24, FAILED=0) |
| `A_NO_MEMORY_REL` | 4/629 (U=25, FAILED=0) ; 4/629 (U=25, FAILED=0) ; 0/629 (U=25, FAILED=0) |
| `A_NO_TIMEZONE_REL` | 4/585 (U=69, FAILED=0) ; 4/585 (U=69, FAILED=0) ; 0/585 (U=69, FAILED=0) |
| `APP_TREE` | 0/654 (U=0, FAILED=0) ; 0/654 (U=0, FAILED=0) ; 0/654 (U=0, FAILED=0) |

### Unseen Models vs `discovery 630` (N=231)

| Scheme | Fold 01 ; Fold 02 ; Fold 03 |
| :--- | :--- |
| `APP_FULL` | 0/191 (U=40, FAILED=0) ; 0/191 (U=40, FAILED=0) ; 0/191 (U=40, FAILED=0) |
| `A_NO_MTC_CAP` | 231/231 (U=0, FAILED=0) ; 231/231 (U=0, FAILED=0) ; 231/231 (U=0, FAILED=0) |
| `A_APP_WEB_ONLY` | 0/208 (U=23, FAILED=0) ; 0/208 (U=23, FAILED=0) ; 0/208 (U=23, FAILED=0) |
| `A_NO_MEMORY_REL` | 0/208 (U=23, FAILED=0) ; 0/208 (U=23, FAILED=0) ; 0/208 (U=23, FAILED=0) |
| `A_NO_TIMEZONE_REL` | 0/191 (U=40, FAILED=0) ; 0/191 (U=40, FAILED=0) ; 0/191 (U=40, FAILED=0) |
| `APP_TREE` | 0/231 (U=0, FAILED=0) ; 0/231 (U=0, FAILED=0) ; 0/231 (U=0, FAILED=0) |

### Unseen Models vs all `primary 891` (N=53)

| Scheme | Fold 01 ; Fold 02 ; Fold 03 |
| :--- | :--- |
| `APP_FULL` | 0/19 (U=34, FAILED=0) ; 0/19 (U=34, FAILED=0) ; 0/19 (U=34, FAILED=0) |
| `A_NO_MTC_CAP` | 53/53 (U=0, FAILED=0) ; 53/53 (U=0, FAILED=0) ; 53/53 (U=0, FAILED=0) |
| `A_APP_WEB_ONLY` | 0/31 (U=22, FAILED=0) ; 0/31 (U=22, FAILED=0) ; 0/31 (U=22, FAILED=0) |
| `A_NO_MEMORY_REL` | 0/31 (U=22, FAILED=0) ; 0/31 (U=22, FAILED=0) ; 0/31 (U=22, FAILED=0) |
| `A_NO_TIMEZONE_REL` | 0/19 (U=34, FAILED=0) ; 0/19 (U=34, FAILED=0) ; 0/19 (U=34, FAILED=0) |
| `APP_TREE` | 0/53 (U=0, FAILED=0) ; 0/53 (U=0, FAILED=0) ; 0/53 (U=0, FAILED=0) |

### `reserve_partial` (N=11)

| Scheme | Fold 01 ; Fold 02 ; Fold 03 |
| :--- | :--- |
| `APP_FULL` | 0/0 (U=0, FAILED=11) ; 0/0 (U=0, FAILED=11) ; 0/0 (U=0, FAILED=11) |
| `A_NO_MTC_CAP` | 0/0 (U=0, FAILED=11) ; 0/0 (U=0, FAILED=11) ; 0/0 (U=0, FAILED=11) |
| `A_APP_WEB_ONLY` | 0/0 (U=11, FAILED=0) ; 0/0 (U=11, FAILED=0) ; 0/0 (U=11, FAILED=0) |
| `A_NO_MEMORY_REL` | 0/0 (U=0, FAILED=11) ; 0/0 (U=0, FAILED=11) ; 0/0 (U=0, FAILED=11) |
| `A_NO_TIMEZONE_REL` | 0/0 (U=0, FAILED=11) ; 0/0 (U=0, FAILED=11) ; 0/0 (U=0, FAILED=11) |
| `APP_TREE` | 0/0 (U=0, FAILED=11) ; 0/0 (U=0, FAILED=11) ; 0/0 (U=0, FAILED=11) |

## 3. `APP_FULL` Alarm Attribution on `reserve_app_only_177` (654)

- `WEBGL1-LOEO-v1-01`: `4` alarms; by rule `{'CONTROL:app.web_data.screen_layer.inner_height:LE:710.0:NEGATIVE': 4}`
- `WEBGL1-LOEO-v1-02`: `4` alarms; by rule `{'CONTROL:app.web_data.screen_layer.inner_height:LE:710.0:NEGATIVE': 4}`
- `WEBGL1-LOEO-v1-03`: `0` alarms; by rule `{}`

## 4. `reserve_partial` (11) Per-Record Summary (`APP_FULL` vs `APP_TREE`)

- `mtc-pair-hgpair-v1-c339b3108000c458bd181875` (reserved_validation, missing=['webview_data', 'web_data']): `APP_FULL=['FAILED', 'FAILED', 'FAILED']`, `APP_TREE=['FAILED', 'FAILED', 'FAILED']`
- `mtc-app-6b164f8246a8bad2160c885e` (discovery, missing=['webview_data', 'web_data']): `APP_FULL=['FAILED', 'FAILED', 'FAILED']`, `APP_TREE=['FAILED', 'FAILED', 'FAILED']`
- `mtc-app-cc5dd97f0dd5a174e32e85ae` (discovery, missing=['webview_data', 'web_data']): `APP_FULL=['FAILED', 'FAILED', 'FAILED']`, `APP_TREE=['FAILED', 'FAILED', 'FAILED']`
- `mtc-app-6940164bef957b0a552eb536` (reserved_validation, missing=['webview_data', 'web_data']): `APP_FULL=['FAILED', 'FAILED', 'FAILED']`, `APP_TREE=['FAILED', 'FAILED', 'FAILED']`
- `mtc-app-e8d61483b8f78084cc707773` (discovery, missing=['webview_data', 'web_data']): `APP_FULL=['FAILED', 'FAILED', 'FAILED']`, `APP_TREE=['FAILED', 'FAILED', 'FAILED']`
- `mtc-app-4beb0fc57b9b225ae83fa0cb` (discovery, missing=['webview_data', 'web_data']): `APP_FULL=['FAILED', 'FAILED', 'FAILED']`, `APP_TREE=['FAILED', 'FAILED', 'FAILED']`
- `mtc-app-4151e15edf0612b1894abc00` (discovery, missing=['webview_data', 'web_data']): `APP_FULL=['FAILED', 'FAILED', 'FAILED']`, `APP_TREE=['FAILED', 'FAILED', 'FAILED']`
- `mtc-app-f6e541abcd3c3099f4450e49` (discovery, missing=['webview_data', 'web_data']): `APP_FULL=['FAILED', 'FAILED', 'FAILED']`, `APP_TREE=['FAILED', 'FAILED', 'FAILED']`
- `mtc-app-fefae9672bc3b1d5de0e9950` (discovery, missing=['webview_data', 'web_data']): `APP_FULL=['FAILED', 'FAILED', 'FAILED']`, `APP_TREE=['FAILED', 'FAILED', 'FAILED']`
- `mtc-app-ee8a0a63bb4aa9f872f775a0` (discovery, missing=['webview_data', 'web_data']): `APP_FULL=['FAILED', 'FAILED', 'FAILED']`, `APP_TREE=['FAILED', 'FAILED', 'FAILED']`
- `mtc-app-fd11977c248d12b3be9956c1` (discovery, missing=['webview_data', 'web_data']): `APP_FULL=['FAILED', 'FAILED', 'FAILED']`, `APP_TREE=['FAILED', 'FAILED', 'FAILED']`
