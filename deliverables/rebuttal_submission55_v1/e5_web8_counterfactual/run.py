"""E5: Counterfactual admission of external W > 8 GiB (R_WEB8) condition.

Injects the fixed external W3C Device Memory cap condition R_WEB8 (W > 8 GiB)
into the candidate pool under the exact same 3-fold LOEO, MTC normal budget
(<=31/630), controlled clean budget (<=8/168), and >=90% coverage constraints:
  1. Web-only + R_WEB8
  2. Full + R_WEB8
  (plus baselines Web-only and Full without R_WEB8 for direct verification)

Also tests BOTH atom orientations/metadata for R_WEB8:
  - As a CONTROL_LE threshold atom (`CONTROL:...device_memory:LE:8.0`, quality=0)
  - As a CATALOG_CONDITION atom (`EXT:WEB_MEMORY_GT_8_GIB`, matching `R_WEB8` semantics)
to verify whether semantic quality tie-breaking affects selection between R_REL and R_WEB8.

Strictly read-only on all frozen deliverables and archives.
"""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
from pathlib import Path
import sys
import time

sys.dont_write_bytecode = True

OUT_DIR = Path(__file__).resolve().parent
PARENT = OUT_DIR.parent
if str(PARENT) not in sys.path:
    sys.path.insert(0, str(PARENT))

import common as c  # noqa: E402
from hybridguard_agent.research import mtc_constrained_reselection as base_res  # noqa: E402
from hybridguard_agent.research import mtc_timezone_candidates as tz_cand  # noqa: E402
from hybridguard_agent.research.mtc_resource_relations import MEMORY_ID  # noqa: E402
from hybridguard_agent.research.rule_learning.contracts import cell  # noqa: E402
from hybridguard_agent.research.rule_learning.models import Atom, RuleModel  # noqa: E402
from hybridguard_agent.research.rule_learning.predictor import predict as rule_predict  # noqa: E402
from hybridguard_agent.research.rule_learning_v2.adapter import TrainAccess  # noqa: E402
from hybridguard_agent.research.rule_learning_v2.semantic_selection import (  # noqa: E402
    greedy_semantic,
    retain_semantic,
)

REPRO_CMD = (
    "deliverables/cross_endpoint_four_view_comparison_v1/.runtime/bin/python -B "
    "deliverables/rebuttal_submission55_v1/e5_web8_counterfactual/run.py"
)

F_DEV_MEM = "app.web_data.navigator_layer.device_memory"
R_WEB8_CTRL_ID = f"CONTROL:{F_DEV_MEM}:LE:8.0"
R_WEB8_CAT_ID = "EXT:WEB_MEMORY_GT_8_GIB"


def _r_web8_ctrl_atom() -> Atom:
    return Atom(
        R_WEB8_CTRL_ID,
        "CONTROL",
        ("app_web67",),
        ("EXTERNAL_W3C_SPEC_CAP_V1",),
        (R_WEB8_CTRL_ID,),
        "CONTROL_LE",
        {"field": F_DEV_MEM, "threshold": 8.0},
    )


def _r_web8_cat_atom() -> Atom:
    return Atom(
        R_WEB8_CAT_ID,
        "EXTERNAL_SINGLE_LAYER",
        ("app_web67",),
        ("EXTERNAL_W3C_SPEC_CAP_V1",),
        (R_WEB8_CAT_ID,),
        "CATALOG_CONDITION",
        {
            "field": F_DEV_MEM,
            "field_refs": [F_DEV_MEM],
            "signal_group": "memory_capacity",
            "condition": {
                "operator": "WEB_MEMORY_STRICTLY_ABOVE_8_GIB",
                "operands": [F_DEV_MEM],
                "parameters": {"threshold_gib": 8.0, "comparison": "strict_greater_than"},
            },
        },
    )


