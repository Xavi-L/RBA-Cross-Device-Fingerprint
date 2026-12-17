# E3: Missingness, Ambiguity, and Binding Fault Injection (4-State vs Binary)

- Generated (UTC): `2026-12-17T08:21:37.812350+00:00`
- Repro command: `deliverables/cross_endpoint_four_view_comparison_v1/.runtime/bin/python -B deliverables/rebuttal_submission55_v1/e3_fault_injection/run.py`
- Active tzdb: `2026f` (frozen pin: `2026c`)
- Note: Stochastic scenarios (`random_selected_10pct/30pct`) are averaged over 3 seeds `[101, 202, 303]` (and pooled totals across 3 seeds are shown in `summary.csv` / table; divide by 3 for per-seed counts).

## 1. Raw-Field On-Demand Projection Check (`mtc/reserved`, N=117)

- Masked `166` / `177` unselected `app.*` fields (keeping `11` selected operands) and re-ran frozen `adapt_mtc_row` + `APP_FULL` across 3 folds.
- State diffs vs baseline: **`0` / `351`**.

## 2. Controlled Held-Out Attack (N=126, own outer fold) & Normal (N=252, own outer fold)

| Scenario | Attack 4-State (`T/F/U/FAIL`) | Fail-Open `FN` | Tree `FN` | Normal 4-State (`T/F/U/FAIL`) | Fail-Closed `FP` | Tree (`T/F/U/FAIL`) |
| :--- | :---: | ---: | ---: | :---: | ---: | :---: |
| `baseline` | `105/21/0/0` | `21` | `54` | `0/252/0/0` | `0` | `0/252/0/0` |
| `drop_device_memory_zero` | `96/0/30/0` | `30` | `54` | `0/0/252/0` | `252` | `0/252/0/0` |
| `drop_device_memory_null` | `96/0/30/0` | `30` | `54` | `0/0/252/0` | `252` | `0/252/0/0` |
| `drop_native_total_memory` | `96/0/30/0` | `30` | `54` | `0/0/252/0` | `252` | `0/252/0/0` |
| `drop_native_timezone_id` | `96/0/30/0` | `30` | `54` | `0/0/252/0` | `252` | `0/252/0/0` |
| `drop_languages` | `96/0/30/0` | `30` | `72` | `0/0/252/0` | `252` | `0/252/0/0` |
| `drop_user_agent` | `78/0/48/0` | `48` | `0` | `0/0/252/0` | `252` | `252/0/0/0` |
| `drop_mime_types_count` | `87/0/39/0` | `39` | `54` | `0/0/252/0` | `252` | `0/252/0/0` |
| `drop_joint_mem_tz` | `87/0/39/0` | `39` | `54` | `0/0/252/0` | `252` | `0/252/0/0` |
| `random_selected_10pct` | `280/27/71/0` | `98` | `133` | `0/273/483/0` | `483` | `141/615/0/0` |
| `random_selected_30pct` | `183/1/194/0` | `195` | `87` | `0/28/728/0` | `728` | `365/391/0/0` |
| `dst_transition_crossing` | `96/0/30/0` | `30` | `54` | `0/0/252/0` | `252` | `0/252/0/0` |
| `binding_session_mismatch` | `0/0/0/126` | `126` | `0` | `0/0/0/252` | `252` | `0/0/0/252` |
| `binding_time_session_mismatch` | `0/0/0/126` | `126` | `0` | `0/0/0/252` | `252` | `0/0/0/252` |
| `operand_type_corrupt_mime_str` | `0/0/0/126` | `126` | `0` | `0/0/0/252` | `252` | `0/0/0/252` |
| `operand_type_corrupt_memory_str` | `96/0/30/0` | `30` | `54` | `0/0/252/0` | `252` | `0/252/0/0` |
| `drop_unselected_atoms_to_U` | `105/21/0/0` | `21` | `126` | `0/252/0/0` | `0` | `0/252/0/0` |
| `drop_unselected_atoms_to_FAILED` | `105/21/0/0` | `21` | `0` | `0/252/0/0` | `0` | `0/0/0/252` |

## 3. Specialists & MTC Reserved (Fold 01 shown; all 3 folds in `metrics.json`)

| Scenario | Mem Eff (18) `T/F/U/FAIL` | TZ Eff (6) `T/F/U/FAIL` | TZ Norm (30) `T/F/U/FAIL` | MTC Res (117) `T/F/U/FAIL` | MTC Res Tree `T/F/U/FAIL` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `baseline` | `18/0/0/0` | `6/0/0/0` | `0/30/0/0` | `1/110/6/0` | `0/117/0/0` |
| `drop_device_memory_zero` | `0/0/18/0` | `6/0/0/0` | `0/0/30/0` | `1/0/116/0` | `0/117/0/0` |
| `drop_device_memory_null` | `0/0/18/0` | `6/0/0/0` | `0/0/30/0` | `1/0/116/0` | `0/117/0/0` |
| `drop_native_total_memory` | `0/0/18/0` | `6/0/0/0` | `0/0/30/0` | `1/0/116/0` | `0/117/0/0` |
| `drop_native_timezone_id` | `18/0/0/0` | `0/0/6/0` | `0/0/30/0` | `1/0/116/0` | `0/117/0/0` |
| `drop_languages` | `18/0/0/0` | `6/0/0/0` | `0/0/30/0` | `1/0/116/0` | `0/117/0/0` |
| `drop_user_agent` | `18/0/0/0` | `6/0/0/0` | `0/0/30/0` | `1/0/116/0` | `0/117/0/0` |
| `drop_mime_types_count` | `18/0/0/0` | `6/0/0/0` | `0/0/30/0` | `1/0/116/0` | `0/117/0/0` |
| `drop_joint_mem_tz` | `0/0/18/0` | `0/0/6/0` | `0/0/30/0` | `1/0/116/0` | `0/117/0/0` |
| `random_selected_10pct` | `45/0/9/0` | `15/0/3/0` | `0/33/57/0` | `3/126/222/0` | `0/351/0/0` |
| `random_selected_30pct` | `24/0/30/0` | `6/0/12/0` | `0/5/85/0` | `3/12/336/0` | `0/351/0/0` |
| `dst_transition_crossing` | `18/0/0/0` | `0/0/6/0` | `0/0/30/0` | `1/0/116/0` | `0/117/0/0` |
| `binding_session_mismatch` | `0/0/0/18` | `0/0/0/6` | `0/0/0/30` | `0/0/0/117` | `0/0/0/117` |
| `binding_time_session_mismatch` | `0/0/0/18` | `0/0/0/6` | `0/0/0/30` | `0/0/0/117` | `0/0/0/117` |
| `operand_type_corrupt_mime_str` | `0/0/0/18` | `0/0/0/6` | `0/0/0/30` | `0/0/0/117` | `0/0/0/117` |
| `operand_type_corrupt_memory_str` | `0/0/18/0` | `6/0/0/0` | `0/0/30/0` | `1/0/116/0` | `0/117/0/0` |
| `drop_unselected_atoms_to_U` | `18/0/0/0` | `6/0/0/0` | `0/30/0/0` | `1/110/6/0` | `0/117/0/0` |
| `drop_unselected_atoms_to_FAILED` | `18/0/0/0` | `6/0/0/0` | `0/30/0/0` | `1/110/6/0` | `0/0/0/117` |

- **DST transition crossing TZ atom reason check**: `{'value': None, 'available': False, 'evaluation_status': 'OK', 'reason': 'TIMEZONE_DEVICE_INTERVAL_CROSSES_OFFSET_CHANGE'}`
