"""E4: Diverse ML baselines (E4a) + Intra-Web Spatial/Temporal proxy baselines (E4b).

E4a uses the exact same 3-fold LOEO splits, exact same sample weights
(attack 1/2 split equally across configs then within config; controlled normal
1/4; MTC discovery 630 1/4), and exact same 63/63/54 admitted-atom T/F/U
three-column one-hot indicator representation as frozen APP_TREE.
For every ML model, reports BOTH default threshold (tau=0.5) AND MTC-budget-
calibrated threshold (lowest tau >= 0 on the fold's MTC discovery 630 with
MTC discovery alarms <= 31 = floor(630 * 0.05)).

E4b constructs transparent Intra-Web Spatial (single-request, Web-only) and
Intra-Web Temporal (cross-request pre -> change jump) proxy baselines for
quantitative comparison in the FP-Inconsistent (IMC'25) information domain.

Strictly read-only on all frozen deliverables and archives.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
import sys

import numpy as np
from sklearn.ensemble import (
    GradientBoostingClassifier,
    HistGradientBoostingClassifier,
    RandomForestClassifier,
)
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier

sys.dont_write_bytecode = True

OUT_DIR = Path(__file__).resolve().parent
PARENT = OUT_DIR.parent
if str(PARENT) not in sys.path:
    sys.path.insert(0, str(PARENT))

import common as c  # noqa: E402

REPRO_CMD = (
    "deliverables/cross_endpoint_four_view_comparison_v1/.runtime/bin/python -B "
    "deliverables/rebuttal_submission55_v1/e4_baselines/run.py"
)

SEED = 20261006
MTC_BUDGET = 31  # floor(630 * 0.05)


def _sample_weights(train_ids: list[str], c_meta: dict, mtc_train_ids: list[str]) -> np.ndarray:
    attack = [s for s in train_ids if c_meta[s]["phase"] == "attack"]
    clean = [s for s in train_ids if s not in attack]
    configs = Counter(c_meta[s]["config_id"] for s in attack)
    w = {s: Fraction(1, 2 * len(configs) * configs[c_meta[s]["config_id"]]) for s in attack}
    w.update({s: Fraction(1, 4 * len(clean)) for s in clean})
    w.update({s: Fraction(1, 4 * len(mtc_train_ids)) for s in mtc_train_ids})
    assert sum(w.values()) == 1
    return np.array([float(w[s]) for s in (*train_ids, *mtc_train_ids)], dtype=np.float64)


def _encode_matrix(sids: list[str], rows: dict, encoder: dict, atom_names: list[str]) -> tuple[np.ndarray, list[int]]:
    tmod = c.app177_tree()
    X = []
    n_unknown_rows = []
    for sid in sids:
        cells = c.engine.encode(rows[sid]["raw"], encoder, atom_names)
        v, states, err = tmod.vector(cells, atom_names)
        if err is not None:
            raise ValueError(f"VECTOR_ERROR:{sid}:{err}")
        X.append(v)
        n_unknown_rows.append(sum(1 for st in states if st == "U"))
    return np.array(X, dtype=np.float64), n_unknown_rows


def _model_specs():
    specs = []
    for d in (1, 2, 3, 5, 8, None):
        lbl = f"DT_d{d}" if d is not None else "DT_dNone"
        specs.append(
            (
                lbl,
                lambda d=d: DecisionTreeClassifier(
                    criterion="gini", splitter="best", max_depth=d, min_samples_leaf=2, random_state=SEED
                ),
            )
        )
    for C in (0.1, 1.0, 10.0):
        specs.append(
            (
                f"LR_L1_C{C}",
                lambda C=C: LogisticRegression(
                    penalty="l1", C=C, solver="liblinear", max_iter=2000, random_state=SEED
                ),
            )
        )
    for C in (0.1, 1.0, 10.0):
        specs.append(
            (
                f"LR_L2_C{C}",
                lambda C=C: LogisticRegression(
                    penalty="l2", C=C, solver="lbfgs", max_iter=2000, random_state=SEED
                ),
            )
        )
    specs.append(("RF_100", lambda: RandomForestClassifier(n_estimators=100, random_state=SEED)))
    specs.append(("GBDT_100", lambda: GradientBoostingClassifier(n_estimators=100, random_state=SEED)))
    specs.append(("HGBDT", lambda: HistGradientBoostingClassifier(random_state=SEED)))
    return specs


def _complexity(name: str, clf) -> dict:
    if isinstance(clf, DecisionTreeClassifier):
        return {"kind": "tree", "leaves": int(clf.get_n_leaves()), "nodes": int(clf.tree_.node_count), "depth": int(clf.get_depth())}
    if isinstance(clf, LogisticRegression):
        nnz = int(np.sum(np.abs(clf.coef_) > 1e-8))
        return {"kind": "linear", "nonzero_weights": nnz, "total_features": int(clf.coef_.size)}
    if isinstance(clf, RandomForestClassifier):
        return {"kind": "forest", "trees": len(clf.estimators_), "total_leaves": int(sum(e.get_n_leaves() for e in clf.estimators_))}
    if isinstance(clf, GradientBoostingClassifier):
        return {"kind": "gbdt", "trees": len(clf.estimators_), "total_leaves": int(sum(e[0].get_n_leaves() for e in clf.estimators_))}
    if isinstance(clf, HistGradientBoostingClassifier):
        total_nodes = int(sum(len(p[0].nodes) for p in clf._predictors))
        return {"kind": "hgbdt", "iterations": int(clf.n_iter_), "total_nodes": total_nodes}
    return {}


def _calibrate_threshold(
    probs_mtc: np.ndarray,
    probs_train: np.ndarray,
    budget: int = MTC_BUDGET,
    probs_clean: np.ndarray | None = None,
    clean_budget: int | None = None,
) -> float:
    # Lowest threshold tau in candidate grid satisfying MTC (and optionally controlled clean) budget
    cands = sorted(set(probs_mtc.tolist()) | set(probs_train.tolist()) | {0.0, 0.5, 1.0 + 1e-9})
    for tau in cands:
        if int(np.sum(probs_mtc >= tau)) <= budget:
            if probs_clean is None or clean_budget is None or int(np.sum(probs_clean >= tau)) <= clean_budget:
                return float(tau)
    return float(1.0 + 1e-9)


def _run_e4a(ev: dict, frozen_models: dict) -> dict:
    s = c.settings()
    rows = ev["rows"]
    _, c_meta, _, _ = ev["controlled"]
    _, _, m_members, _, _ = ev["mtc"]
    _, s_members, _ = ev["specialists"]
    _, p_members = ev["paired60"]

    mtc_train_ids = list(s["mtc_normal_train_ids"])
    eval_sets = {
        "mtc_disc": [m["sample_id"] for m in m_members if m["subset"] == "discovery"],
        "mtc_dev": [m["sample_id"] for m in m_members if m["subset"] == "development"],
        "mtc_res": [m["sample_id"] for m in m_members if m["subset"] == "reserved_validation"],
        "mem_eff": [m["sample_id"] for m in s_members if m["cohort"] == "memory" and m["identity"] == "EFFECTIVE_INTERVENTION"],
        "mem_norm": [m["sample_id"] for m in s_members if m["cohort"] == "memory" and m["identity"] == "NORMAL"],
        "tz_eff": [m["sample_id"] for m in s_members if m["cohort"] == "timezone" and m["identity"] == "EFFECTIVE_INTERVENTION"],
        "tz_norm": [m["sample_id"] for m in s_members if m["cohort"] == "timezone" and m["identity"] == "NORMAL"],
        "tz_legit_change": [m["sample_id"] for m in s_members if m["cohort"] == "timezone" and m["identity"] == "NORMAL" and m["phase"] == "change"],
        "sc_eff": [m["sample_id"] for m in s_members if m["cohort"] == "screen" and m["identity"] == "EFFECTIVE_INTERVENTION"],
        "sc_norm": [m["sample_id"] for m in s_members if m["cohort"] == "screen" and m["identity"] == "NORMAL"],
        "sc_legit_change": [m["sample_id"] for m in s_members if m["cohort"] == "screen" and m["identity"] == "NORMAL" and m["phase"] == "change"],
        "p60_app_eff": [m["sample_id"] for m in p_members if m["identity"] == "EFFECTIVE_INTERVENTION" and m["affected_endpoint"] == "App"],
        "p60_browser_eff": [m["sample_id"] for m in p_members if m["identity"] == "EFFECTIVE_INTERVENTION" and m["affected_endpoint"] == "Browser"],
        "p60_norm": [m["sample_id"] for m in p_members if m["identity"] == "NORMAL"],
    }

    # Reference APP_FULL (4-state) & frozen APP_TREE
    ref_full = {"main_atk_T": 0, "main_norm_T": 0, "folds": {}}
    ref_tree_check = {}
    for f in s["folds"]:
        fid = f["fold_id"]
        fm = frozen_models["APP_FULL"][fid]
        for sid in f["outer_test_ids"]:
            st = c.predict_model(fm, rows[sid]["raw"], sid, "APP_FULL")["state"]
            if st == "T":
                if c_meta[sid]["phase"] == "attack":
                    ref_full["main_atk_T"] += 1
                else:
                    ref_full["main_norm_T"] += 1
        ref_full["folds"][fid] = {
            k: sum(1 for sid in ids if c.predict_model(fm, rows[sid]["raw"], sid, "APP_FULL")["state"] == "T")
            for k, ids in eval_sets.items()
        }
        ref_full["folds"][fid]["clauses"] = len(fm.clauses)
        ref_tree_check[fid] = [
            c.predict_model(frozen_models["APP_TREE"][fid], rows[sid]["raw"], sid, "APP_TREE")["state"] == "T"
            for sid in f["outer_test_ids"]
        ]

    # Pre-encode feature matrices per fold
    fold_cache = {}
    unknown_row_counts = {}
    for f in s["folds"]:
        fid = f["fold_id"]
        tmodel = frozen_models["APP_TREE"][fid]
        atom_names = list(tmodel["preprocessing"]["atoms"])
        enc = tmodel["encoder"]
        tr_ids = list(f["train_ids"]) + mtc_train_ids
        y_tr = np.array([c_meta[sid]["supervised_label"] if sid in c_meta else 0 for sid in tr_ids], dtype=np.int64)
        sw = _sample_weights(list(f["train_ids"]), c_meta, mtc_train_ids)
        X_tr, _ = _encode_matrix(tr_ids, rows, enc, atom_names)
        te_ids = list(f["outer_test_ids"])
        X_te, unk_te = _encode_matrix(te_ids, rows, enc, atom_names)
        X_eval = {}
        unk_eval = {}
        for k, ids in eval_sets.items():
            X_eval[k], unk_eval[k] = _encode_matrix(ids, rows, enc, atom_names)
        fold_cache[fid] = (X_tr, y_tr, sw, X_te, te_ids, X_eval, atom_names)
        unknown_row_counts[fid] = {
            "ctrl_outer_with_U": sum(1 for u in unk_te if u > 0),
            "mtc_all891_with_U": sum(
                sum(1 for u in unk_eval[k] if u > 0) for k in ("mtc_disc", "mtc_dev", "mtc_res")
            ),
            "n_atoms": len(atom_names),
        }

    models_out = {}
    dt_d3_parity = {}
    for name, ctor in _model_specs():
        for cal_mode in ("default_0.5", "mtc_calibrated", "dual_calibrated"):
            mkey = name if cal_mode == "default_0.5" else (f"{name}_cal" if cal_mode == "mtc_calibrated" else f"{name}_dcal")
            models_out[mkey] = {
                "base_model": name,
                "calibration": cal_mode,
                "supports_U_FAILED": False,
                "main_atk_T": 0,
                "main_norm_T": 0,
                "folds": {},
            }
        for f in s["folds"]:
            fid = f["fold_id"]
            X_tr, y_tr, sw, X_te, te_ids, X_eval, _ = fold_cache[fid]
            clf = ctor()
            clf.fit(X_tr, y_tr, sample_weight=sw)
            pos_idx = list(clf.classes_).index(1)
            p_tr = clf.predict_proba(X_tr)[:, pos_idx]
            p_mtc_disc = clf.predict_proba(X_eval["mtc_disc"])[:, pos_idx]
            p_te = clf.predict_proba(X_te)[:, pos_idx]
            p_eval = {k: clf.predict_proba(X_eval[k])[:, pos_idx] for k in eval_sets}
            n_ctrl_tr = len(f["train_ids"])
            clean_mask = np.array([c_meta[sid]["phase"] != "attack" for sid in f["train_ids"]], dtype=bool)
            p_clean_tr = p_tr[:n_ctrl_tr][clean_mask]
            clean_budget = int(len(p_clean_tr) // 20)  # floor(168 * 0.05) = 8
            tau_cal = _calibrate_threshold(p_mtc_disc, p_tr, MTC_BUDGET)
            tau_dcal = _calibrate_threshold(p_mtc_disc, p_tr, MTC_BUDGET, p_clean_tr, clean_budget)
            comp = _complexity(name, clf)

            if name == "DT_d3":
                got = [(p >= 0.5) for p in p_te]
                dt_d3_parity[fid] = (got == ref_tree_check[fid])

            for cal_mode, tau in (("default_0.5", 0.5), ("mtc_calibrated", tau_cal), ("dual_calibrated", tau_dcal)):
                mkey = name if cal_mode == "default_0.5" else (f"{name}_cal" if cal_mode == "mtc_calibrated" else f"{name}_dcal")
                entry = models_out[mkey]
                for sid, prob in zip(te_ids, p_te, strict=True):
                    if prob >= tau:
                        if c_meta[sid]["phase"] == "attack":
                            entry["main_atk_T"] += 1
                        else:
                            entry["main_norm_T"] += 1
                f_res = {k: int(np.sum(p_eval[k] >= tau)) for k in eval_sets}
                f_res["threshold"] = tau
                f_res["complexity"] = comp
                entry["folds"][fid] = f_res

    return {
        "denominators": {k: len(v) for k, v in eval_sets.items()},
        "unknown_row_counts_forced_binary": unknown_row_counts,
        "dt_d3_matches_frozen_app_tree": dt_d3_parity,
        "reference_APP_FULL": ref_full,
        "models": models_out,
    }


def _run_e4b(ev: dict, frozen_models: dict) -> dict:
    """Intra-Web Spatial (single-request) & Intra-Web Temporal (pre->change jump) proxies."""
    d = c.app177_data()
    s = c.settings()
    rows = ev["rows"]
    _, c_meta, _, _ = ev["controlled"]
    _, _, m_members, _, _ = ev["mtc"]
    _, s_members, s_refs = ev["specialists"]

    # 1. Intra-Web Spatial proxy: CAT:NW-006 OR RSR-LANG-FIRST-v1 OR (device_memory > 8) OR REL:SCREEN_VISUAL_EXCEEDS_LAYOUT:v1
    def _spatial_proxy(raw_cells: dict) -> bool:
        for aid in ("CAT:NW-006", "RSR-LANG-FIRST-v1", "REL:SCREEN_VISUAL_EXCEEDS_LAYOUT:v1"):
            cell_v = raw_cells.get(aid, {})
            if cell_v.get("available") and cell_v.get("evaluation_status") == "OK" and cell_v.get("value") is True:
                return True
        dm = raw_cells.get("UNFITTED_CONTROL:app.web_data.navigator_layer.device_memory", {})
        if dm.get("available") and dm.get("evaluation_status") == "OK":
            val = dm.get("value")
            if isinstance(val, (int, float)) and val > 8.0:
                return True
        return False

    spatial_sets = {
        "ctrl_attack_126": [sid for f in s["folds"] for sid in f["outer_test_ids"] if c_meta[sid]["phase"] == "attack"],
        "ctrl_normal_252": [sid for f in s["folds"] for sid in f["outer_test_ids"] if c_meta[sid]["phase"] != "attack"],
        "mem_eff_18": [m["sample_id"] for m in s_members if m["cohort"] == "memory" and m["identity"] == "EFFECTIVE_INTERVENTION"],
        "mem_eff_4_8_12": [m["sample_id"] for m in s_members if m["cohort"] == "memory" and m["identity"] == "EFFECTIVE_INTERVENTION" and m["scenario"] in ("memory_4GiB", "memory_8GiB")],
        "mem_eff_16_6": [m["sample_id"] for m in s_members if m["cohort"] == "memory" and m["identity"] == "EFFECTIVE_INTERVENTION" and m["scenario"] == "memory_16GiB"],
        "mem_norm_48": [m["sample_id"] for m in s_members if m["cohort"] == "memory" and m["identity"] == "NORMAL"],
        "tz_eff_6": [m["sample_id"] for m in s_members if m["cohort"] == "timezone" and m["identity"] == "EFFECTIVE_INTERVENTION"],
        "tz_legit_change_6": [m["sample_id"] for m in s_members if m["cohort"] == "timezone" and m["identity"] == "NORMAL" and m["phase"] == "change"],
        "sc_eff_6": [m["sample_id"] for m in s_members if m["cohort"] == "screen" and m["identity"] == "EFFECTIVE_INTERVENTION"],
        "sc_legit_change_18": [m["sample_id"] for m in s_members if m["cohort"] == "screen" and m["identity"] == "NORMAL" and m["phase"] == "change"],
        "mtc_disc_630": [m["sample_id"] for m in m_members if m["subset"] == "discovery"],
        "mtc_dev_144": [m["sample_id"] for m in m_members if m["subset"] == "development"],
        "mtc_res_117": [m["sample_id"] for m in m_members if m["subset"] == "reserved_validation"],
    }
    spatial_out = {}
    for k, ids in spatial_sets.items():
        spatial_out[k] = {
            "N": len(ids),
            "T": sum(1 for sid in ids if _spatial_proxy(rows[sid]["raw"])),
        }

    # 2. Intra-Web Temporal proxy: pre -> change comparison on specialist trios
    def _num_val(raw_cells: dict, field: str):
        cv = raw_cells.get(f"UNFITTED_CONTROL:{field}", {})
        if cv.get("available") and cv.get("evaluation_status") == "OK":
            return cv.get("value")
        return None

    by_group = defaultdict(dict)
    for m in s_members:
        by_group[m["group_id"]][m["phase"]] = m

    temp_results = {
        "cold_start_single_visit_coverage": "0/N (requires prior session observation t-1)",
        "memory_eff_18": {"N": 0, "mem_jump_T": 0, "any_jump_T": 0},
        "memory_no_effect_6": {"N": 0, "mem_jump_T": 0, "any_jump_T": 0},
        "tz_eff_6": {"N": 0, "tz_jump_T": 0, "any_jump_T": 0},
        "tz_legit_change_6": {"N": 0, "tz_jump_T": 0, "any_jump_T": 0},
        "sc_eff_6": {"N": 0, "screen_jump_T": 0, "any_jump_T": 0},
        "sc_legit_L1_6": {"N": 0, "screen_jump_T": 0, "any_jump_T": 0},
        "sc_legit_L2_6": {"N": 0, "screen_jump_T": 0, "any_jump_T": 0},
        "sc_legit_L3_6": {"N": 0, "screen_jump_T": 0, "any_jump_T": 0},
        "sc_legit_all_18": {"N": 0, "screen_jump_T": 0, "any_jump_T": 0},
    }
    for gid, phases in by_group.items():
        pre = phases.get("clean_pre")
        chg = phases.get("change") or phases.get("attack")
        if not pre or not chg:
            continue
        rp, rc = rows[pre["sample_id"]]["raw"], rows[chg["sample_id"]]["raw"]
        tz_j = _num_val(rp, "app.web_data.execution_layer.timezone_offset") != _num_val(rc, "app.web_data.execution_layer.timezone_offset")
        mem_j = _num_val(rp, "app.web_data.navigator_layer.device_memory") != _num_val(rc, "app.web_data.navigator_layer.device_memory")
        sc_fields = (
            "app.web_data.screen_layer.inner_height",
            "app.web_data.screen_layer.inner_width",
            "app.web_data.screen_layer.outer_height",
            "app.web_data.screen_layer.outer_width",
            "app.web_data.screen_layer.visual_viewport_scale",
        )
        sc_j = any(_num_val(rp, f) != _num_val(rc, f) for f in sc_fields)
        any_j = tz_j or mem_j or sc_j
        cohort = chg["cohort"]
        if cohort == "memory":
            bk = "memory_eff_18" if chg["identity"] == "EFFECTIVE_INTERVENTION" else "memory_no_effect_6"
            temp_results[bk]["N"] += 1
            temp_results[bk]["mem_jump_T"] += int(mem_j)
            temp_results[bk]["any_jump_T"] += int(any_j)
        elif cohort == "timezone":
            bk = "tz_eff_6" if chg["identity"] == "EFFECTIVE_INTERVENTION" else "tz_legit_change_6"
            temp_results[bk]["N"] += 1
            temp_results[bk]["tz_jump_T"] += int(tz_j)
            temp_results[bk]["any_jump_T"] += int(any_j)
        elif cohort == "screen":
            if chg["identity"] == "EFFECTIVE_INTERVENTION":
                temp_results["sc_eff_6"]["N"] += 1
                temp_results["sc_eff_6"]["screen_jump_T"] += int(sc_j)
                temp_results["sc_eff_6"]["any_jump_T"] += int(any_j)
            else:
                lbl = chg["scenario"].split("_")[0]  # L1, L2, L3
                bk = f"sc_legit_{lbl}_6"
                temp_results[bk]["N"] += 1
                temp_results[bk]["screen_jump_T"] += int(sc_j)
                temp_results[bk]["any_jump_T"] += int(any_j)
                temp_results["sc_legit_all_18"]["N"] += 1
                temp_results["sc_legit_all_18"]["screen_jump_T"] += int(sc_j)
                temp_results["sc_legit_all_18"]["any_jump_T"] += int(any_j)

    return {"intra_web_spatial_proxy": spatial_out, "intra_web_temporal_proxy": temp_results}


def _fmt_f3(folds: dict, key: str) -> str:
    return "/".join(str(folds[fid][key]) for fid in c.FOLD_IDS)


def _render_report(metrics: dict) -> str:
    e4a = metrics["e4a_ml_baselines"]
    e4b = metrics["e4b_spatial_temporal"]
    rf = e4a["reference_APP_FULL"]
    lines = [
        "# E4: Diverse ML Baselines (E4a) & Intra-Web Spatial/Temporal Proxies (E4b)",
        "",
        f"- Generated (UTC): `{metrics['generated_at']}`",
        f"- Repro command: `{REPRO_CMD}`",
        f"- `DT_d3` parity vs frozen `APP_TREE`: `{e4a['dt_d3_matches_frozen_app_tree']}`",
        f"- Records with `>=1` unknown atom forced binary by ML baselines (fold 01/02/03): "
        f"`{e4a['unknown_row_counts_forced_binary']}`",
        "",
        "## 1. E4a: Diverse ML Baselines (Shared 63/63/54 Atom T/F/U Representation)",
        "",
        "*(Triple format `f01/f02/f03` = fold-wise `T` counts; all ML models have `supports_U_FAILED=False`.)*",
        "",
        "| Model | Main `T/126` | Main FP/252 | MTC `disc` (630) | MTC `dev` (144) | MTC `res` (117) | Mem Eff (18) | TZ Eff (6) | TZ Legit FP (6) | SC Eff (6) | SC Legit FP (18) | P60 Norm FP (46) | Complexity (f01) |",
        "| :--- | ---: | ---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |",
        f"| **`APP_FULL` (4-state)** | **`{rf['main_atk_T']}`** | **`{rf['main_norm_T']}`** | `{_fmt_f3(rf['folds'], 'mtc_disc')}` | `{_fmt_f3(rf['folds'], 'mtc_dev')}` | `{_fmt_f3(rf['folds'], 'mtc_res')}` | `{_fmt_f3(rf['folds'], 'mem_eff')}` | `{_fmt_f3(rf['folds'], 'tz_eff')}` | `{_fmt_f3(rf['folds'], 'tz_legit_change')}` | `{_fmt_f3(rf['folds'], 'sc_eff')}` | `{_fmt_f3(rf['folds'], 'sc_legit_change')}` | `{_fmt_f3(rf['folds'], 'p60_norm')}` | `6/6/5 clauses` |",
    ]
    for mkey, info in e4a["models"].items():
        fl = info["folds"]
        comp = fl[c.FOLD_IDS[0]]["complexity"]
        cstr = ", ".join(f"{k}={v}" for k, v in comp.items() if k != "kind")
        lines.append(
            f"| `{mkey}` | `{info['main_atk_T']}` | `{info['main_norm_T']}` | "
            f"`{_fmt_f3(fl, 'mtc_disc')}` | `{_fmt_f3(fl, 'mtc_dev')}` | `{_fmt_f3(fl, 'mtc_res')}` | "
            f"`{_fmt_f3(fl, 'mem_eff')}` | `{_fmt_f3(fl, 'tz_eff')}` | `{_fmt_f3(fl, 'tz_legit_change')}` | "
            f"`{_fmt_f3(fl, 'sc_eff')}` | `{_fmt_f3(fl, 'sc_legit_change')}` | `{_fmt_f3(fl, 'p60_norm')}` | `{cstr}` |"
        )
    lines += [
        "",
        "## 2. E4b: Intra-Web Spatial & Temporal Proxy Baselines",
        "",
        "### Intra-Web Spatial Proxy (`CAT:NW-006 OR RSR-LANG-FIRST-v1 OR R_WEB8 OR REL:SCREEN_VISUAL_EXCEEDS_LAYOUT:v1`)",
        "",
    ]
    for k, v in e4b["intra_web_spatial_proxy"].items():
        lines.append(f"- `{k}`: `{v['T']}/{v['N']}`")
    lines += [
        "",
        "### Intra-Web Temporal Proxy (`pre -> change` jump; 0% single-visit cold-start coverage)",
        "",
    ]
    for k, v in e4b["intra_web_temporal_proxy"].items():
        lines.append(f"- `{k}`: `{v}`")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    ev = c.load_all_evaluation()
    frozen_models = c.load_ablation_models()
    e4a = _run_e4a(ev, frozen_models)
    e4b = _run_e4b(ev, frozen_models)

    csv_rows = []
    for mkey, info in e4a["models"].items():
        fl = info["folds"]
        csv_rows.append(
            {
                "model": mkey,
                "calibration": info["calibration"],
                "main_atk_T": info["main_atk_T"],
                "main_norm_T": info["main_norm_T"],
                "mtc_disc_f01_f02_f03": _fmt_f3(fl, "mtc_disc"),
                "mtc_dev_f01_f02_f03": _fmt_f3(fl, "mtc_dev"),
                "mtc_res_f01_f02_f03": _fmt_f3(fl, "mtc_res"),
                "mem_eff_f01_f02_f03": _fmt_f3(fl, "mem_eff"),
                "tz_eff_f01_f02_f03": _fmt_f3(fl, "tz_eff"),
                "tz_legit_fp_f01_f02_f03": _fmt_f3(fl, "tz_legit_change"),
                "sc_legit_fp_f01_f02_f03": _fmt_f3(fl, "sc_legit_change"),
                "p60_norm_fp_f01_f02_f03": _fmt_f3(fl, "p60_norm"),
                "supports_U_FAILED": False,
            }
        )

    metrics = {
        "experiment": "E4_baselines",
        "generated_at": c.stamp(),
        "repro_command": REPRO_CMD,
        "tzdb": c.tzdb_info(),
        "e4a_ml_baselines": e4a,
        "e4b_spatial_temporal": e4b,
    }
    c.write_json(OUT_DIR / "metrics.json", metrics)
    c.write_csv(OUT_DIR / "summary.csv", csv_rows)
    c.write_text(OUT_DIR / "REPORT.md", _render_report(metrics))
    print("E4 complete: models=", len(e4a["models"]), "dt_d3_parity=", e4a["dt_d3_matches_frozen_app_tree"])


if __name__ == "__main__":
    main()
