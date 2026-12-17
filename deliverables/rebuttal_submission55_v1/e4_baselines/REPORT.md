# E4: Diverse ML Baselines (E4a) & Intra-Web Spatial/Temporal Proxies (E4b)

- Generated (UTC): `2026-12-17T08:28:40.493995+00:00`
- Repro command: `deliverables/cross_endpoint_four_view_comparison_v1/.runtime/bin/python -B deliverables/rebuttal_submission55_v1/e4_baselines/run.py`
- `DT_d3` parity vs frozen `APP_TREE`: `{'WEBGL1-LOEO-v1-01': True, 'WEBGL1-LOEO-v1-02': True, 'WEBGL1-LOEO-v1-03': True}`
- Records with `>=1` unknown atom forced binary by ML baselines (fold 01/02/03): `{'WEBGL1-LOEO-v1-01': {'ctrl_outer_with_U': 15, 'mtc_all891_with_U': 73, 'n_atoms': 63}, 'WEBGL1-LOEO-v1-02': {'ctrl_outer_with_U': 15, 'mtc_all891_with_U': 73, 'n_atoms': 63}, 'WEBGL1-LOEO-v1-03': {'ctrl_outer_with_U': 15, 'mtc_all891_with_U': 73, 'n_atoms': 54}}`

## 1. E4a: Diverse ML Baselines (Shared 63/63/54 Atom T/F/U Representation)

*(Triple format `f01/f02/f03` = fold-wise `T` counts; all ML models have `supports_U_FAILED=False`.)*

