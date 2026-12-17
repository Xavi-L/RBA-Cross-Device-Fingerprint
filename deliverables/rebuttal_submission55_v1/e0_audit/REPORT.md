# E0: Archive Deep Audit & Unified Frozen Ledger

- Generated (UTC): `2026-12-17T08:17:54.245004+00:00`
- Repro command: `deliverables/cross_endpoint_four_view_comparison_v1/.runtime/bin/python -B deliverables/rebuttal_submission55_v1/e0_audit/run.py`
- Active tzdb: `2026f` (frozen pin: `2026c`)

## 1. Live-vs-Frozen Prediction Parity (tzdb Check)

- Checked `22626` frozen RETENTION/FITTED predictions across 6 primary schemes.
- Mismatches (decision, state, triggered_rules): **`0/22626`**.

## 2. MTC Cohort Counts (Strictly Separating 1,028 vs 891)

| Cohort | N | Brands (raw / casefold) | Models | Brand-Model | APIs (min–max) | Native mem `<=2 / <=4 / <=8 / >8` |
| :--- | ---: | :---: | ---: | ---: | :---: | :---: |
| paired_244 (all) | 1028 | 44 / 40 | 868 | 868 | 16 (22–37) | 16 / 223 / 574 / 215 |
| primary_891 | 891 | 44 / 40 | 868 | 868 | 16 (22–37) | 15 / 183 / 500 / 193 |
| reserve_app_only_177 | 654 | 28 / 27 | 320 | 320 | 15 (22–36) | 24 / 188 / 333 / 109 |
| reserve_partial | 11 | 1 / 1 | 2 | 2 | 2 (27–28) | 0 / 11 / 0 / 0 |

- **891 web `device_memory`**: `{'0.0': 65, '1.0': 1, '2.0': 40, '4.0': 278, '8.0': 507}`
- **1,028 web `device_memory`**: `{'0.0': 73, '1.0': 1, '2.0': 46, '4.0': 340, '8.0': 568}`
- **Disjointness**: dev vs disc model overlap `0/142` (group overlap `0`); res vs disc model overlap `0/116` (group overlap `0`); dev vs res `0`.
- **reserve_app_only_177 novelty**: `107` models (`231` records) unseen in discovery 630; `14` models (`53` records) unseen in all 891 primary; new brands vs 891: `['ZUK']`.
- **reserve_partial splits**: `{'discovery': 9, 'reserved_validation': 2}`.

## 3. APP_FULL Alarm Attribution on MTC 891

- `WEBGL1-LOEO-v1-01`: `8` alarms; splits `{'discovery': 6, 'development': 1, 'reserved_validation': 1}`; rules `{'CONTROL:app.web_data.screen_layer.inner_height:LE:710.0:NEGATIVE': 8}`
- `WEBGL1-LOEO-v1-02`: `8` alarms; splits `{'discovery': 6, 'development': 1, 'reserved_validation': 1}`; rules `{'CONTROL:app.web_data.screen_layer.inner_height:LE:710.0:NEGATIVE': 8}`
- `WEBGL1-LOEO-v1-03`: `0` alarms; splits `{}`; rules `{}`

## 4. Non-UTC+8 Timezone Records in MTC

- `paired_244` (1,028): `!= -480` = `4`, `> -480` = `4`.
- `primary_891`: `!= -480` = `3`, `> -480` = `3`.

## 5. Web-only `device_memory` Candidate Rejection (3 folds)

- `WEBGL1-LOEO-v1-01` `CONTROL:app.web_data.navigator_layer.device_memory:LE:2.0:NEGATIVE`: MTC `T=554/579` (`U=51`), reasons `['MTC_SET_NORMAL_BUDGET']`
- `WEBGL1-LOEO-v1-02` `CONTROL:app.web_data.navigator_layer.device_memory:LE:2.0:NEGATIVE`: MTC `T=554/579` (`U=51`), reasons `['MTC_SET_NORMAL_BUDGET']`
- `WEBGL1-LOEO-v1-03` `CONTROL:app.web_data.navigator_layer.device_memory:LE:2.0:NEGATIVE`: MTC `T=554/579` (`U=51`), reasons `['MTC_SET_NORMAL_BUDGET']`

## 6. Tool Preset Mapping (`w6-tool-*`)

- `w6-tool-054-legacy-default-v1` -> `playwright` (Playwright), attack `device_memory` = `{'8.0': 9}`, profile `deviceMemory` = `8`, `hardwareConcurrency` = `16`
- `w6-tool-055-legacy-default-v1` -> `puppeteer` (Puppeteer), attack `device_memory` = `{'8.0': 9}`, profile `deviceMemory` = `8`, `hardwareConcurrency` = `10`
- `w6-tool-056-legacy-default-v1` -> `cdp` (Chrome DevTools Protocol), attack `device_memory` = `{'16.0': 9}`, profile `deviceMemory` = `16`, `hardwareConcurrency` = `48`
- `w6-tool-058-legacy-default-v1` -> `stealth` (puppeteer-extra-plugin-stealth), attack `device_memory` = `{'2.0': 9}`, profile `deviceMemory` = `None`, `hardwareConcurrency` = `12`

See `metrics.json` for full frozen deliverable ledger and per-record tables.