def _r_web8_cell(raw_cells: dict, mode: str) -> dict:
    """Evaluate R_WEB8 directly from UNFITTED_CONTROL device_memory cell."""
    src = raw_cells.get(f"UNFITTED_CONTROL:{F_DEV_MEM}")
    if not isinstance(src, dict) or src.get("evaluation_status") != "OK":
        return cell("FAILED", "R_WEB8_SOURCE_FAILED")
    if not src.get("available"):
        return cell("U", src.get("reason") or "R_WEB8_SOURCE_UNAVAILABLE")
    val = src.get("value")
    if type(val) not in (int, float) or val <= 0:
        return cell("U", "R_WEB8_NONPOSITIVE_OR_INVALID")
    if mode == "ctrl":
        # CONTROL_LE:8.0 -> T if val <= 8.0, F if val > 8.0
        return cell("T" if val <= 8.0 else "F", "EXTERNAL_W3C_LE_8")
    # CATALOG: T if val > 8.0, F if val <= 8.0
    return cell("T" if val > 8.0 else "F", "EXTERNAL_W3C_GT_8")


def _encode_row(raw_cells: dict, encoder: dict, atoms: tuple[Atom, ...], web8_mode: str | None) -> dict:
    extra_ids = {R_WEB8_CTRL_ID, R_WEB8_CAT_ID}
    base_names = [a.atom_id for a in atoms if a.atom_id not in extra_ids]
    out = c.engine.encode(raw_cells, encoder, base_names)
    for a in atoms:
        if a.atom_id == R_WEB8_CTRL_ID:
            out[a.atom_id] = _r_web8_cell(raw_cells, "ctrl")
        elif a.atom_id == R_WEB8_CAT_ID:
            out[a.atom_id] = _r_web8_cell(raw_cells, "cat")
    return out


def _fit_variant(fold, c_rows, c_meta, m_rows, mtc_train_ids, encoder, scheme_base: str, web8_mode: str | None) -> dict:
    fid = fold["fold_id"]
    train_ids = list(fold["train_ids"])
    full_atoms = c.engine.frozen_atoms(encoder)
    if scheme_base == "web_only":
        atoms = [a for a in full_atoms if c.engine.allowed(a, "A_APP_WEB_ONLY")]
    else:
        atoms = list(full_atoms)
    if web8_mode == "ctrl":
        atoms.append(_r_web8_ctrl_atom())
    elif web8_mode == "cat":
        atoms.append(_r_web8_cat_atom())
    atoms_t = tuple(atoms)

    job = {"fold_id": fid, "train_ids": train_ids, "outer_test_ids": list(fold["outer_test_ids"])}
    t_raw = {sid: c_rows[sid]["raw"] for sid in train_ids}
    t_meta = {sid: c_meta[sid] for sid in train_ids}
    access = TrainAccess(job, t_raw, t_meta)
    ctrl_enc = {sid: _encode_row(t_raw[sid], encoder, atoms_t, web8_mode) for sid in train_ids}
    mtc_enc = {sid: _encode_row(m_rows[sid]["raw"], encoder, atoms_t, web8_mode) for sid in mtc_train_ids}

    deadline = time.monotonic() + 60.0
    prob = base_res.DualNormalProblem(access, ctrl_enc, atoms_t, deadline, mtc_enc, mtc_train_ids, scheme="B")
    sparse, _, _ = greedy_semantic(prob, deadline)
    selected, _, trace = retain_semantic(prob, sparse, deadline)

    atom_map = {a.atom_id: a for a in atoms_t}
    sel_ids = {l.atom_id for cl in selected for l in cl.literals}
    sel_atoms = tuple(sorted((atom_map[i] for i in sel_ids), key=lambda a: a.atom_id))
    model = RuleModel(
        method_id="R_KEEP_SWAP_V2",
        status="FITTED" if selected else "EMPTY_MODEL",
        clauses=tuple(selected),
        atoms=sel_atoms,
        binding={"experiment_id": "E5_web8", "variant": f"{scheme_base}_{web8_mode}"},
        view={"view_id": f"E5:{scheme_base}:{web8_mode}", "input_atom_ids": sorted(a.atom_id for a in atoms_t)},
        fit={"fold_id": fid},
        encoder=deepcopy(encoder),
    )

    cstats = base_res._candidate_statistics(prob, selected)
    mem_stats = [
        {
            "clause_id": x["clause_id"],
            "controlled_attack_T": x["controlled_attack"]["T"],
            "attack_configurations": x["attack_configurations"],
            "mtc_normal": x["mtc_normal"],
            "admitted": x["admitted"],
            "selected": x["selected"],
            "selection_reasons": x["selection_reasons"],
        }
        for x in cstats
        if x["clause_id"] in (
            f"{MEMORY_ID}:POSITIVE",
            f"{R_WEB8_CTRL_ID}:NEGATIVE",
            f"{R_WEB8_CAT_ID}:POSITIVE",
            f"CONTROL:{F_DEV_MEM}:LE:2.0:NEGATIVE",
        )
    ]
    return {
        "model": model,
        "atoms": atoms_t,
        "sparse_clauses": sorted(cl.id for cl in sparse),
        "clauses": sorted(cl.id for cl in selected),
        "memory_candidate_stats": mem_stats,
        "retention_swaps": [t for t in trace if t.get("operation") == "SWAP_SEMANTIC_QUALITY"],
    }