| Model | Main `T/126` | Main FP/252 | MTC `disc` (630) | MTC `dev` (144) | MTC `res` (117) | Mem Eff (18) | TZ Eff (6) | TZ Legit FP (6) | SC Eff (6) | SC Legit FP (18) | P60 Norm FP (46) | Complexity (f01) |
| :--- | ---: | ---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **`APP_FULL` (4-state)** | **`105`** | **`0`** | `6/6/0` | `1/1/0` | `1/1/0` | `18/18/18` | `6/6/6` | `0/0/0` | `6/6/0` | `6/6/0` | `0/0/0` | `6/6/5 clauses` |
| `DT_d1` | `126` | `252` | `2/2/2` | `1/1/1` | `0/0/0` | `18/18/18` | `6/6/6` | `6/6/6` | `6/6/6` | `18/18/18` | `46/46/46` | `leaves=2, nodes=3, depth=1` |
| `DT_d1_cal` | `126` | `252` | `2/2/2` | `1/1/1` | `0/0/0` | `18/18/18` | `6/6/6` | `6/6/6` | `6/6/6` | `18/18/18` | `46/46/46` | `leaves=2, nodes=3, depth=1` |
| `DT_d2` | `126` | `252` | `2/2/2` | `1/1/1` | `0/0/0` | `18/18/18` | `6/6/6` | `6/6/6` | `6/6/6` | `18/18/18` | `46/46/46` | `leaves=4, nodes=7, depth=2` |
| `DT_d2_cal` | `126` | `252` | `2/2/2` | `1/1/1` | `0/0/0` | `18/18/18` | `6/6/6` | `6/6/6` | `6/6/6` | `18/18/18` | `46/46/46` | `leaves=4, nodes=7, depth=2` |
| `DT_d3` | `72` | `0` | `0/0/0` | `0/0/0` | `0/0/0` | `0/0/0` | `0/0/0` | `0/0/0` | `0/0/0` | `0/0/0` | `2/2/2` | `leaves=5, nodes=9, depth=3` |
| `DT_d3_cal` | `126` | `252` | `2/2/2` | `1/1/1` | `0/0/0` | `18/18/18` | `6/6/6` | `6/6/6` | `6/6/6` | `18/18/18` | `46/46/46` | `leaves=5, nodes=9, depth=3` |
| `DT_d5` | `90` | `0` | `0/0/0` | `0/0/0` | `0/0/0` | `0/0/0` | `6/6/6` | `6/6/0` | `6/6/0` | `6/6/0` | `14/14/2` | `leaves=7, nodes=13, depth=5` |
| `DT_d5_cal` | `126` | `252` | `2/2/2` | `1/1/1` | `0/0/0` | `18/18/18` | `6/6/6` | `6/6/6` | `6/6/6` | `18/18/18` | `46/46/46` | `leaves=7, nodes=13, depth=5` |
| `DT_d8` | `114` | `84` | `0/0/0` | `0/0/0` | `0/0/0` | `18/18/18` | `6/6/6` | `6/6/2` | `6/6/6` | `6/6/10` | `14/14/34` | `leaves=10, nodes=19, depth=8` |
| `DT_d8_cal` | `125` | `228` | `2/0/2` | `1/0/1` | `0/0/0` | `18/18/18` | `6/6/6` | `6/6/6` | `6/6/6` | `18/12/18` | `46/34/46` | `leaves=10, nodes=19, depth=8` |
| `DT_dNone` | `114` | `84` | `0/0/0` | `0/0/0` | `0/0/0` | `18/18/18` | `6/6/6` | `6/6/2` | `6/6/6` | `6/6/10` | `14/14/34` | `leaves=12, nodes=23, depth=9` |
| `DT_dNone_cal` | `125` | `228` | `0/0/0` | `0/0/0` | `0/0/0` | `18/18/18` | `6/6/6` | `6/6/5` | `6/6/6` | `16/12/16` | `32/34/46` | `leaves=12, nodes=23, depth=9` |
| `LR_L1_C0.1` | `126` | `252` | `630/630/630` | `144/144/144` | `117/117/117` | `18/18/18` | `6/6/6` | `6/6/6` | `6/6/6` | `18/18/18` | `46/46/46` | `nonzero_weights=0, total_features=189` |
| `LR_L1_C0.1_cal` | `0` | `0` | `0/0/0` | `0/0/0` | `0/0/0` | `0/0/0` | `0/0/0` | `0/0/0` | `0/0/0` | `0/0/0` | `0/0/0` | `nonzero_weights=0, total_features=189` |
| `LR_L1_C1.0` | `126` | `252` | `630/630/630` | `144/144/144` | `117/117/117` | `18/18/18` | `6/6/6` | `6/6/6` | `6/6/6` | `18/18/18` | `46/46/46` | `nonzero_weights=0, total_features=189` |
| `LR_L1_C1.0_cal` | `0` | `0` | `0/0/0` | `0/0/0` | `0/0/0` | `0/0/0` | `0/0/0` | `0/0/0` | `0/0/0` | `0/0/0` | `0/0/0` | `nonzero_weights=0, total_features=189` |
| `LR_L1_C10.0` | `126` | `252` | `2/2/2` | `1/1/1` | `0/0/0` | `18/18/18` | `6/6/6` | `6/6/6` | `6/6/6` | `18/18/18` | `46/46/46` | `nonzero_weights=3, total_features=189` |
| `LR_L1_C10.0_cal` | `126` | `252` | `2/2/2` | `1/1/1` | `0/0/0` | `18/18/18` | `6/6/6` | `6/6/6` | `6/6/6` | `18/18/18` | `46/46/46` | `nonzero_weights=3, total_features=189` |
| `LR_L2_C0.1` | `93` | `168` | `0/0/0` | `0/0/0` | `0/0/0` | `18/18/12` | `6/6/4` | `6/6/4` | `6/6/2` | `15/17/10` | `32/32/0` | `nonzero_weights=125, total_features=189` |
| `LR_L2_C0.1_cal` | `126` | `252` | `31/31/27` | `6/6/4` | `3/3/3` | `18/18/18` | `6/6/6` | `6/6/6` | `6/6/6` | `18/18/18` | `46/46/46` | `nonzero_weights=125, total_features=189` |
| `LR_L2_C1.0` | `96` | `168` | `0/0/0` | `0/0/0` | `0/0/0` | `18/18/12` | `6/6/4` | `6/6/4` | `6/6/2` | `9/14/8` | `32/32/0` | `nonzero_weights=125, total_features=189` |
| `LR_L2_C1.0_cal` | `126` | `252` | `31/30/31` | `6/6/4` | `4/4/4` | `18/18/18` | `6/6/6` | `6/6/6` | `6/6/6` | `18/18/18` | `46/46/46` | `nonzero_weights=125, total_features=189` |
| `LR_L2_C10.0` | `100` | `0` | `0/0/0` | `0/0/0` | `0/0/0` | `18/18/17` | `6/6/6` | `5/6/4` | `6/6/4` | `6/6/4` | `0/0/0` | `nonzero_weights=125, total_features=189` |
| `LR_L2_C10.0_cal` | `126` | `252` | `30/30/30` | `6/6/5` | `5/5/4` | `18/18/18` | `6/6/6` | `6/6/6` | `6/6/6` | `18/18/18` | `46/46/46` | `nonzero_weights=125, total_features=189` |
| `RF_100` | `108` | `0` | `0/0/0` | `0/0/0` | `0/0/0` | `18/18/18` | `6/6/6` | `4/5/3` | `6/6/6` | `6/6/4` | `1/1/0` | `trees=100, total_leaves=2018` |
| `RF_100_cal` | `125` | `228` | `20/27/11` | `4/4/2` | `6/8/4` | `18/18/18` | `6/6/6` | `6/6/6` | `6/6/6` | `18/14/16` | `46/34/46` | `trees=100, total_leaves=2018` |
| `GBDT_100` | `114` | `84` | `0/0/0` | `0/0/0` | `0/0/0` | `18/18/18` | `6/6/6` | `0/0/2` | `6/6/6` | `6/6/10` | `10/10/34` | `trees=100, total_leaves=637` |
| `GBDT_100_cal` | `126` | `252` | `15/2/8` | `6/1/2` | `3/0/0` | `18/18/18` | `6/6/6` | `6/6/6` | `6/6/6` | `18/18/18` | `46/46/46` | `trees=100, total_leaves=637` |
| `HGBDT` | `102` | `84` | `2/2/1` | `1/1/0` | `0/0/0` | `18/18/18` | `0/0/2` | `0/0/2` | `6/6/6` | `6/6/10` | `12/12/44` | `iterations=100, total_nodes=1506` |
| `HGBDT_cal` | `126` | `252` | `30/31/22` | `6/6/7` | `9/9/5` | `18/18/18` | `6/6/6` | `6/6/6` | `6/6/6` | `18/18/18` | `46/46/46` | `iterations=100, total_nodes=1506` |

