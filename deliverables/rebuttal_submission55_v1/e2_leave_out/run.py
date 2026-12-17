"""E2: Generalization stress tests — LORO (E2a), LOFO (E2b), Leave-Attribute-Out (E2c).

Uses the exact frozen DualNormalProblem (scheme='B', controlled alpha=0.05,
MTC discovery alpha=0.05, >=90% candidate & set evaluability, CAP8 limits),
encode_train (numeric quantiles fit strictly on each training split), and
two-stage greedy_semantic -> retain_semantic selector.

Also compares:
  - Pure data-driven reselection
  - Zero-parameter physical-invariant prior (retaining R_REL memory envelope +
    Native-Web timezone relation alongside selected clauses, verified feasible)

Strictly read-only on all frozen deliverables and archives.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from copy import deepcopy
from pathlib import Path
import random
import sys
import time

sys.dont_write_bytecode = True

OUT_DIR = Path(__file__).resolve().parent
PARENT = OUT_DIR.parent
if str(PARENT) not in sys.path:
    sys.path.insert(0, str(PARENT))

import common as c  # noqa: E402
from hybridguard_agent.research import mtc_constrained_reselection as base_res  # noqa: E402
from hybridguard_agent.research import mtc_reselection_candidates as base_cand  # noqa: E402
from hybridguard_agent.research import mtc_timezone_candidates as tz_cand  # noqa: E402
from hybridguard_agent.research.mtc_resource_relations import MEMORY_ID  # noqa: E402
from hybridguard_agent.research.mtc_timezone_relation import TIMEZONE_ID  # noqa: E402
from hybridguard_agent.research.rule_learning.models import Clause, Literal, RuleModel  # noqa: E402
from hybridguard_agent.research.rule_learning.predictor import predict as rule_predict  # noqa: E402
from hybridguard_agent.research.rule_learning_v2.adapter import TrainAccess, encode_train  # noqa: E402
from hybridguard_agent.research.rule_learning_v2.semantic_selection import (  # noqa: E402
    greedy_semantic,
    retain_semantic,
)

REPRO_CMD = (
    "deliverables/cross_endpoint_four_view_comparison_v1/.runtime/bin/python -B "
    "deliverables/rebuttal_submission55_v1/e2_leave_out/run.py"
)

PRIOR_ATOM_IDS = (MEMORY_ID, TIMEZONE_ID)
SEEDS = (101, 202, 303)

SHARED_OR_INVARIANT_RECIPES = (
    *c.TOOL_RECIPES,
    "w9-rule-boundary-cdp-ua-only-v1",
    "w9-rule-boundary-cdp-platform-only-v1",
    "w9-rule-boundary-cdp-ua-platform-desktop-v1",
    "w10-cdp-emulation-timezone-only-v1",
    "w9-rule-boundary-cdp-resource-pair-v1",
)
ISOLATED_ATTR_RECIPES = (
    "w9-stealth-boundary-languages-only-v1",
    "w9-stealth-boundary-plugins-mime-v1",
    "w10-cdp-emulation-screen-metrics-only-v1",
)

ATTRIBUTE_MASK_GROUPS = {
    "drop_ua_platform": {
        "app.web_data.navigator_layer.user_agent",
        "app.web_data.navigator_layer.platform",
    },
    "drop_mime_types": {
        "app.web_data.automation_surface_layer.mime_types_count",
    },
    "drop_languages": {
        "app.web_data.navigator_layer.language",
        "app.web_data.navigator_layer.languages",
    },
    "drop_memory": {
        "app.web_data.navigator_layer.device_memory",
        "app.android_native_data.memory_layer.total_memory_gb",
    },
    "drop_timezone": {
        "app.web_data.execution_layer.timezone_offset",
        "app.android_native_data.locale_timezone_layer.native_timezone_id",
        "app.android_native_data.locale_timezone_layer.native_timezone_offset_min",
    },
}


def _make_model(clauses, all_atoms, encoder, label: str) -> RuleModel:
    atom_map = {a.atom_id: a for a in all_atoms}
    sel_ids = {l.atom_id for cl in clauses for l in cl.literals}
    sel_atoms = tuple(sorted((atom_map[i] for i in sel_ids), key=lambda a: a.atom_id))
    status = "FITTED" if clauses else "EMPTY_MODEL"
    return RuleModel(
        method_id="R_KEEP_SWAP_V2",
        status=status,
        clauses=tuple(clauses),
        atoms=sel_atoms,
        binding={"experiment_id": "E2_leave_out", "label": label},
        view={"view_id": f"E2:{label}", "input_atom_ids": sorted(a.atom_id for a in all_atoms)},
        fit={"label": label},
        encoder=deepcopy(encoder),
    )


def _predict_rm(model: RuleModel, raw_cells: dict, sid: str) -> str:
    if model.status in ("EMPTY_MODEL", "FAILED"):
        return model.status
    names = [a.atom_id for a in model.atoms]
    feats = c.engine.encode(raw_cells, model.encoder, names)
    p = rule_predict(model, sid, {"features": feats, "view_id": model.view["view_id"]})
    return p.get("logical_state") or p["decision"]


def fit_dual_normal(
    train_ids: list[str],
    outer_test_ids: list[str],
    fold_id: str,
    c_raw: dict,
    c_meta: dict,
    m_raw: dict,
    mtc_train_ids: list[str],
    *,
    excluded_fields: set[str] | None = None,
    excluded_atom_ids: set[str] | None = None,
    with_prior: bool = False,
    label: str = "fit",
) -> dict:
    defs = base_cand.definitions()
    job = {"fold_id": fold_id, "train_ids": list(train_ids), "outer_test_ids": list(outer_test_ids)}
    t_raw = {sid: c_raw[sid]["raw"] for sid in train_ids}
    t_meta = {sid: c_meta[sid] for sid in train_ids}
    access = TrainAccess(job, t_raw, t_meta)
    enc_rows, base_atoms, encoder, _ = encode_train(access, defs, "S_FLAT")
    rel_atoms = tuple(tz_cand.registered_atoms())
    all_atoms = tuple(base_atoms) + rel_atoms

    ex_fields = excluded_fields or set()
    ex_aids = excluded_atom_ids or set()

    def _keep(atom) -> bool:
        if atom.atom_id in ex_aids:
            return False
        if ex_fields and (set(c.engine.dependency(atom)["operands"]) & ex_fields):
            return False
        return True

    kept_atoms = tuple(a for a in all_atoms if _keep(a))
    kept_names = [a.atom_id for a in kept_atoms]
    rel_ids = {a.atom_id for a in rel_atoms}

    ctrl_enc = {}
    for sid in train_ids:
        row = {n: enc_rows[sid][n] for n in kept_names if n not in rel_ids}
        for n in kept_names:
            if n in rel_ids:
                row[n] = deepcopy(t_raw[sid][n])
        ctrl_enc[sid] = row

    mtc_enc = {sid: c.engine.encode(m_raw[sid]["raw"], encoder, kept_names) for sid in mtc_train_ids}

    deadline = time.monotonic() + 60.0
    if not kept_atoms:
        model = _make_model((), all_atoms, encoder, label)
        return {"model": model, "clauses": [], "admitted": 0, "kept_atoms": 0, "prior_applied": False}

    prob = base_res.DualNormalProblem(access, ctrl_enc, kept_atoms, deadline, mtc_enc, mtc_train_ids, scheme="B")
    sparse, _, _ = greedy_semantic(prob, deadline)
    selected, _, _ = retain_semantic(prob, sparse, deadline)
    selected_ids = {cl.id for cl in selected}
    admitted_count = len({l.atom_id for cl in prob.candidates for l in cl.literals})

    prior_model = None
    prior_added = []
    if with_prior:
        kept_map = {a.atom_id: a for a in kept_atoms}
        union = list(selected)
        for aid in PRIOR_ATOM_IDS:
            if aid in kept_map:
                cl = Clause((Literal(aid, "POSITIVE"),))
                if cl.id not in selected_ids and cl.id in prob.states:
                    cand = tuple(sorted((*union, cl), key=lambda x: x.id))
                    if len(cand) <= 8 and prob.score(cand)["feasible"]:
                        union = list(cand)
                        prior_added.append(cl.id)
        prior_model = _make_model(tuple(union), all_atoms, encoder, label + "_prior")

    return {
        "model": _make_model(selected, all_atoms, encoder, label),
        "clauses": sorted(cl.id for cl in selected),
        "prior_model": prior_model,
        "prior_clauses": sorted(cl.id for cl in prior_model.clauses) if prior_model else [],
        "prior_added": prior_added,
        "admitted_atoms": admitted_count,
        "kept_atoms": len(kept_atoms),
        "total_atoms": len(all_atoms),
        "clean_budget": prob.budget,
        "mtc_budget": prob.mtc_budget,
    }


def _eval_ids(model: RuleModel, rows: dict, sids: list[str]) -> dict:
    return c.state_counts(_predict_rm(model, rows[sid]["raw"], sid) for sid in sids)


def _run_parity_check(s, c_rows, c_meta, m_rows, mtc_train_ids, frozen_models) -> dict:
    matches = {}
    for f in s["folds"]:
        fid = f["fold_id"]
        res = fit_dual_normal(
            f["train_ids"], f["outer_test_ids"], fid, c_rows, c_meta, m_rows, mtc_train_ids, label=f"parity_{fid}"
        )
        frozen_clauses = sorted(cl.id for cl in frozen_models["APP_FULL"][fid].clauses)
        matches[fid] = {
            "exact_match": res["clauses"] == frozen_clauses,
            "refit_clauses": res["clauses"],
            "frozen_clauses": frozen_clauses,
        }
    return {"all_matched": all(v["exact_match"] for v in matches.values()), "folds": matches}


def _run_e2a_loro(s, c_rows, c_meta, m_rows, mtc_train_ids, mtc_res_ids) -> dict:
    per_recipe = {}
    for recipe in c.ALL_14_RECIPES:
        atk_states_data, norm_states_data = [], []
        atk_states_prior, norm_states_prior = [], []
        fold_details = {}
        for f in s["folds"]:
            fid = f["fold_id"]
            tr = [sid for sid in f["train_ids"] if c_meta[sid]["config_id"] != recipe]
            te = [sid for sid in f["outer_test_ids"] if c_meta[sid]["config_id"] == recipe]
            res = fit_dual_normal(
                tr, te, fid, c_rows, c_meta, m_rows, mtc_train_ids, with_prior=True, label=f"loro_{recipe}_{fid}"
            )
            te_atk = [sid for sid in te if c_meta[sid]["phase"] == "attack"]
            te_norm = [sid for sid in te if c_meta[sid]["phase"] != "attack"]
            atk_states_data.extend(_predict_rm(res["model"], c_rows[sid]["raw"], sid) for sid in te_atk)
            norm_states_data.extend(_predict_rm(res["model"], c_rows[sid]["raw"], sid) for sid in te_norm)
            atk_states_prior.extend(_predict_rm(res["prior_model"], c_rows[sid]["raw"], sid) for sid in te_atk)
            norm_states_prior.extend(_predict_rm(res["prior_model"], c_rows[sid]["raw"], sid) for sid in te_norm)
            fold_details[fid] = {
                "clauses_data": res["clauses"],
                "prior_added": res["prior_added"],
                "mtc_res_data": _eval_ids(res["model"], m_rows, mtc_res_ids),
                "mtc_res_prior": _eval_ids(res["prior_model"], m_rows, mtc_res_ids),
            }
        bucket = (
            "shared_or_invariant"
            if recipe in SHARED_OR_INVARIANT_RECIPES
            else "isolated_single_attr"
            if recipe in ISOLATED_ATTR_RECIPES
            else "observability_probe"
        )
        per_recipe[recipe] = {
            "bucket": bucket,
            "data_driven": {
                "attack": c.state_counts(atk_states_data),
                "normal": c.state_counts(norm_states_data),
            },
            "with_prior": {
                "attack": c.state_counts(atk_states_prior),
                "normal": c.state_counts(norm_states_prior),
            },
            "folds": fold_details,
        }

    def _agg(recipes, mode):
        atk = Counter()
        norm = Counter()
        for r in recipes:
            for k in ("N", "T", "F", "U", "FAILED", "EMPTY_MODEL", "defined"):
                atk[k] += per_recipe[r][mode]["attack"][k]
                norm[k] += per_recipe[r][mode]["normal"][k]
        return {"recipes": len(recipes), "attack": dict(atk), "normal": dict(norm)}

    non_probe = [r for r in c.ALL_14_RECIPES if r not in c.OBSERVABILITY_PROBE_RECIPES]
    totals = {
        mode: {
            "all_14": _agg(c.ALL_14_RECIPES, mode),
            "non_probe_12": _agg(non_probe, mode),
            "shared_or_invariant_9": _agg(SHARED_OR_INVARIANT_RECIPES, mode),
            "isolated_single_attr_3": _agg(ISOLATED_ATTR_RECIPES, mode),
            "observability_probe_2": _agg(c.OBSERVABILITY_PROBE_RECIPES, mode),
        }
        for mode in ("data_driven", "with_prior")
    }
    return {"per_recipe": per_recipe, "totals": totals}


def _run_e2b_lofo(s, c_rows, c_meta, m_rows, mtc_train_ids, mtc_res_ids) -> dict:
    out = {}
    for name, tr_set, te_set in (
        ("boundary8_to_tool4", set(c.BOUNDARY_RECIPES), set(c.TOOL_RECIPES)),
        ("tool4_to_boundary8", set(c.TOOL_RECIPES), set(c.BOUNDARY_RECIPES)),
    ):
        atk_d, norm_d, atk_p, norm_p = [], [], [], []
        by_rec_d = defaultdict(list)
        by_rec_p = defaultdict(list)
        folds = {}
        for f in s["folds"]:
            fid = f["fold_id"]
            tr = [sid for sid in f["train_ids"] if c_meta[sid]["config_id"] in tr_set]
            te = [sid for sid in f["outer_test_ids"] if c_meta[sid]["config_id"] in te_set]
            res = fit_dual_normal(
                tr, te, fid, c_rows, c_meta, m_rows, mtc_train_ids, with_prior=True, label=f"lofo_{name}_{fid}"
            )
            for sid in te:
                sd = _predict_rm(res["model"], c_rows[sid]["raw"], sid)
                sp = _predict_rm(res["prior_model"], c_rows[sid]["raw"], sid)
                if c_meta[sid]["phase"] == "attack":
                    atk_d.append(sd)
                    atk_p.append(sp)
                    by_rec_d[c_meta[sid]["config_id"]].append(sd)
                    by_rec_p[c_meta[sid]["config_id"]].append(sp)
                else:
                    norm_d.append(sd)
                    norm_p.append(sp)
            folds[fid] = {
                "train_n": len(tr),
                "clauses_data": res["clauses"],
                "prior_added": res["prior_added"],
                "mtc_res_data": _eval_ids(res["model"], m_rows, mtc_res_ids),
                "mtc_res_prior": _eval_ids(res["prior_model"], m_rows, mtc_res_ids),
            }
        out[name] = {
            "data_driven": {
                "attack": c.state_counts(atk_d),
                "normal": c.state_counts(norm_d),
                "by_recipe": {r: c.state_counts(v) for r, v in sorted(by_rec_d.items())},
            },
            "with_prior": {
                "attack": c.state_counts(atk_p),
                "normal": c.state_counts(norm_p),
                "by_recipe": {r: c.state_counts(v) for r, v in sorted(by_rec_p.items())},
            },
            "folds": folds,
        }
    return out


def _run_e2c_leave_attr(s, c_rows, c_meta, m_rows, mtc_train_ids, mtc_splits, frozen_models) -> dict:
    groups_out = {}
    for gname, ex_fields in (("baseline_none", set()), *ATTRIBUTE_MASK_GROUPS.items()):
        atk_all, norm_all = [], []
        by_recipe = defaultdict(list)
        folds = {}
        for f in s["folds"]:
            fid = f["fold_id"]
            res = fit_dual_normal(
                f["train_ids"],
                f["outer_test_ids"],
                fid,
                c_rows,
                c_meta,
                m_rows,
                mtc_train_ids,
                excluded_fields=ex_fields,
                label=f"la_{gname}_{fid}",
            )
            for sid in f["outer_test_ids"]:
                st = _predict_rm(res["model"], c_rows[sid]["raw"], sid)
                if c_meta[sid]["phase"] == "attack":
                    atk_all.append(st)
                    by_recipe[c_meta[sid]["config_id"]].append(st)
                else:
                    norm_all.append(st)
            folds[fid] = {
                "clauses": res["clauses"],
                "kept_atoms": res["kept_atoms"],
                "total_atoms": res["total_atoms"],
                "admitted_atoms": res["admitted_atoms"],
                "mtc": {sp: _eval_ids(res["model"], m_rows, ids) for sp, ids in mtc_splits.items()},
            }
        groups_out[gname] = {
            "excluded_fields": sorted(ex_fields),
            "attack": c.state_counts(atk_all),
            "normal": c.state_counts(norm_all),
            "by_recipe": {r: c.state_counts(v) for r, v in sorted(by_recipe.items())},
            "folds": folds,
        }

    # Random atom masking (20% and 40%, 3 seeds)
    rand_out = {}
    for frac_label, frac in (("random_mask_20pct", 0.20), ("random_mask_40pct", 0.40)):
        seed_runs = {}
        for seed in SEEDS:
            rng = random.Random(seed)
            atk_all, norm_all = [], []
            mtc_res_t = []
            for f in s["folds"]:
                fid = f["fold_id"]
                all_aids = sorted(a.atom_id for a in c.engine.frozen_atoms(frozen_models["APP_FULL"][fid].encoder))
                k = int(round(len(all_aids) * frac))
                ex_aids = set(rng.sample(all_aids, k))
                res = fit_dual_normal(
                    f["train_ids"],
                    f["outer_test_ids"],
                    fid,
                    c_rows,
                    c_meta,
                    m_rows,
                    mtc_train_ids,
                    excluded_atom_ids=ex_aids,
                    label=f"ra_{frac_label}_{seed}_{fid}",
                )
                for sid in f["outer_test_ids"]:
                    st = _predict_rm(res["model"], c_rows[sid]["raw"], sid)
                    (atk_all if c_meta[sid]["phase"] == "attack" else norm_all).append(st)
                mtc_res_t.append(_eval_ids(res["model"], m_rows, mtc_splits["reserved_validation"])["T"])
            seed_runs[str(seed)] = {
                "attack": c.state_counts(atk_all),
                "normal": c.state_counts(norm_all),
                "mtc_reserved_T_by_fold": mtc_res_t,
            }
        mean_atk_t = sum(v["attack"]["T"] for v in seed_runs.values()) / len(SEEDS)
        rand_out[frac_label] = {"fraction": frac, "mean_attack_T": round(mean_atk_t, 2), "seeds": seed_runs}
    return {"targeted_groups": groups_out, "random_masking": rand_out}


def _build_csv(metrics: dict) -> list[dict]:
    rows = []
    for recipe, info in metrics["e2a_loro"]["per_recipe"].items():
        for mode in ("data_driven", "with_prior"):
            a, n = info[mode]["attack"], info[mode]["normal"]
            rows.append(
                {
                    "part": "E2a_LORO",
                    "item": recipe,
                    "mode": mode,
                    "atk_T": a["T"],
                    "atk_N": a["N"],
                    "norm_T": n["T"],
                    "norm_N": n["N"],
                    "note": info["bucket"],
                }
            )
    for name, info in metrics["e2b_lofo"].items():
        for mode in ("data_driven", "with_prior"):
            a, n = info[mode]["attack"], info[mode]["normal"]
            rows.append(
                {
                    "part": "E2b_LOFO",
                    "item": name,
                    "mode": mode,
                    "atk_T": a["T"],
                    "atk_N": a["N"],
                    "norm_T": n["T"],
                    "norm_N": n["N"],
                    "note": "",
                }
            )
    for gname, info in metrics["e2c_leave_attr"]["targeted_groups"].items():
        a, n = info["attack"], info["normal"]
        rows.append(
            {
                "part": "E2c_LeaveAttr",
                "item": gname,
                "mode": "data_driven",
                "atk_T": a["T"],
                "atk_N": a["N"],
                "norm_T": n["T"],
                "norm_N": n["N"],
                "note": "",
            }
        )
    return rows


def _render_report(metrics: dict) -> str:
    par = metrics["selector_parity"]
    lines = [
        "# E2: Generalization Stress Tests (LORO / LOFO / Leave-Attribute-Out)",
        "",
        f"- Generated (UTC): `{metrics['generated_at']}`",
        f"- Repro command: `{REPRO_CMD}`",
        f"- Full-fold selector parity vs frozen `APP_FULL`: **`{par['all_matched']}`** (3/3 exact clause match)",
        "- Note: E2a and E2b are **doubly held out** (outer emulator environment + held-out recipe(s) both excluded from training and quantile fitting; MTC discovery 630 kept for budget/coverage constraints).",
        "",
        "## 1. E2a: Leave-One-Recipe-Out (LORO, doubly held out)",
        "",
        "### Totals by Recipe Category",
        "",
        "| Category | Recipes | Data-Driven (`T/N`, `FP`) | With Zero-Param Prior (`T/N`, `FP`) |",
        "| :--- | ---: | :---: | :---: |",
    ]
    for key, label in (
        ("shared_or_invariant_9", "Shared-signal / invariant-backed"),
        ("isolated_single_attr_3", "Isolated single-attribute"),
        ("non_probe_12", "All non-probe (12)"),
        ("observability_probe_2", "Observability-boundary probes"),
        ("all_14", "All 14 recipes"),
    ):
        d = metrics["e2a_loro"]["totals"]["data_driven"][key]
        p = metrics["e2a_loro"]["totals"]["with_prior"][key]
        lines.append(
            f"| {label} | {d['recipes']} | `{d['attack']['T']}/{d['attack']['N']}`, FP `{d['normal']['T']}/{d['normal']['N']}` | "
            f"`{p['attack']['T']}/{p['attack']['N']}`, FP `{p['normal']['T']}/{p['normal']['N']}` |"
        )
    lines += [
        "",
        "### Per-Recipe Breakdown (9 attacks, 18 normals each)",
        "",
        "| Recipe | Bucket | Data-Driven `T/9` | With Prior `T/9` |",
        "| :--- | :--- | ---: | ---: |",
    ]
    for r, info in metrics["e2a_loro"]["per_recipe"].items():
        lines.append(
            f"| `{r}` | `{info['bucket']}` | `{info['data_driven']['attack']['T']}/9` | `{info['with_prior']['attack']['T']}/9` |"
        )
    lines += [
        "",
        "## 2. E2b: Leave-One-Family-Out (LOFO, doubly held out)",
        "",
        "| Transfer | Data-Driven (`T/N`, `FP`) | With Zero-Param Prior (`T/N`, `FP`) |",
        "| :--- | :---: | :---: |",
    ]
    for name, info in metrics["e2b_lofo"].items():
        d, p = info["data_driven"], info["with_prior"]
        lines.append(
            f"| `{name}` | `{d['attack']['T']}/{d['attack']['N']}`, FP `{d['normal']['T']}/{d['normal']['N']}` | "
            f"`{p['attack']['T']}/{p['attack']['N']}`, FP `{p['normal']['T']}/{p['normal']['N']}` |"
        )
    lines += [
        "",
        "## 3. E2c: Leave-Attribute-Out / Leave-Relation-Out (3-fold LOEO)",
        "",
        "| Masked Group | Attack `T/126` | Normal `FP/252` | MTC `disc/dev/res` `T` (fold 01) | MTC `disc` `U` (fold 01) |",
        "| :--- | ---: | ---: | :---: | ---: |",
    ]
    for gname, info in metrics["e2c_leave_attr"]["targeted_groups"].items():
        m0 = info["folds"][c.FOLD_IDS[0]]["mtc"]
        lines.append(
            f"| `{gname}` | `{info['attack']['T']}/126` | `{info['normal']['T']}/252` | "
            f"`{m0['discovery']['T']}/{m0['development']['T']}/{m0['reserved_validation']['T']}` | `{m0['discovery']['U']}` |"
        )
    lines.append("")
    lines.append("### Random Candidate Atom Masking (3 seeds: 101, 202, 303)")
    lines.append("")
    for rname, info in metrics["e2c_leave_attr"]["random_masking"].items():
        vals = [f"seed {sd}: {v['attack']['T']}/126 (FP {v['normal']['T']})" for sd, v in info["seeds"].items()]
        lines.append(f"- `{rname}`: mean **`{info['mean_attack_T']}/126`** ({'; '.join(vals)})")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    s = c.settings()
    ev = c.load_all_evaluation()
    frozen_models = c.load_ablation_models()
    c_rows, c_meta, _, _ = ev["controlled"]
    m_rows, _, m_members, _, _ = ev["mtc"]
    mtc_train_ids = list(s["mtc_normal_train_ids"])
    mtc_splits = {
        sp: [m["sample_id"] for m in m_members if m["subset"] == sp]
        for sp in ("discovery", "development", "reserved_validation")
    }

    parity = _run_parity_check(s, c_rows, c_meta, m_rows, mtc_train_ids, frozen_models)
    if not parity["all_matched"]:
        raise SystemExit(f"E2_SELECTOR_PARITY_FAILED: {parity}")

    e2a = _run_e2a_loro(s, c_rows, c_meta, m_rows, mtc_train_ids, mtc_splits["reserved_validation"])
    e2b = _run_e2b_lofo(s, c_rows, c_meta, m_rows, mtc_train_ids, mtc_splits["reserved_validation"])
    e2c = _run_e2c_leave_attr(s, c_rows, c_meta, m_rows, mtc_train_ids, mtc_splits, frozen_models)

    metrics = {
        "experiment": "E2_leave_out",
        "generated_at": c.stamp(),
        "repro_command": REPRO_CMD,
        "tzdb": c.tzdb_info(),
        "selector_parity": parity,
        "e2a_loro": e2a,
        "e2b_lofo": e2b,
        "e2c_leave_attr": e2c,
    }
    c.write_json(OUT_DIR / "metrics.json", metrics)
    c.write_csv(OUT_DIR / "summary.csv", _build_csv(metrics))
    c.write_text(OUT_DIR / "REPORT.md", _render_report(metrics))
    d14 = e2a["totals"]["data_driven"]["all_14"]["attack"]["T"]
    p14 = e2a["totals"]["with_prior"]["all_14"]["attack"]["T"]
    print(f"E2 complete: parity=OK LORO_data={d14}/126 LORO_prior={p14}/126")


if __name__ == "__main__":
    main()
