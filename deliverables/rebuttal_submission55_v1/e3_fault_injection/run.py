"""E3: Missingness, ambiguity, and binding fault injection (4-state vs binary).

Evaluates APP_FULL (4-state), Fail-open (U/FAILED->F), Fail-closed (U/FAILED->T),
and frozen APP_TREE across:
  - Controlled held-out 378 (126 attack + 252 normal, own outer fold)
  - Memory specialist (18 effective + 48 normal, all 3 folds)
  - Timezone specialist (6 effective + 30 normal, all 3 folds)
  - MTC reserved_validation (117 normal, all 3 folds)

Strictly read-only on all frozen deliverables and archives.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import random
import sys

sys.dont_write_bytecode = True

OUT_DIR = Path(__file__).resolve().parent
PARENT = OUT_DIR.parent
if str(PARENT) not in sys.path:
    sys.path.insert(0, str(PARENT))

import common as c  # noqa: E402
from hybridguard_agent.research import mtc_resource_relations as mem_rel  # noqa: E402
from hybridguard_agent.research import mtc_timezone_relation as tz_rel  # noqa: E402
from hybridguard_agent.research.rule_learning.contracts import cell  # noqa: E402

REPRO_CMD = (
    "deliverables/cross_endpoint_four_view_comparison_v1/.runtime/bin/python -B "
    "deliverables/rebuttal_submission55_v1/e3_fault_injection/run.py"
)

# 2026-03-08 06:55:00 UTC .. 07:05:00 UTC (crosses America/New_York spring DST at 07:00 UTC)
DST_START_MS = int(datetime(2026, 3, 8, 6, 55, 0, tzinfo=timezone.utc).timestamp() * 1000)
DST_END_MS = int(datetime(2026, 3, 8, 7, 5, 0, tzinfo=timezone.utc).timestamp() * 1000)

F_DEV_MEM = "app.web_data.navigator_layer.device_memory"
F_NAT_MEM = "app.android_native_data.memory_layer.total_memory_gb"
F_NAT_TZ = "app.android_native_data.locale_timezone_layer.native_timezone_id"
F_NAT_TZ_RAW = "app.android_native_data.locale_timezone_layer.native_timezone_offset_min"
F_WEB_TZ_OFF = "app.web_data.execution_layer.timezone_offset"
F_LANG = "app.web_data.navigator_layer.language"
F_LANGS = "app.web_data.navigator_layer.languages"
F_UA = "app.web_data.navigator_layer.user_agent"
F_PLAT = "app.web_data.navigator_layer.platform"
F_MIME = "app.web_data.automation_surface_layer.mime_types_count"
F_IH = "app.web_data.screen_layer.inner_height"

SELECTED_OPERAND_FIELDS = (
    F_DEV_MEM,
    F_NAT_MEM,
    F_NAT_TZ,
    F_NAT_TZ_RAW,
    F_WEB_TZ_OFF,
    F_LANG,
    F_LANGS,
    F_UA,
    F_PLAT,
    F_MIME,
    F_IH,
)
SEEDS = (101, 202, 303)


def _atom_field_map(models: dict) -> dict[str, set[str]]:
    """Map base/raw atom_id (including UNFITTED_CONTROL:...) to dependent fields."""
    mapping: dict[str, set[str]] = defaultdict(set)
    for fid in c.FOLD_IDS:
        enc = models["APP_FULL"][fid].encoder
        for atom in c.engine.frozen_atoms(enc):
            deps = c.engine.dependency(atom)["operands"]
            raw_key = atom.atom_id
            if raw_key.startswith("CONTROL:") and ":LE:" in raw_key:
                raw_key = "UNFITTED_CONTROL:" + raw_key.removeprefix("CONTROL:").split(":LE:")[0]
            mapping[raw_key].update(deps)
    return mapping


def _build_specialist_bound(ev: dict) -> dict[str, dict]:
    """Reconstruct bound memory/timezone dict for specialist records via frozen adapter."""
    d = c.app177_data()
    _, _, s_refs = ev["specialists"]
    bounds = {}
    versions = {
        14: "1.6.7-expanded-v2.2-webgl1",
        15: "1.6.8-expanded-v2.2-geometry",
        16: "1.6.9-expanded-v2.2-geometry",
    }
    refs = set(tz_rel.FIELDS) | {tz_rel.WEB_ZONE} | set(mem_rel.FIELDS)
    for sid, (ref, session, version) in s_refs.items():
        raw_obj = d.raw_at(ref, session)
        p = raw_obj["canonical_received_payload"]
        cs = p["collection_status"]["fields"]
        f, st, q = {}, {}, {}
        for spec in d.mapping_contract()["fields"]:
            key = spec["field"]
            if key not in refs:
                continue
            paths = (spec["source_logical_path"], spec["legacy_alias"])
            values = [d.at_path(p, x) for x in paths]
            present = [v for v in values if v is not d.MISSING]
            statuses = [cs[x] for x in paths if x in cs]
            if present:
                f[key] = deepcopy(present[0])
            st[key] = statuses[0] if statuses else None
            q[key] = (
                d.quality_for(key, f.get(key), st[key])
                if isinstance(st[key], str) and st[key] in c.source.STATUSES
                else None
            )
        b = c.source._result(
            {
                "app_session_id": session,
                "session_id": session,
                "raw_reference": ref,
                "collector_version_code": version,
                "collector_version_name": versions[version],
            },
            f,
            st,
            q,
        )
        b["acquisition_time"] = c.tz_sources._time_evidence(p, session, ref)
        bounds[sid] = b
    return bounds


def _recompute_relations(raw_cells: dict, bound: dict) -> dict:
    mem_cell = mem_rel.evaluate(bound)[mem_rel.MEMORY_ID]
    tz_cell = c.evaluate_timezone_relation(bound)[tz_rel.TIMEZONE_ID]
    raw_cells[mem_rel.MEMORY_ID] = {
        k: deepcopy(mem_cell[k]) for k in ("value", "available", "evaluation_status", "reason")
    }
    raw_cells[tz_rel.TIMEZONE_ID] = {
        k: deepcopy(tz_cell[k]) for k in ("value", "available", "evaluation_status", "reason")
    }
    return raw_cells


def _mask_fields(
    raw_cells: dict,
    bound: dict,
    fields: set[str],
    atom_fields: dict[str, set[str]],
    *,
    device_mem_zero: bool = False,
) -> dict:
    out = deepcopy(raw_cells)
    b = deepcopy(bound)
    need_rel = bool(fields & (set(mem_rel.FIELDS) | set(tz_rel.FIELDS)))
    for f in fields:
        if f in b.get("features", {}) or f in set(mem_rel.FIELDS) | set(tz_rel.FIELDS):
            if f == F_DEV_MEM and device_mem_zero:
                b.setdefault("features", {})[f] = 0
                b.setdefault("field_status", {})[f] = "observed"
                b.setdefault("field_quality", {})[f] = "observed_value"
            else:
                b.setdefault("features", {}).pop(f, None)
                b.setdefault("field_status", {})[f] = "missing"
                b.setdefault("field_quality", {})[f] = "missing"
    for rk, deps in atom_fields.items():
        if rk in (mem_rel.MEMORY_ID, tz_rel.TIMEZONE_ID):
            continue
        if deps & fields and rk in out:
            out[rk] = cell("U", "INJECTED_MISSING:" + ",".join(sorted(deps & fields)))
    if need_rel:
        _recompute_relations(out, b)
    return out


def _apply_scenario(
    scenario: str,
    raw_cells: dict,
    bound: dict,
    atom_fields: dict[str, set[str]],
    selected_raw_keys: set[str],
    rng: random.Random,
) -> dict:
    if scenario == "baseline":
        return deepcopy(raw_cells)
    if scenario == "drop_device_memory_zero":
        return _mask_fields(raw_cells, bound, {F_DEV_MEM}, atom_fields, device_mem_zero=True)
    if scenario == "drop_device_memory_null":
        return _mask_fields(raw_cells, bound, {F_DEV_MEM}, atom_fields)
    if scenario == "drop_native_total_memory":
        return _mask_fields(raw_cells, bound, {F_NAT_MEM}, atom_fields)
    if scenario == "drop_native_timezone_id":
        return _mask_fields(raw_cells, bound, {F_NAT_TZ}, atom_fields)
    if scenario == "drop_languages":
        return _mask_fields(raw_cells, bound, {F_LANG, F_LANGS}, atom_fields)
    if scenario == "drop_user_agent":
        return _mask_fields(raw_cells, bound, {F_UA}, atom_fields)
    if scenario == "drop_mime_types_count":
        return _mask_fields(raw_cells, bound, {F_MIME}, atom_fields)
    if scenario == "drop_joint_mem_tz":
        return _mask_fields(raw_cells, bound, {F_DEV_MEM, F_NAT_TZ}, atom_fields, device_mem_zero=True)
    if scenario == "random_selected_10pct":
        chosen = {f for f in SELECTED_OPERAND_FIELDS if rng.random() < 0.10}
        return _mask_fields(raw_cells, bound, chosen, atom_fields) if chosen else deepcopy(raw_cells)
    if scenario == "random_selected_30pct":
        chosen = {f for f in SELECTED_OPERAND_FIELDS if rng.random() < 0.30}
        return _mask_fields(raw_cells, bound, chosen, atom_fields) if chosen else deepcopy(raw_cells)
    if scenario == "dst_transition_crossing":
        out = deepcopy(raw_cells)
        b = deepcopy(bound)
        b["status"] = "OK"
        b.setdefault("features", {})[F_NAT_TZ] = "America/New_York"
        b.setdefault("field_status", {})[F_NAT_TZ] = "observed"
        b.setdefault("field_quality", {})[F_NAT_TZ] = "observed_value"
        sid = b.get("source_binding", {}).get("app_session_id") or "dst-session"
        b["acquisition_time"] = {
            "status": "observed_device_interval",
            "session_id": sid,
            "started_at_ms": DST_START_MS,
            "finished_at_ms": DST_END_MS,
        }
        return _recompute_relations(out, b)
    if scenario == "binding_session_mismatch":
        out = deepcopy(raw_cells)
        b = deepcopy(bound)
        b.setdefault("source_binding", {})["binding_valid"] = False
        b["source_binding"]["same_app_record"] = False
        return _recompute_relations(out, b)
    if scenario == "binding_time_session_mismatch":
        out = deepcopy(raw_cells)
        b = deepcopy(bound)
        b.setdefault("features", {})[F_NAT_TZ] = "Asia/Shanghai"
        b.setdefault("field_status", {})[F_NAT_TZ] = "observed"
        b.setdefault("field_quality", {})[F_NAT_TZ] = "observed_value"
        b["acquisition_time"] = {
            "status": "observed_device_interval",
            "session_id": "MISMATCHED-SESSION-ID",
            "started_at_ms": 1758528000000,
            "finished_at_ms": 1758528005000,
        }
        return _recompute_relations(out, b)
    if scenario == "operand_type_corrupt_mime_str":
        out = deepcopy(raw_cells)
        rk = "UNFITTED_CONTROL:" + F_MIME
        if rk in out:
            out[rk] = {"value": "corrupt_string", "available": True, "evaluation_status": "OK", "reason": "INJECTED"}
        return out
    if scenario == "operand_type_corrupt_memory_str":
        out = deepcopy(raw_cells)
        b = deepcopy(bound)
        b.setdefault("features", {})[F_DEV_MEM] = "corrupt_string"
        b.setdefault("field_status", {})[F_DEV_MEM] = "observed"
        b.setdefault("field_quality", {})[F_DEV_MEM] = "observed_value"
        return _recompute_relations(out, b)
    if scenario == "drop_unselected_atoms_to_U":
        out = deepcopy(raw_cells)
        for rk in list(out.keys()):
            if rk not in selected_raw_keys:
                out[rk] = cell("U", "INJECTED_UNSELECTED_MISSING")
        return out
    if scenario == "drop_unselected_atoms_to_FAILED":
        out = deepcopy(raw_cells)
        for rk in list(out.keys()):
            if rk not in selected_raw_keys:
                out[rk] = cell("FAILED", "INJECTED_UNSELECTED_FAILED")
        return out
    raise ValueError(f"UNKNOWN_SCENARIO:{scenario}")


SCENARIOS = (
    "baseline",
    "drop_device_memory_zero",
    "drop_device_memory_null",
    "drop_native_total_memory",
    "drop_native_timezone_id",
    "drop_languages",
    "drop_user_agent",
    "drop_mime_types_count",
    "drop_joint_mem_tz",
    "random_selected_10pct",
    "random_selected_30pct",
    "dst_transition_crossing",
    "binding_session_mismatch",
    "binding_time_session_mismatch",
    "operand_type_corrupt_mime_str",
    "operand_type_corrupt_memory_str",
    "drop_unselected_atoms_to_U",
    "drop_unselected_atoms_to_FAILED",
)
STOCHASTIC = {"random_selected_10pct", "random_selected_30pct"}


def _summarize_group(records: list[dict], positive: bool) -> dict:
    # records have keys: base_full, full, tree
    n = len(records)
    full_states = [r["full"] for r in records]
    tree_states = [r["tree"] for r in records]
    open_states = ["F" if s in ("U", "FAILED", "EMPTY_MODEL") else s for s in full_states]
    closed_states = ["T" if s in ("U", "FAILED", "EMPTY_MODEL") else s for s in full_states]

    changed_from_base = sum(1 for r in records if r["full"] != r["base_full"])
    explicit_flagged = sum(1 for s in full_states if s in ("U", "FAILED"))

    out = {
        "N": n,
        "APP_FULL": c.state_counts(full_states),
        "fail_open": c.state_counts(open_states),
        "fail_closed": c.state_counts(closed_states),
        "APP_TREE": c.state_counts(tree_states),
        "changed_from_baseline_full": changed_from_base,
        "explicit_U_or_FAILED": explicit_flagged,
    }
    if positive:
        out["silent_FN_four_state"] = sum(1 for s in full_states if s == "F")
        out["silent_FN_fail_open"] = sum(1 for s in open_states if s == "F")
        out["silent_FN_tree"] = sum(1 for s in tree_states if s == "F")
        out["prevented_silent_FN_vs_fail_open"] = out["silent_FN_fail_open"] - out["silent_FN_four_state"]
    else:
        out["silent_FP_four_state"] = sum(1 for s in full_states if s == "T")
        out["silent_FP_fail_closed"] = sum(1 for s in closed_states if s == "T")
        out["silent_FP_tree"] = sum(1 for s in tree_states if s == "T")
        out["prevented_silent_FP_vs_fail_closed"] = out["silent_FP_fail_closed"] - out["silent_FP_four_state"]
    return out


def _verify_raw_mtc_166_field_drop(ev: dict, models: dict) -> dict:
    """Delete all 166 unselected app.* keys from raw mtc/reserved (117) obs and verify 0 diffs."""
    m_rows, _, m_members, m_obs, m_bound = ev["mtc"]
    res_ids = [m["sample_id"] for m in m_members if m["subset"] == "reserved_validation"]
    keep = set(SELECTED_OPERAND_FIELDS)
    sample_app_keys = {k for k in m_obs[res_ids[0]]["features"] if k.startswith("app.")}
    dropped_count = len(sample_app_keys - keep)
    diffs = 0
    for sid in res_ids:
        obs_copy = deepcopy(m_obs[sid])
        for k in list(obs_copy["features"].keys()):
            if k.startswith("app.") and k not in keep:
                obs_copy["features"][k] = None
                obs_copy["field_status"][k] = "missing"
                obs_copy["field_quality"][k] = "missing"
        # Re-adapt via frozen adapt_mtc_row on full modified observation (bound untouched for selected operands)
        adapted = c.adapt_mtc_row(obs_copy, m_bound[sid])
        for fid in c.FOLD_IDS:
            p0 = c.predict_model(models["APP_FULL"][fid], m_rows[sid]["raw"], sid, "APP_FULL")
            p1 = c.predict_model(models["APP_FULL"][fid], adapted["raw"], sid, "APP_FULL")
            if p0["state"] != p1["state"]:
                diffs += 1
    return {
        "cohort": "mtc_reserved_validation",
        "N": len(res_ids),
        "total_app_keys": len(sample_app_keys),
        "kept_selected_keys": len(keep & sample_app_keys),
        "removed_unselected_keys": dropped_count,
        "folds_checked": len(c.FOLD_IDS),
        "state_diffs_vs_baseline": diffs,
    }


def _build_csv(metrics: dict) -> list[dict]:
    rows = []
    for scenario, block in metrics["scenarios"].items():
        for cohort_key, st in block["summary"].items():
            af = st["APP_FULL"]
            fo = st["fail_open"]
            fc = st["fail_closed"]
            tr = st["APP_TREE"]
            rows.append(
                {
                    "scenario": scenario,
                    "cohort": cohort_key,
                    "N": st["N"],
                    "full_T": af["T"],
                    "full_F": af["F"],
                    "full_U": af["U"],
                    "full_FAILED": af["FAILED"],
                    "fail_open_F": fo["F"],
                    "fail_closed_T": fc["T"],
                    "tree_T": tr["T"],
                    "tree_F": tr["F"],
                    "tree_U": tr["U"],
                    "tree_FAILED": tr["FAILED"],
                    "explicit_U_or_FAILED": st["explicit_U_or_FAILED"],
                    "changed_from_base": st["changed_from_baseline_full"],
                }
            )
    return rows


def _render_report(metrics: dict) -> str:
    rd = metrics["raw_mtc_unselected_drop"]
    lines = [
        "# E3: Missingness, Ambiguity, and Binding Fault Injection (4-State vs Binary)",
        "",
        f"- Generated (UTC): `{metrics['generated_at']}`",
        f"- Repro command: `{REPRO_CMD}`",
        f"- Active tzdb: `{metrics['tzdb']['actual_version']}` (frozen pin: `{metrics['tzdb']['frozen_pinned_version']}`)",
        f"- Note: Stochastic scenarios (`random_selected_10pct/30pct`) are averaged over 3 seeds `{list(SEEDS)}` "
        f"(and pooled totals across 3 seeds are shown in `summary.csv` / table; divide by 3 for per-seed counts).",
        "",
        "## 1. Raw-Field On-Demand Projection Check (`mtc/reserved`, N=117)",
        "",
        f"- Masked `{rd['removed_unselected_keys']}` / `{rd['total_app_keys']}` unselected `app.*` fields "
        f"(keeping `{rd['kept_selected_keys']}` selected operands) and re-ran frozen `adapt_mtc_row` + `APP_FULL` across 3 folds.",
        f"- State diffs vs baseline: **`{rd['state_diffs_vs_baseline']}` / `{rd['N'] * rd['folds_checked']}`**.",
        "",
        "## 2. Controlled Held-Out Attack (N=126, own outer fold) & Normal (N=252, own outer fold)",
        "",
        "| Scenario | Attack 4-State (`T/F/U/FAIL`) | Fail-Open `FN` | Tree `FN` | Normal 4-State (`T/F/U/FAIL`) | Fail-Closed `FP` | Tree (`T/F/U/FAIL`) |",
        "| :--- | :---: | ---: | ---: | :---: | ---: | :---: |",
    ]
    for sc in SCENARIOS:
        sa = metrics["scenarios"][sc]["summary"]["ctrl_attack"]
        sn = metrics["scenarios"][sc]["summary"]["ctrl_normal"]
        af_a, af_n, tr_n = sa["APP_FULL"], sn["APP_FULL"], sn["APP_TREE"]
        lines.append(
            f"| `{sc}` | `{af_a['T']}/{af_a['F']}/{af_a['U']}/{af_a['FAILED']}` | "
            f"`{sa['silent_FN_fail_open']}` | `{sa['silent_FN_tree']}` | "
            f"`{af_n['T']}/{af_n['F']}/{af_n['U']}/{af_n['FAILED']}` | "
            f"`{sn['silent_FP_fail_closed']}` | "
            f"`{tr_n['T']}/{tr_n['F']}/{tr_n['U']}/{tr_n['FAILED']}` |"
        )
    lines += [
        "",
        "## 3. Specialists & MTC Reserved (Fold 01 shown; all 3 folds in `metrics.json`)",
        "",
        "| Scenario | Mem Eff (18) `T/F/U/FAIL` | TZ Eff (6) `T/F/U/FAIL` | TZ Norm (30) `T/F/U/FAIL` | MTC Res (117) `T/F/U/FAIL` | MTC Res Tree `T/F/U/FAIL` |",
        "| :--- | :---: | :---: | :---: | :---: | :---: |",
    ]
    for sc in SCENARIOS:
        sm = metrics["scenarios"][sc]["summary"]["mem_eff_f01"]["APP_FULL"]
        stz = metrics["scenarios"][sc]["summary"]["tz_eff_f01"]["APP_FULL"]
        stn = metrics["scenarios"][sc]["summary"]["tz_norm_f01"]["APP_FULL"]
        sr = metrics["scenarios"][sc]["summary"]["mtc_res_f01"]["APP_FULL"]
        srt = metrics["scenarios"][sc]["summary"]["mtc_res_f01"]["APP_TREE"]
        lines.append(
            f"| `{sc}` | `{sm['T']}/{sm['F']}/{sm['U']}/{sm['FAILED']}` | "
            f"`{stz['T']}/{stz['F']}/{stz['U']}/{stz['FAILED']}` | "
            f"`{stn['T']}/{stn['F']}/{stn['U']}/{stn['FAILED']}` | "
            f"`{sr['T']}/{sr['F']}/{sr['U']}/{sr['FAILED']}` | "
            f"`{srt['T']}/{srt['F']}/{srt['U']}/{srt['FAILED']}` |"
        )
    lines.append("")
    lines.append(f"- **DST transition crossing TZ atom reason check**: `{metrics['dst_reason_check']}`")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    ev = c.load_all_evaluation()
    models = c.load_ablation_models()
    s = c.settings()
    atom_fields = _atom_field_map(models)

    c_rows, _, c_members, c_bound = ev["controlled"]
    m_rows, _, m_members, _, m_bound = ev["mtc"]
    s_rows, s_members, _ = ev["specialists"]
    s_bound = _build_specialist_bound(ev)

    all_bound = {**c_bound, **m_bound, **s_bound}
    all_rows = ev["rows"]

    # Map controlled outer-test sample_id -> fold_id
    sid_to_fold = {}
    for f in s["folds"]:
        for sid in f["outer_test_ids"]:
            sid_to_fold[sid] = f["fold_id"]

    # Selected raw keys per fold (for APP_FULL)
    sel_raw_by_fold = {}
    for fid in c.FOLD_IDS:
        keys = set()
        for a in models["APP_FULL"][fid].atoms:
            rk = a.atom_id
            if rk.startswith("CONTROL:") and ":LE:" in rk:
                rk = "UNFITTED_CONTROL:" + rk.removeprefix("CONTROL:").split(":LE:")[0]
            keys.add(rk)
        sel_raw_by_fold[fid] = keys

    ctrl_atk = [m["sample_id"] for m in c_members if m["identity"] == "EFFECTIVE_INTERVENTION"]
    ctrl_norm = [m["sample_id"] for m in c_members if m["identity"] == "NORMAL"]
    mem_eff = [m["sample_id"] for m in s_members if m["cohort"] == "memory" and m["identity"] == "EFFECTIVE_INTERVENTION"]
    mem_norm = [m["sample_id"] for m in s_members if m["cohort"] == "memory" and m["identity"] == "NORMAL"]
    tz_eff = [m["sample_id"] for m in s_members if m["cohort"] == "timezone" and m["identity"] == "EFFECTIVE_INTERVENTION"]
    tz_norm = [m["sample_id"] for m in s_members if m["cohort"] == "timezone" and m["identity"] == "NORMAL"]
    mtc_res = [m["sample_id"] for m in m_members if m["subset"] == "reserved_validation"]

    # Precompute baseline states
    base_full = {}
    for sid in ctrl_atk + ctrl_norm:
        fid = sid_to_fold[sid]
        base_full[(sid, fid)] = c.predict_model(models["APP_FULL"][fid], all_rows[sid]["raw"], sid, "APP_FULL")["state"]
    for sid in mem_eff + mem_norm + tz_eff + tz_norm + mtc_res:
        for fid in c.FOLD_IDS:
            base_full[(sid, fid)] = c.predict_model(models["APP_FULL"][fid], all_rows[sid]["raw"], sid, "APP_FULL")["state"]

    # Verify DST crossing reason
    sample_dst = _apply_scenario(
        "dst_transition_crossing", all_rows[ctrl_atk[0]]["raw"], all_bound[ctrl_atk[0]], atom_fields, sel_raw_by_fold[c.FOLD_IDS[0]], random.Random(0)
    )
    dst_reason_check = sample_dst[tz_rel.TIMEZONE_ID]

    scenarios_out = {}
    for sc in SCENARIOS:
        seeds = SEEDS if sc in STOCHASTIC else (0,)
        buckets: dict[str, list[dict]] = defaultdict(list)
        for seed in seeds:
            rng = random.Random(seed)
            for label, sids in (("ctrl_attack", ctrl_atk), ("ctrl_normal", ctrl_norm)):
                for sid in sids:
                    fid = sid_to_fold[sid]
                    pert = _apply_scenario(sc, all_rows[sid]["raw"], all_bound[sid], atom_fields, sel_raw_by_fold[fid], rng)
                    pf = c.predict_model(models["APP_FULL"][fid], pert, sid, "APP_FULL")["state"]
                    pt = c.predict_model(models["APP_TREE"][fid], pert, sid, "APP_TREE")["state"]
                    buckets[label].append({"base_full": base_full[(sid, fid)], "full": pf, "tree": pt})
            for prefix, sids in (
                ("mem_eff", mem_eff),
                ("mem_norm", mem_norm),
                ("tz_eff", tz_eff),
                ("tz_norm", tz_norm),
                ("mtc_res", mtc_res),
            ):
                for sid in sids:
                    # Apply one perturbation per (sid, seed) using union of selected raw keys across folds for fair drop_unselected
                    for idx, fid in enumerate(c.FOLD_IDS, 1):
                        pert = _apply_scenario(sc, all_rows[sid]["raw"], all_bound[sid], atom_fields, sel_raw_by_fold[fid], rng)
                        pf = c.predict_model(models["APP_FULL"][fid], pert, sid, "APP_FULL")["state"]
                        pt = c.predict_model(models["APP_TREE"][fid], pert, sid, "APP_TREE")["state"]
                        buckets[f"{prefix}_f0{idx}"].append({"base_full": base_full[(sid, fid)], "full": pf, "tree": pt})
        summary = {}
        for key, recs in sorted(buckets.items()):
            positive = any(tok in key for tok in ("attack", "_eff"))
            summary[key] = _summarize_group(recs, positive=positive)
        scenarios_out[sc] = {"seeds": list(seeds), "summary": summary}

    raw_drop = _verify_raw_mtc_166_field_drop(ev, models)

    metrics = {
        "experiment": "E3_fault_injection",
        "generated_at": c.stamp(),
        "repro_command": REPRO_CMD,
        "tzdb": c.tzdb_info(),
        "dst_interval_utc_ms": [DST_START_MS, DST_END_MS],
        "dst_reason_check": dst_reason_check,
        "selected_raw_keys_by_fold": {k: sorted(v) for k, v in sel_raw_by_fold.items()},
        "raw_mtc_unselected_drop": raw_drop,
        "scenarios": scenarios_out,
    }
    c.write_json(OUT_DIR / "metrics.json", metrics)
    c.write_csv(OUT_DIR / "summary.csv", _build_csv(metrics))
    c.write_text(OUT_DIR / "REPORT.md", _render_report(metrics))
    print(f"E3 complete: {len(SCENARIOS)} scenarios, raw_drop_diffs={raw_drop['state_diffs_vs_baseline']}")


if __name__ == "__main__":
    main()
