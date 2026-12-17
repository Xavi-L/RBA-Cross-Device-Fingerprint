# E2: Generalization Stress Tests (LORO / LOFO / Leave-Attribute-Out)

- Generated (UTC): `2026-12-17T08:30:18.966059+00:00`
- Repro command: `deliverables/cross_endpoint_four_view_comparison_v1/.runtime/bin/python -B deliverables/rebuttal_submission55_v1/e2_leave_out/run.py`
- Full-fold selector parity vs frozen `APP_FULL`: **`True`** (3/3 exact clause match)
- Note: E2a and E2b are **doubly held out** (outer emulator environment + held-out recipe(s) both excluded from training and quantile fitting; MTC discovery 630 kept for budget/coverage constraints).

## 1. E2a: Leave-One-Recipe-Out (LORO, doubly held out)

### Totals by Recipe Category

| Category | Recipes | Data-Driven (`T/N`, `FP`) | With Zero-Param Prior (`T/N`, `FP`) |
| :--- | ---: | :---: | :---: |
| Shared-signal / invariant-backed | 9 | `72/81`, FP `0/162` | `81/81`, FP `0/162` |
| Isolated single-attribute | 3 | `9/27`, FP `0/54` | `9/27`, FP `0/54` |
| All non-probe (12) | 12 | `81/108`, FP `0/216` | `90/108`, FP `0/216` |
| Observability-boundary probes | 2 | `0/18`, FP `0/36` | `0/18`, FP `0/36` |
| All 14 recipes | 14 | `81/126`, FP `0/252` | `90/126`, FP `0/252` |

### Per-Recipe Breakdown (9 attacks, 18 normals each)

| Recipe | Bucket | Data-Driven `T/9` | With Prior `T/9` |
| :--- | :--- | ---: | ---: |
| `w6-tool-054-legacy-default-v1` | `shared_or_invariant` | `9/9` | `9/9` |
| `w6-tool-055-legacy-default-v1` | `shared_or_invariant` | `9/9` | `9/9` |
| `w6-tool-056-legacy-default-v1` | `shared_or_invariant` | `9/9` | `9/9` |
| `w6-tool-058-legacy-default-v1` | `shared_or_invariant` | `9/9` | `9/9` |
| `w9-rule-boundary-cdp-ua-only-v1` | `shared_or_invariant` | `9/9` | `9/9` |
| `w9-rule-boundary-cdp-platform-only-v1` | `shared_or_invariant` | `9/9` | `9/9` |
| `w9-rule-boundary-cdp-ua-platform-desktop-v1` | `shared_or_invariant` | `9/9` | `9/9` |
| `w9-stealth-boundary-languages-only-v1` | `isolated_single_attr` | `0/9` | `0/9` |
| `w9-stealth-boundary-plugins-mime-v1` | `isolated_single_attr` | `9/9` | `9/9` |
| `w10-cdp-emulation-timezone-only-v1` | `shared_or_invariant` | `0/9` | `9/9` |
| `w9-rule-boundary-cdp-resource-pair-v1` | `shared_or_invariant` | `9/9` | `9/9` |
| `w10-cdp-emulation-screen-metrics-only-v1` | `isolated_single_attr` | `0/9` | `0/9` |
| `w9-rule-boundary-cdp-webdriver-only-v1` | `observability_probe` | `0/9` | `0/9` |
| `w9-stealth-boundary-webgl-pair-v1` | `observability_probe` | `0/9` | `0/9` |

## 2. E2b: Leave-One-Family-Out (LOFO, doubly held out)

| Transfer | Data-Driven (`T/N`, `FP`) | With Zero-Param Prior (`T/N`, `FP`) |
| :--- | :---: | :---: |
| `boundary8_to_tool4` | `36/36`, FP `0/72` | `36/36`, FP `0/72` |
| `tool4_to_boundary8` | `45/72`, FP `0/144` | `54/72`, FP `0/144` |

## 3. E2c: Leave-Attribute-Out / Leave-Relation-Out (3-fold LOEO)

| Masked Group | Attack `T/126` | Normal `FP/252` | MTC `disc/dev/res` `T` (fold 01) | MTC `disc` `U` (fold 01) |
| :--- | ---: | ---: | :---: | ---: |
| `baseline_none` | `105/126` | `0/252` | `6/1/1` | `51` |
| `drop_ua_platform` | `78/126` | `0/252` | `6/1/1` | `51` |
| `drop_mime_types` | `105/126` | `0/252` | `6/1/1` | `51` |
| `drop_languages` | `96/126` | `0/252` | `6/1/1` | `51` |
| `drop_memory` | `96/126` | `0/252` | `6/1/1` | `3` |
| `drop_timezone` | `96/126` | `0/252` | `6/1/1` | `51` |

### Random Candidate Atom Masking (3 seeds: 101, 202, 303)

- `random_mask_20pct`: mean **`101.0/126`** (seed 101: 102/126 (FP 0); seed 202: 102/126 (FP 0); seed 303: 99/126 (FP 0))
- `random_mask_40pct`: mean **`91.0/126`** (seed 101: 96/126 (FP 0); seed 202: 96/126 (FP 0); seed 303: 81/126 (FP 0))