def _predict_state(model: RuleModel, atoms_t, raw_cells: dict, sid: str, web8_mode: str | None) -> str:
    if model.status in ("EMPTY_MODEL", "FAILED"):
        return model.status
    sel_atoms = model.atoms
    feats = _encode_row(raw_cells, model.encoder, sel_atoms, web8_mode)
    p = rule_predict(model, sid, {"features": feats, "view_id": model.view["view_id"]})
    return p.get("logical_state") or p["decision"]


def main() -> None:
    s = c.settings()
    ev = c.load_all_evaluation()
    frozen_models = c.load_ablation_models()
    c_rows, c_meta, _, _ = ev["controlled"]
    m_rows, _, m_members, _, _ = ev["mtc"]
    s_rows, s_members, _ = ev["specialists"]
    mtc_train_ids = list(s["mtc_normal_train_ids"])
    mtc_splits = {
        sp: [m["sample_id"] for m in m_members if m["subset"] == sp]
        for sp in ("discovery", "development", "reserved_validation")
    }
    mem_eff = [m["sample_id"] for m in s_members if m["cohort"] == "memory" and m["identity"] == "EFFECTIVE_INTERVENTION"]
    mem_norm = [m["sample_id"] for m in s_members if m["cohort"] == "memory" and m["identity"] == "NORMAL"]
    tz_norm = [m["sample_id"] for m in s_members if m["cohort"] == "timezone" and m["identity"] == "NORMAL"]

    variants = (
        ("web_only_base", "web_only", None),
        ("web_only_plus_web8_ctrl", "web_only", "ctrl"),
        ("web_only_plus_web8_cat", "web_only", "cat"),
        ("full_base", "full", None),
        ("full_plus_web8_ctrl", "full", "ctrl"),
        ("full_plus_web8_cat", "full", "cat"),
    )

    results = {}
    csv_rows = []
    for vname, sbase, wmode in variants:
        atk_all, norm_all = [], []
        fold_out = {}
        for f in s["folds"]:
            fid = f["fold_id"]
            enc = frozen_models["APP_FULL"][fid].encoder
            fit = _fit_variant(f, c_rows, c_meta, m_rows, mtc_train_ids, enc, sbase, wmode)
            mdl = fit["model"]
            for sid in f["outer_test_ids"]:
                st = _predict_state(mdl, fit["atoms"], c_rows[sid]["raw"], sid, wmode)
                (atk_all if c_meta[sid]["phase"] == "attack" else norm_all).append(st)
            me = c.state_counts(_predict_state(mdl, fit["atoms"], s_rows[sid]["raw"], sid, wmode) for sid in mem_eff)
            mn = c.state_counts(_predict_state(mdl, fit["atoms"], s_rows[sid]["raw"], sid, wmode) for sid in mem_norm)
            tn = c.state_counts(_predict_state(mdl, fit["atoms"], s_rows[sid]["raw"], sid, wmode) for sid in tz_norm)
            mtc_res = {
                sp: c.state_counts(_predict_state(mdl, fit["atoms"], m_rows[sid]["raw"], sid, wmode) for sid in ids)
                for sp, ids in mtc_splits.items()
            }
            fold_out[fid] = {
                "sparse_clauses": fit["sparse_clauses"],
                "clauses": fit["clauses"],
                "selected_R_REL": f"{MEMORY_ID}:POSITIVE" in fit["clauses"],
                "selected_R_WEB8": (f"{R_WEB8_CTRL_ID}:NEGATIVE" in fit["clauses"] or f"{R_WEB8_CAT_ID}:POSITIVE" in fit["clauses"]),
                "memory_specialist_eff": me,
                "memory_specialist_norm": mn,
                "timezone_specialist_norm": tn,
                "mtc": mtc_res,
                "memory_candidate_stats": fit["memory_candidate_stats"],
                "retention_swaps": fit["retention_swaps"],
            }
        ac = c.state_counts(atk_all)
        nc = c.state_counts(norm_all)
        results[vname] = {"main_attack": ac, "main_normal": nc, "folds": fold_out}
        f0 = fold_out[c.FOLD_IDS[0]]
        csv_rows.append(
            {
                "variant": vname,
                "main_atk_T": ac["T"],
                "main_norm_T": nc["T"],
                "mem_spec_eff_f01": f0["memory_specialist_eff"]["T"],
                "mem_spec_norm_f01": f0["memory_specialist_norm"]["T"],
                "tz_spec_norm_f01": f0["timezone_specialist_norm"]["T"],
                "mtc_disc_T_f01": f0["mtc"]["discovery"]["T"],
                "mtc_dev_T_f01": f0["mtc"]["development"]["T"],
                "mtc_res_T_f01": f0["mtc"]["reserved_validation"]["T"],
                "mtc_disc_U_f01": f0["mtc"]["discovery"]["U"],
                "selected_R_REL_folds": sum(1 for v in fold_out.values() if v["selected_R_REL"]),
                "selected_R_WEB8_folds": sum(1 for v in fold_out.values() if v["selected_R_WEB8"]),
            }
        )

    metrics = {
        "experiment": "E5_web8_counterfactual",
        "generated_at": c.stamp(),
        "repro_command": REPRO_CMD,
        "tzdb": c.tzdb_info(),
        "results": results,
    }
    lines = [
        "# E5: Counterfactual Admission of `R_WEB8` (`W > 8 GiB`)",
        "",
        f"- Generated (UTC): `{metrics['generated_at']}`",
        f"- Repro command: `{REPRO_CMD}`",
        "- Exact same 3-fold LOEO, frozen encoders, controlled clean budget `<=8/168`, MTC budget `<=31/630`, and `>=90%` coverage.",
        "- Tested both `CONTROL_LE` (`web8_ctrl`) and `CATALOG_CONDITION` (`web8_cat`) encodings of `W > 8 GiB` to check semantic-quality tie-breaking.",
        "",
        "| Variant | Main `T/126` | Main FP | Mem Spec `T/18` (f01) | TZ Spec FP/30 (f01) | MTC `disc/dev/res` `T` (f01) | `R_REL` folds | `R_WEB8` folds |",
        "| :--- | ---: | ---: | ---: | ---: | :---: | ---: | ---: |",
    ]
    for r in csv_rows:
        lines.append(
            f"| `{r['variant']}` | `{r['main_atk_T']}/126` | `{r['main_norm_T']}` | "
            f"`{r['mem_spec_eff_f01']}/18` | `{r['tz_spec_norm_f01']}` | "
            f"`{r['mtc_disc_T_f01']}/{r['mtc_dev_T_f01']}/{r['mtc_res_T_f01']}` | "
            f"`{r['selected_R_REL_folds']}/3` | `{r['selected_R_WEB8_folds']}/3` |"
        )
    lines += ["", "## Selected Memory Clauses (Fold 01)", ""]
    for vname, _, _ in variants:
        f0 = results[vname]["folds"][c.FOLD_IDS[0]]
        lines.append(f"- `{vname}`: `SPARSE` -> `{f0['sparse_clauses']}` ; `RETENTION` -> `{f0['clauses']}`")
    lines.append("")

    c.write_json(OUT_DIR / "metrics.json", metrics)
    c.write_csv(OUT_DIR / "summary.csv", csv_rows)
    c.write_text(OUT_DIR / "REPORT.md", "\n".join(lines))
    print("E5 complete:", [(r["variant"], r["main_atk_T"], r["mem_spec_eff_f01"]) for r in csv_rows])


if __name__ == "__main__":
    main()