## 2. E4b: Intra-Web Spatial & Temporal Proxy Baselines

### Intra-Web Spatial Proxy (`CAT:NW-006 OR RSR-LANG-FIRST-v1 OR R_WEB8 OR REL:SCREEN_VISUAL_EXCEEDS_LAYOUT:v1`)

- `ctrl_attack_126`: `72/126`
- `ctrl_normal_252`: `0/252`
- `mem_eff_18`: `6/18`
- `mem_eff_4_8_12`: `0/12`
- `mem_eff_16_6`: `6/6`
- `mem_norm_48`: `0/48`
- `tz_eff_6`: `0/6`
- `tz_legit_change_6`: `0/6`
- `sc_eff_6`: `0/6`
- `sc_legit_change_18`: `0/18`
- `mtc_disc_630`: `0/630`
- `mtc_dev_144`: `0/144`
- `mtc_res_117`: `0/117`

### Intra-Web Temporal Proxy (`pre -> change` jump; 0% single-visit cold-start coverage)

- `cold_start_single_visit_coverage`: `0/N (requires prior session observation t-1)`
- `memory_eff_18`: `{'N': 18, 'mem_jump_T': 18, 'any_jump_T': 18}`
- `memory_no_effect_6`: `{'N': 6, 'mem_jump_T': 0, 'any_jump_T': 0}`
- `tz_eff_6`: `{'N': 6, 'tz_jump_T': 6, 'any_jump_T': 6}`
- `tz_legit_change_6`: `{'N': 6, 'tz_jump_T': 6, 'any_jump_T': 6}`
- `sc_eff_6`: `{'N': 6, 'screen_jump_T': 6, 'any_jump_T': 6}`
- `sc_legit_L1_6`: `{'N': 6, 'screen_jump_T': 4, 'any_jump_T': 4}`
- `sc_legit_L2_6`: `{'N': 6, 'screen_jump_T': 6, 'any_jump_T': 6}`
- `sc_legit_L3_6`: `{'N': 6, 'screen_jump_T': 6, 'any_jump_T': 6}`
- `sc_legit_all_18`: `{'N': 18, 'screen_jump_T': 16, 'any_jump_T': 16}`
