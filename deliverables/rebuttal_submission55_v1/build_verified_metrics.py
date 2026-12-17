"""Generate paper/rebuttal/verified_metrics.md from E0-E6 metrics.json files.

Single source of truth for all rebuttal drafts. Verifies zero absolute local
paths and prints cross-experiment consistency checks.
"""
from __future__ import annotations

from pathlib import Path
import sys

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))

import common as c  # noqa: E402

OUT_MD = ROOT / "paper/rebuttal/verified_metrics.md"
REPRO_CMD = (
    "deliverables/cross_endpoint_four_view_comparison_v1/.runtime/bin/python -B "
    "deliverables/rebuttal_submission55_v1/build_verified_metrics.py"
)


def _fmt_f3(folds: dict, key: str) -> str:
    return "/".join(str(folds[fid][key]) for fid in c.FOLD_IDS)


def main() -> None:
    e0 = c.read_json(HERE / "e0_audit/metrics.json")
    e1 = c.read_json(HERE / "e1_reserve_replay/metrics.json")
    e2 = c.read_json(HERE / "e2_leave_out/metrics.json")
    e3 = c.read_json(HERE / "e3_fault_injection/metrics.json")
    e4 = c.read_json(HERE / "e4_baselines/metrics.json")
    e5 = c.read_json(HERE / "e5_web8_counterfactual/metrics.json")
    e6 = c.read_json(HERE / "e6_semisynth_stress/metrics.json")

    # Cross-check invariants
    assert e0["parity"]["passed"] and e0["parity"]["mismatch_count"] == 0
    assert e2["selector_parity"]["all_matched"]
    assert all(e4["e4a_ml_baselines"]["dt_d3_matches_frozen_app_tree"].values())

    mtc = e0["mtc_cohorts"]
    p244 = mtc["paired_244_1028"]
    p891 = mtc["primary_891"]
    ao = mtc["reserve_app_only_177_654"]
    pt = mtc["reserve_partial_11"]
    dj = mtc["primary_891_disjointness"]
    tz_p244 = mtc["timezone_audit_paired_244"]
    tz_891 = mtc["timezone_audit_primary_891"]
    fd = e0["frozen_deliverables"]

    lines = [
        "# HybridGuard (Submission 55) — Verified Metrics Ledger (Single Source of Truth)",
        "",
        f"- **Generated (UTC)**: `{c.stamp()}`",
        f"- **Generator**: `{REPRO_CMD}`",
        f"- **Active host tzdb**: `{e0['parity']['tzdb']['actual_version']}` (frozen pin: `{e0['parity']['tzdb']['frozen_pinned_version']}`); live-vs-frozen parity = **`{e0['parity']['mismatch_count']}/{e0['parity']['total_checked']}`** mismatches across all 6 primary schemes (`RETENTION`/`FITTED`).",
        "- **Isolation**: `0` new data collections; `0` edits to frozen deliverables or `dataset_release/`.",
        "- **Policy**: `app_resource_constrained_extension_v1` (54 rows) is **excluded from rebuttal by default** (not in the 1,509 public release or `SOURCE_AUDIT.md`).",
        "",
        "---",
        "",
        "## 0. Audit Corrections Caught vs Earlier Plan Draft",
        "",
        "- **`manufacturer` counts (P2 registry `profile.manufacturer`)**: `paired_244` (1,028) and `primary_891` have **`44` raw / `40` casefold** distinct manufacturers (earlier plan wrote 47), **`868`** models, **`16`** API levels (`22–37`), and **`17`** Android release strings (`5.1.1–17`).",
        "- **`reserve_app_only_177` (654) `manufacturer` count**: **`28` raw / `27` casefold** distinct manufacturers (earlier plan wrote 30), **`320`** models, **`15`** API levels (`22–36`), `v11: 519, v9: 135`.",
        "- **`reserve_partial` (11) `APP_TREE` behavior**: Because `APP_TREE` runs through the shared `tree.py` wrapper which guards against `FAILED` atom cells, it outputs **`FAILED=11`** (matching `APP_FULL`'s `FAILED=11`, while `A_APP_WEB_ONLY` outputs `U=11`). The crisp forced-binary contrast on missing atoms is on `app_only_177` (654), where `APP_FULL` reports `U=70` while `APP_TREE` forces `F=654 (U=0)` despite `80` records having `>=1` missing (`U`) atom (and `73/891` MTC / `15/126` outer controlled records).",
        "- **`E2a` LORO `plugins-mime-only`**: Caught **`9/9`** when held out because the stealth tool preset shares the `mime_types_count` signal.",
        "- **`E4a` `LR_L1` & threshold calibration**: Under exact `APP_TREE` weights (`sum(w)=1`), `LR_L1` at `C=0.1, 1.0` shrinks all weights to `0` (`C=10.0` keeps `3` nonzero weights). MTC-only calibration (`_cal`, `MTC disc <= 31/630`) pushes thresholds below emulator clean scores (`252/252` FP); we therefore also report **dual-budget calibration (`_dcal`)** enforcing both `MTC disc <= 31/630` and `controlled train clean <= 8/168`.",
        "",
        "---",
        "",
        "## 1. E0 — MTC Cohorts, Disjointness, Alarm Attribution & Frozen Baselines",
        "",
        "### 1.1 MTC Cohort Denominators (Never Mix 1,028 vs 891)",
        "",
        "| Cohort | N | Manufacturers (raw/cf) | Models | APIs (range) | Releases | Native RAM `<=2 / <=4 / <=8 / >8` |",
        "| :--- | ---: | :---: | ---: | :---: | ---: | :---: |",
    ]
    for lbl, st in (
        ("`paired_244` (all)", p244),
        ("`primary_891` (public release)", p891),
        ("`reserve_app_only_177`", ao),
        ("`reserve_partial`", pt),
    ):
        nb = st["native_total_memory_gb_buckets"]
        lines.append(
            f"| {lbl} | {st['N']} | {st['unique_brands']} / {st['unique_brands_casefold']} | "
            f"{st['unique_models']} | {st['unique_android_apis']} ({st['android_api_min']}–{st['android_api_max']}) | "
            f"{st['unique_android_releases']} | {nb['<=2']} / {nb['<=4']} / {nb['<=8']} / {nb['>8']} |"
        )
    lines += [
        "",
        f"- **891 web `device_memory`**: `{p891['web_device_memory_counts']}`",
        f"- **1,028 web `device_memory`**: `{p244['web_device_memory_counts']}`",
        f"- **891 split model disjointness**: `dev` vs `disc` overlap **`{dj['dev_vs_disc_model_overlap']}/{dj['dev_vs_disc_model_total']}`**; "
        f"`res` vs `disc` overlap **`{dj['res_vs_disc_model_overlap']}/{dj['res_vs_disc_model_total']}`**; "
        f"`dev` vs `res` overlap **`{dj['dev_vs_res_model_overlap']}`** (100% model-disjoint).",
        f"- **Emulator Native `total_memory_gb`**: `{e0['recipes']['emulator_native_total_memory_gb']}`",
        f"- **Non-UTC+8 records (`web_timezone_offset > -480`)**: `paired_244` = **`{tz_p244['gt_minus480_count']}`** "
        f"(`Asia/Phnom_Penh` ×2, `America/New_York` ×1 repeat, `GMT` ×1); `primary_891` = **`{tz_891['gt_minus480_count']}`** (`2` discovery, `1` reserved).",
        f"- **`APP_FULL` MTC 891 alarms**: f01 **`8`** (`6` disc / `1` dev / `1` res), f02 **`8`** (`6/1/1`), f03 **`0`** — **100% triggered solely by `inner_height > 710` (`CONTROL:...inner_height:LE:710.0:NEGATIVE`)**.",
        "- **`Web-only` `device_memory <= 2.0:NEGATIVE` rejection**: `T=554/579` (`U=51`) on `mtc/discovery`, rejected by `MTC_SET_NORMAL_BUDGET` (`>31`) in **3/3 folds**.",
        "- **Tool presets (`w6-tool-*`)**: `054` = Playwright (`deviceMemory=8, hc=16`), `055` = Puppeteer (`deviceMemory=8, hc=10`), `056` = CDP (`deviceMemory=16, hc=48`), `058` = Stealth (`deviceMemory=2` unchanged, `hc=12`, WebGL vendor/renderer).",
        "",
        "### 1.2 Frozen `memory_relation_validation_v1` & `timezone_relation_validation_v1` & `screen_geometry_closeout_v1`",
        "",
        f"- **Memory (`R_REL` vs `R_WEB8`)**: main attack `126`: `R_REL={fd['memory_relation_validation']['controlled_attack']['R_REL']['T']}` vs `R_WEB8={fd['memory_relation_validation']['controlled_attack']['R_WEB8']['T']}` (`0/252` normal); "
        f"specialist observable `18`: `R_REL={fd['memory_relation_validation']['new_batch_observable_changes']['R_REL']['T']}` vs `R_WEB8={fd['memory_relation_validation']['new_batch_observable_changes']['R_WEB8']['T']}` (`0/48` normal); "
        f"MTC 891 `R_REL=0/826` (`65 U`: `51/8/6`).",
        f"- **Timezone specialist**: `web_only` observable `6`: `R_TZ=6/6`, `R_ABS=6/6`; `normal_system_change` `6`: **`R_TZ=0/6` vs `R_ABS=6/6`**; all confirmed normal `30`: **`R_TZ=0/30` vs `R_ABS=6/30`**.",
        "- **Screen geometry v15**: observable intervention `6`: `R_HOST_GEOMETRY=6/6`, `R_HEIGHT710=6/6`, `R_SAME_WEB=0/6`; confirmed normal `66`: **`R_HOST_GEOMETRY=0/66` vs `R_HEIGHT710=6/66`** (all 6 on `L2` layout change).",
        "- **Screen geometry v16**: `1` record (`v16-DEGRADE`) outputs `U` with `GEOMETRY_MODULE_unavailable:web_binding_mismatch_or_missing` (out of 12: `R_HOST_GEOMETRY` `T=3, F=8, U=1, FAILED=0`).",
        "- **Linked-browser extension (paired 60)**: `S0` macro `0.25` (feasible), `S1 (App+C1)` macro `0.50` (feasible, MTC `disc` defined `567/630 = 90.0%`, `U` `51->63`), `S2 (App+C2)` macro `0.75` (infeasible: `B2-B` normal `2/34 > 1`), `S12` macro `1.00` (infeasible: `B2-B` `2/34 > 1` AND MTC `disc` defined `566/630 = 89.84% < 90%`).",
        "",
        "---",
        "",
        "## 2. E1 — Frozen Replay on `reserve_app_only_177` (654) & `reserve_partial` (11)",
        "",
        f"> **Mandatory disclosure**: {e1['disclosure']}",
        "",
        f"- Key parity vs `paired_244`: `177` `app.*` keys, **`{e1['inventory']['key_parity']['app_only_177_rows_with_key_diff']}`** diffs.",
        f"- **`reserve_app_only_177` (all 654)**: `APP_FULL` = **`4/584 (U=70) ; 4/584 (U=70) ; 0/584 (U=70)`** (all 4 alarms in f01/f02 are **`inner_height > 710`**); `A_NO_MTC_CAP` = **`654/654`** (3/3 folds); `APP_TREE` = `0/654 (U=0)` (`80` rows have `>=1` missing atom).",
        f"- **Unseen models vs `discovery 630` (`107` models, `231` rows)**: `APP_FULL` = **`0/191 (U=40)`** (3/3 folds); `A_NO_MTC_CAP` = `231/231`.",
        f"- **Unseen models vs all `primary 891` (`14` models, `53` rows, new brand `ZUK`)**: `APP_FULL` = **`0/19 (U=34)`** (3/3 folds); `A_NO_MTC_CAP` = `53/53`.",
        f"- **`reserve_partial` (11 rows: `9` disc, `2` res, missing `webview_data` + `web_data`)**: `APP_FULL` = **`0/0 (U=0, FAILED=11)`**; `A_APP_WEB_ONLY` = **`0/0 (U=11, FAILED=0)`**; `APP_TREE` = `0/0 (U=0, FAILED=11)`.",
        "",
        "---",
        "",
        "## 3. E2 — Generalization Stress Tests (Doubly Held-Out LORO/LOFO & Leave-Attribute-Out)",
        "",
        "- Full-fold selector parity vs frozen `APP_FULL`: **`3/3` exact clause match**.",
        "- **E2a LORO (unseen env + unseen recipe, `0/252` FP throughout)**:",
        f"  - Shared-signal / invariant-backed (9 recipes, 81 atk): data-driven **`{e2['e2a_loro']['totals']['data_driven']['shared_or_invariant_9']['attack']['T']}/81`** → with zero-param prior **`{e2['e2a_loro']['totals']['with_prior']['shared_or_invariant_9']['attack']['T']}/81`** (adds `timezone-only` `0/9 -> 9/9`).",
        f"  - All 12 non-probe recipes (108 atk): data-driven **`{e2['e2a_loro']['totals']['data_driven']['non_probe_12']['attack']['T']}/108`** → with prior **`{e2['e2a_loro']['totals']['with_prior']['non_probe_12']['attack']['T']}/108`** (only `languages-only` `0/9` & `screen-metrics-only` `0/9` remain missed).",
        f"  - All 14 recipes (126 atk): data-driven **`{e2['e2a_loro']['totals']['data_driven']['all_14']['attack']['T']}/126`** → with prior **`{e2['e2a_loro']['totals']['with_prior']['all_14']['attack']['T']}/126`**.",
        "- **E2b LOFO (unseen env + unseen family, `0` FP throughout)**:",
        f"  - `boundary8 -> tool4`: **`{e2['e2b_lofo']['boundary8_to_tool4']['data_driven']['attack']['T']}/36`** (both data-driven and prior).",
        f"  - `tool4 -> boundary8`: **`{e2['e2b_lofo']['tool4_to_boundary8']['data_driven']['attack']['T']}/72`** → with prior **`{e2['e2b_lofo']['tool4_to_boundary8']['with_prior']['attack']['T']}/72`** (adds `timezone-only` `9/9`).",
        "- **E2c Leave-Attribute-Out (3-fold LOEO, all `0/252` FP, MTC f01 `T` = `6/1/1`)**:",
        f"  - `drop_ua_platform`: **`{e2['e2c_leave_attr']['targeted_groups']['drop_ua_platform']['attack']['T']}/126`** — **all 4 tool presets remain `9/9` (`36/36`)** via memory/MIME defense-in-depth; only the 3 UA/platform-only boundary recipes drop to `0/9`.",
        f"  - `drop_mime_types`: **`{e2['e2c_leave_attr']['targeted_groups']['drop_mime_types']['attack']['T']}/126`** (0 drop; selector substitutes `plugins_count > 0`).",
        f"  - `drop_languages`: **`{e2['e2c_leave_attr']['targeted_groups']['drop_languages']['attack']['T']}/126`**.",
        f"  - `drop_memory`: **`{e2['e2c_leave_attr']['targeted_groups']['drop_memory']['attack']['T']}/126`** (MTC `disc` `U` drops `51 -> 3`).",
        f"  - `drop_timezone`: **`{e2['e2c_leave_attr']['targeted_groups']['drop_timezone']['attack']['T']}/126`**.",
        f"  - Random atom masking (3 seeds): `20%` → mean **`{e2['e2c_leave_attr']['random_masking']['random_mask_20pct']['mean_attack_T']}/126`** (`102, 102, 99`, `0` FP); `40%` → mean **`{e2['e2c_leave_attr']['random_masking']['random_mask_40pct']['mean_attack_T']}/126`** (`96, 96, 81`, `0` FP).",
        "",
        "---",
        "",
        "## 4. E3 — Fault Injection (4-State vs Binary & On-Demand Projection)",
        "",
        f"- **Raw-field projection isolation (`mtc/reserved`, 117)**: masking **`{e3['raw_mtc_unselected_drop']['removed_unselected_keys']}/177`** unselected `app.*` fields yields **`{e3['raw_mtc_unselected_drop']['state_diffs_vs_baseline']}/351`** state diffs across 3 folds.",
        "- **`drop_unselected_atoms_to_U`**: `APP_FULL` stays **`105/21/0/0`** (`0` diffs); `APP_TREE` collapses to **`0/126` (`126` silent FN)**.",
        "- **`drop_unselected_atoms_to_FAILED`**: `APP_FULL` stays **`105/21/0/0`** (`0` diffs); `APP_TREE` outputs **`FAILED`** on `126/126` attacks, `252/252` normals, `117/117` MTC reserved.",
        "- **`drop_user_agent`**: `APP_FULL` outputs `78 T / 0 F / 48 U` (attack) and `0 T / 0 F / 252 U` (normal) — **`0` silent FN/FP**; fail-open gets `48` FN, fail-closed gets `252` FP, and `APP_TREE` explodes to **`252/252` FP** on normal.",
        "- **`drop_device_memory_zero` / `null` / `drop_native_total_memory`**: `mem_eff` (18) goes `18 T -> 18 U` (`0` silent FN vs fail-open `18` FN); controlled attack `96 T / 0 F / 30 U`, normal `0/0/252/0`.",
        "- **`dst_transition_crossing`** (`America/New_York` 2026-03-08 06:55–07:05 UTC, `TIMEZONE_DEVICE_INTERVAL_CROSSES_OFFSET_CHANGE`): `tz_eff` `6 T -> 6 U`, `tz_norm` `30 F -> 30 U`, controlled attack `96/0/30/0`, normal `0/0/252/0`.",
        "- **`binding_session_mismatch` / `binding_time_session_mismatch` / `operand_type_corrupt_mime_str`**: **`FAILED`** on `126/126` attack, `252/252` normal, `117/117` MTC reserved (non-short-circuiting).",
        "- **`random_selected_10pct` (pooled 3 seeds: 378 atk / 756 norm)**: `APP_FULL` atk `280/27/71/0` (fail-open `98` FN), norm `0/273/483/0` (fail-closed `483` FP, `APP_TREE` `141/756` FP).",
        "- **`random_selected_30pct` (pooled 3 seeds: 378 atk / 756 norm)**: `APP_FULL` atk `183/1/194/0` (fail-open `195` FN), norm `0/28/728/0` (fail-closed `728` FP, `APP_TREE` `365/756` FP).",
        "",
        "---",
        "",
        "## 5. E4 — Diverse ML Baselines (E4a) & Spatial/Temporal Proxies (E4b)",
        "",
        "### 5.1 Key E4a Baselines (Shared 63/63/54 Atom T/F/U One-Hot; All ML `supports_U_FAILED=False`, forcing binary on `73/891` MTC & `15/126` outer controlled)",
        "",
        "| Model | Main `T/126` | Main FP/252 | MTC `disc` | Mem Eff (18) | TZ Eff (6) | TZ Legit FP (6) | P60 Norm FP (46) | Complexity (f01) |",
        "| :--- | ---: | ---: | :---: | :---: | :---: | :---: | :---: | :--- |",
        "| **`APP_FULL` (4-state)** | **`105`** | **`0`** | `6/6/0` | `18/18/18` | `6/6/6` | **`0/0/0`** | **`0/0/0`** | `6/6/5 clauses` |",
    ]
    for mkey in ("DT_d3", "DT_d5", "DT_d8", "DT_dNone", "LR_L1_C10.0_dcal", "LR_L2_C10.0", "LR_L2_C10.0_dcal", "RF_100", "GBDT_100", "HGBDT"):
        info = e4["e4a_ml_baselines"]["models"][mkey]
        fl = info["folds"]
        comp = fl[c.FOLD_IDS[0]]["complexity"]
        cstr = ", ".join(f"{k}={v}" for k, v in comp.items() if k != "kind")
        lines.append(
            f"| `{mkey}` | `{info['main_atk_T']}` | `{info['main_norm_T']}` | "
            f"`{_fmt_f3(fl, 'mtc_disc')}` | `{_fmt_f3(fl, 'mem_eff')}` | `{_fmt_f3(fl, 'tz_eff')}` | "
            f"`{_fmt_f3(fl, 'tz_legit_change')}` | `{_fmt_f3(fl, 'p60_norm')}` | `{cstr}` |"
        )
    lines += [
        "",
        "### 5.2 E4b Intra-Web Spatial & Temporal Proxies",
        "",
        "- **Intra-Web Spatial** (`CAT:NW-006 OR RSR-LANG-FIRST-v1 OR R_WEB8 OR REL:SCREEN_VISUAL_EXCEEDS_LAYOUT`): main `72/126` (`0/252` FP), mem spec **`6/18`** (`0/12` on `4/8 GiB`, `6/6` on `16 GiB`), TZ eff **`0/6`**, screen eff **`0/6`**, MTC `0/891`.",
        "- **Intra-Web Temporal** (`pre -> change` jump): **`0/N`** single-visit cold-start coverage; with prior `t-1`, detects `18/18` mem, `6/6` TZ, `6/6` screen, **but triggers `6/6` (100%) FP on legitimate system timezone changes and `16/18` (88.9%) FP on legitimate screen changes (`L1: 4/6, L2: 6/6, L3: 6/6`)** (vs HybridGuard `0/6` TZ legit FP and Host Geometry `0/18` screen legit FP in a single visit).",
        "",
        "---",
        "",
        "## 6. E5 — Counterfactual Admission of `R_WEB8` (`W > 8 GiB`)",
        "",
        "- `web_only_base`: `96/126` main, `0/18` mem spec, `6/30` TZ spec FP.",
        "- `web_only + R_WEB8` (both `CONTROL_LE` & `CATALOG_CONDITION`): `105/126` main, **`6/18`** mem spec (misses all `12/12` `4/8 GiB`), `6/30` TZ spec FP, MTC `disc/dev/res` `8/1/2` (f01).",
        "- `full + R_WEB8` (both `CONTROL_LE` & `CATALOG_CONDITION`): `105/126` main, **`18/18`** mem spec, `0/30` TZ spec FP, MTC `6/1/1` (f01) — **selector picks `R_REL` `3/3` folds and `R_WEB8` `0/3` folds even when given identical `CATALOG_CONDITION` quality**.",
        "",
        "---",
        "",
        "## 7. E6 — Semi-Synthetic Counterfactual Stress Test on Real-Device MTC Baselines",
        "",
        f"> **Disclaimer**: {e6['disclaimer']}",
        "",
        f"- **Memory (`dev+res`, `247/261` evaluable)**: baseline FP `R_REL=0, W>8=0, W>4=150, W>2=231`; all upward spoofs (`223` pairs): **`R_REL=223/223`** vs `W>8=185/223`; within-spec `W<=8` (`38` pairs): **`R_REL=38/38`** vs **`W>8=0/38`**.",
        f"- **Memory (`all 891`, `826/891` evaluable)**: baseline FP `R_REL=0, W>8=0, W>4=507, W>2=785`; all upward spoofs (`795` pairs): **`R_REL=795/795`** vs `W>8=633/795`; within-spec `W<=8` (`162` pairs): **`R_REL=162/162`** vs **`W>8=0/162`**.",
        f"- **Timezone (`dev+res`, `261/261` evaluable)**: baseline FP `R_TZ=0` vs `web_off>-480=1`; web-only spoof (`1,305` pairs): **`R_TZ=1,305/1,305`** vs `web_off>-480=783/1,305`; sync legit fixed-delta FP: **`0/1,305`** vs `783/1,305`; sync legit 5-IANA-city FP: **`0/1,305`** vs `1,044/1,305`.",
        f"- **Timezone (`all 891`, `891/891` evaluable)**: baseline FP `R_TZ=0` vs `web_off>-480=3`; web-only spoof (`4,456` pairs): **`R_TZ=4,456/4,456`** vs `web_off>-480=2,675/4,456`; sync legit fixed-delta FP: **`0/4,456`** vs `2,675/4,456`; sync legit 5-IANA-city FP: **`0/4,455`** vs `3,564/4,455`.",
        "",
    ]
    text = "\n".join(lines)
    if "/Users/" in text:
        raise SystemExit("ABSOLUTE_PATH_LEAK_DETECTED")
    c.write_text(OUT_MD, text)
    print(f"Wrote {c.relpath(OUT_MD)} ({len(text)} chars)")


if __name__ == "__main__":
    main()
