"""E0: Archive deep audit, tzdb parity check, and unified frozen metrics ledger.

Read-only with respect to all frozen deliverables and archives.
Outputs: metrics.json, summary.csv, REPORT.md in this directory.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path
import sys

sys.dont_write_bytecode = True

OUT_DIR = Path(__file__).resolve().parent
PARENT = OUT_DIR.parent
if str(PARENT) not in sys.path:
    sys.path.insert(0, str(PARENT))

import common as c  # noqa: E402

REPRO_CMD = (
    "deliverables/cross_endpoint_four_view_comparison_v1/.runtime/bin/python -B "
    "deliverables/rebuttal_submission55_v1/e0_audit/run.py"
)


def _mem_bucket(val) -> str:
    if val is None or not isinstance(val, (int, float)):
        return "missing"
    if val <= 2.0:
        return "<=2"
    if val <= 4.0:
        return "<=4"
    if val <= 8.0:
        return "<=8"
    return ">8"


def _cohort_profile_stats(records: list[dict], obs_by_id: dict[str, dict]) -> dict:
    brands = Counter()
    models = Counter()
    brand_models = Counter()
    apis = Counter()
    releases = Counter()
    native_buckets = Counter()
    native_vals = []
    web_dm = Counter()
    versions = Counter()
    for r in records:
        sid = r["sample_id"]
        prof = r["profile"]
        mfr = prof.get("manufacturer")
        mdl = prof.get("model")
        brands[mfr] += 1
        models[mdl] += 1
        brand_models[(mfr, mdl)] += 1
        if prof.get("android_api") is not None:
            apis[int(prof["android_api"])] += 1
        if prof.get("android_release") is not None:
            releases[str(prof["android_release"])] += 1
        obs = obs_by_id[sid]
        feats = obs["features"]
        nm = feats.get("app.android_native_data.memory_layer.total_memory_gb")
        native_buckets[_mem_bucket(nm)] += 1
        if isinstance(nm, (int, float)):
            native_vals.append(float(nm))
        wm = feats.get("app.web_data.navigator_layer.device_memory")
        web_dm[str(wm)] += 1
        versions[str(obs.get("app", {}).get("collector_version_code"))] += 1
    return {
        "N": len(records),
        "unique_brands": len(brands),
        "unique_brands_casefold": len({(b or "").strip().lower() for b in brands}),
        "unique_models": len(models),
        "unique_brand_model_pairs": len(brand_models),
        "unique_android_apis": len(apis),
        "unique_android_releases": len(releases),
        "android_api_min": min(apis) if apis else None,
        "android_api_max": max(apis) if apis else None,
        "android_api_counts": dict(sorted(apis.items())),
        "android_release_counts": dict(sorted(releases.items())),
        "native_total_memory_gb_buckets": {
            k: native_buckets[k] for k in ("<=2", "<=4", "<=8", ">8", "missing")
        },
        "native_total_memory_gb_min": round(min(native_vals), 4) if native_vals else None,
        "native_total_memory_gb_max": round(max(native_vals), 4) if native_vals else None,
        "web_device_memory_counts": dict(sorted(web_dm.items())),
        "collector_version_counts": dict(sorted(versions.items())),
    }


def _verify_tzdb_parity(ev: dict, models: dict) -> dict:
    """Compare live inference under active tzdb against frozen App177 predictions."""
    frozen_full = c.read_jsonl(c.APP177_DIR / "results/full_predictions.jsonl.gz")
    frozen_abl = c.read_jsonl(c.APP177_DIR / "results/predictions.jsonl.gz")
    rows = ev["rows"]

    checked = Counter()
    mismatches = []
    for rec in (*frozen_full, *frozen_abl):
        scheme = rec["scheme"]
        stage = rec["stage"]
        expected_stage = "FITTED" if scheme == "APP_TREE" else "RETENTION"
        if scheme not in c.PRIMARY_SCHEMES or stage != expected_stage:
            continue
        sid = rec["sample_id"]
        fold_id = rec["fold_id"]
        pred = c.predict_model(models[scheme][fold_id], rows[sid]["raw"], sid, scheme)
        checked[scheme] += 1
        same = (
            pred["decision"] == rec["decision"]
            and pred["state"] == rec["state"]
            and sorted(pred["triggered_rules"]) == sorted(rec.get("triggered_rules", []))
        )
        if not same and len(mismatches) < 20:
            mismatches.append(
                {
                    "scheme": scheme,
                    "fold_id": fold_id,
                    "sample_id": sid,
                    "cohort": rec.get("cohort"),
                    "frozen_decision": rec["decision"],
                    "live_decision": pred["decision"],
                    "frozen_state": rec["state"],
                    "live_state": pred["state"],
                    "frozen_rules": rec.get("triggered_rules", []),
                    "live_rules": pred["triggered_rules"],
                }
            )
    return {
        "tzdb": c.tzdb_info(),
        "checked_by_scheme": dict(sorted(checked.items())),
        "total_checked": sum(checked.values()),
        "mismatch_count": len(mismatches),
        "mismatches": mismatches,
        "passed": len(mismatches) == 0 and sum(checked.values()) > 0,
    }


def _audit_mtc_cohorts() -> dict:
    registry = c.read_jsonl(c.MTC_REGISTRY)
    paired_244_obs = {r["sample_id"]: r for r in c.read_jsonl(c.MTC_SNAPSHOT / "paired_244.jsonl")}
    app_only_obs = {r["sample_id"]: r for r in c.read_jsonl(c.MTC_SNAPSHOT / "app_only_177.jsonl")}
    partial_obs = {r["sample_id"]: r for r in c.read_jsonl(c.MTC_SNAPSHOT / "partial.jsonl")}

    role_counts = Counter((r["source_view"], r["analysis_role"]) for r in registry)
    paired_reg = [r for r in registry if r["source_view"] == "paired_244"]
    primary_reg = [r for r in registry if r["analysis_role"] == "primary_representative"]
    app_only_reg = [r for r in registry if r["analysis_role"] == "reserve_app_only_177"]
    partial_reg = [r for r in registry if r["analysis_role"] == "reserve_partial"]

    splits = defaultdict(list)
    for r in primary_reg:
        splits[r["split"]].append(r)

    def _model_set(recs):
        return {r["profile"]["model"] for r in recs}

    def _bm_set(recs):
        return {(r["profile"]["manufacturer"], r["profile"]["model"]) for r in recs}

    def _group_set(recs):
        return {r["group_id"] for r in recs}

    disc, dev, res = splits["discovery"], splits["development"], splits["reserved_validation"]
    split_stats = {}
    for name, recs in (("discovery", disc), ("development", dev), ("reserved_validation", res)):
        st = _cohort_profile_stats(recs, paired_244_obs)
        st["unique_groups"] = len(_group_set(recs))
        split_stats[name] = st

    disjoint = {
        "dev_vs_disc_model_overlap": len(_model_set(dev) & _model_set(disc)),
        "dev_vs_disc_model_total": len(_model_set(dev)),
        "dev_vs_disc_brand_model_overlap": len(_bm_set(dev) & _bm_set(disc)),
        "dev_vs_disc_group_overlap": len(_group_set(dev) & _group_set(disc)),
        "res_vs_disc_model_overlap": len(_model_set(res) & _model_set(disc)),
        "res_vs_disc_model_total": len(_model_set(res)),
        "res_vs_disc_brand_model_overlap": len(_bm_set(res) & _bm_set(disc)),
        "res_vs_disc_group_overlap": len(_group_set(res) & _group_set(disc)),
        "dev_vs_res_model_overlap": len(_model_set(dev) & _model_set(res)),
    }

    # Reserve app_only_177 model novelty vs discovery and vs all 891 primary
    primary_models = _model_set(primary_reg)
    disc_models = _model_set(disc)
    primary_brands = {r["profile"]["manufacturer"] for r in primary_reg}
    ao_unseen_disc_models = _model_set(app_only_reg) - disc_models
    ao_unseen_891_models = _model_set(app_only_reg) - primary_models
    ao_unseen_891_brands = sorted({r["profile"]["manufacturer"] for r in app_only_reg} - primary_brands)

    # Non-UTC+8 / timezone_offset > -480 records
    def _tz_audit(recs, obs_map):
        non_480 = []
        gt_480 = []
        tz_dist = Counter()
        for r in recs:
            sid = r["sample_id"]
            f = obs_map[sid]["features"]
            wo = f.get("app.web_data.execution_layer.timezone_offset")
            nid = f.get("app.android_native_data.locale_timezone_layer.native_timezone_id")
            wid = f.get("app.web_data.execution_layer.timezone_id")
            tz_dist[str(wo)] += 1
            entry = {
                "sample_id": sid,
                "split": r.get("split"),
                "analysis_role": r.get("analysis_role"),
                "manufacturer": r["profile"].get("manufacturer"),
                "model": r["profile"].get("model"),
                "android_api": r["profile"].get("android_api"),
                "native_timezone_id": nid,
                "web_timezone_id": wid,
                "web_timezone_offset": wo,
            }
            if wo is not None and wo != -480:
                non_480.append(entry)
            if isinstance(wo, (int, float)) and wo > -480:
                gt_480.append(entry)
        return {
            "N": len(recs),
            "web_timezone_offset_counts": dict(sorted(tz_dist.items())),
            "non_minus480_count": len(non_480),
            "non_minus480_records": non_480,
            "gt_minus480_count": len(gt_480),
            "gt_minus480_records": gt_480,
        }

    return {
        "registry_total": len(registry),
        "registry_role_counts": {f"{k[0]}:{k[1]}": v for k, v in sorted(role_counts.items())},
        "paired_244_1028": _cohort_profile_stats(paired_reg, paired_244_obs),
        "primary_891": _cohort_profile_stats(primary_reg, paired_244_obs),
        "primary_891_splits": split_stats,
        "primary_891_disjointness": disjoint,
        "reserve_app_only_177_654": {
            **_cohort_profile_stats(app_only_reg, app_only_obs),
            "unseen_models_vs_discovery_630": len(ao_unseen_disc_models),
            "unseen_records_vs_discovery_630": sum(
                1 for r in app_only_reg if r["profile"]["model"] in ao_unseen_disc_models
            ),
            "unseen_models_vs_primary_891": len(ao_unseen_891_models),
            "unseen_records_vs_primary_891": sum(
                1 for r in app_only_reg if r["profile"]["model"] in ao_unseen_891_models
            ),
            "unseen_brands_vs_primary_891": ao_unseen_891_brands,
        },
        "reserve_partial_11": {
            **_cohort_profile_stats(partial_reg, partial_obs),
            "split_counts": dict(Counter(r["split"] for r in partial_reg)),
        },
        "timezone_audit_paired_244": _tz_audit(paired_reg, paired_244_obs),
        "timezone_audit_primary_891": _tz_audit(primary_reg, paired_244_obs),
    }


def _audit_recipes(ev: dict) -> dict:
    cfgs = c.read_json(c.ROOT / "deliverables/webgl1_fresh_comparison_v1/CONFIGURATIONS.json")
    cfg_by_id = {x["configId"]: x for x in cfgs}
    _, c_meta, c_members, c_bound = ev["controlled"]

    env_native_mem = defaultdict(Counter)
    recipe_stats = []
    for cid in c.ALL_14_RECIPES:
        cfg = cfg_by_id.get(cid, {})
        group = (
            "tool_preset"
            if cid in c.TOOL_RECIPES
            else "boundary_single_or_pair"
            if cid in c.BOUNDARY_RECIPES
            else "observability_probe"
        )
        atk_dm = Counter()
        norm_dm = Counter()
        atk_hc = Counter()
        atk_tz = Counter()
        for m in c_members:
            if m["scenario"] != cid:
                continue
            sid = m["sample_id"]
            b = c_bound[sid]
            f = b.get("features", {})
            nm = f.get("app.android_native_data.memory_layer.total_memory_gb")
            if nm is not None:
                env_native_mem[m["environment"]][round(float(nm), 4)] += 1
            dm = f.get("app.web_data.navigator_layer.device_memory")
            if m["identity"] == "EFFECTIVE_INTERVENTION":
                atk_dm[str(dm)] += 1
                atk_hc[str(cfg.get("profile", {}).get("hardwareConcurrency"))] += 1
                atk_tz[str(f.get("app.web_data.execution_layer.timezone_offset"))] += 1
            else:
                norm_dm[str(dm)] += 1
        recipe_stats.append(
            {
                "config_id": cid,
                "group": group,
                "short_id": cfg.get("id"),
                "name": cfg.get("name"),
                "expected_mutations": cfg.get("expectedMutations", []),
                "profile": cfg.get("profile", {}),
                "observed_attack_device_memory": dict(sorted(atk_dm.items())),
                "observed_normal_device_memory": dict(sorted(norm_dm.items())),
                "observed_attack_timezone_offset": dict(sorted(atk_tz.items())),
            }
        )
    return {
        "emulator_native_total_memory_gb": {
            env: dict(sorted((str(k), v) for k, v in cnt.items()))
            for env, cnt in sorted(env_native_mem.items())
        },
        "recipes": recipe_stats,
    }


def _audit_mtc_alarms_and_web_dm(ev: dict, models: dict) -> dict:
    m_rows, _, m_members, m_obs, _ = ev["mtc"]
    reg = c.load_registry()
    alarms = {}
    for fold_id in c.FOLD_IDS:
        m = models["APP_FULL"][fold_id]
        fold_alarms = []
        rule_counts = Counter()
        for mem in m_members:
            sid = mem["sample_id"]
            pred = c.predict_model(m, m_rows[sid]["raw"], sid, "APP_FULL")
            if pred["state"] == "T":
                for r in pred["triggered_rules"]:
                    rule_counts[r] += 1
                f = m_obs[sid]["features"]
                prof = reg[sid]["profile"]
                fold_alarms.append(
                    {
                        "sample_id": sid,
                        "split": mem["subset"],
                        "manufacturer": prof.get("manufacturer"),
                        "model": prof.get("model"),
                        "android_api": prof.get("android_api"),
                        "triggered_rules": pred["triggered_rules"],
                        "inner_height": f.get("app.web_data.screen_layer.inner_height"),
                        "device_memory": f.get("app.web_data.navigator_layer.device_memory"),
                        "total_memory_gb": f.get("app.android_native_data.memory_layer.total_memory_gb"),
                        "native_timezone_id": f.get(
                            "app.android_native_data.locale_timezone_layer.native_timezone_id"
                        ),
                        "web_timezone_offset": f.get("app.web_data.execution_layer.timezone_offset"),
                    }
                )
        alarms[fold_id] = {
            "total_alarms": len(fold_alarms),
            "by_split": dict(Counter(a["split"] for a in fold_alarms)),
            "by_rule": dict(sorted(rule_counts.items())),
            "records": fold_alarms,
        }

    # Check A_APP_WEB_ONLY device_memory <= 2.0:NEGATIVE rejection across 3 folds
    dm_rejections = {}
    for fold_id in c.FOLD_IDS:
        t = c.read_json(
            c.APP177_DIR / f"results/models/A_APP_WEB_ONLY__{fold_id}__SPARSE/training.json"
        )
        hits = [
            {
                "clause_id": x["clause_id"],
                "mtc_normal": x["mtc_normal"],
                "controlled_attack_T": x["controlled_attack"]["T"],
                "controlled_clean_T": x["controlled_clean"]["T"],
                "admitted": x["admitted"],
                "singleton_budget_reasons": x["singleton_budget_reasons"],
                "selection_reasons": x["selection_reasons"],
            }
            for x in t["candidate_statistics"]
            if "device_memory" in x["clause_id"]
        ]
        dm_rejections[fold_id] = hits

    return {"app_full_mtc_alarms": alarms, "web_only_device_memory_candidates": dm_rejections}


def _audit_frozen_deliverables(models: dict) -> dict:
    app_main = c.read_json(c.APP177_DIR / "results/summary/main.json")
    app_mtc = c.read_json(c.APP177_DIR / "results/summary/mtc.json")
    app_spec = [
        r
        for r in c.read_json(c.APP177_DIR / "results/summary/specialists.json")
        if r["scenario"] == "ALL" and r["phase"] == "ALL"
    ]
    app_p60 = c.read_json(c.APP177_DIR / "results/summary/paired60.json")
    app_tree_int = c.read_json(c.APP177_DIR / "results/summary/tree_input_integrity.json")

    tz_models_meta = c.read_json(c.TZ_DIR / "models.json")["models"]
    full_meta = {}
    for e in tz_models_meta:
        if e["model_id"] in c.FULL_MODEL_IDS:
            m = c.read_json(c.TZ_DIR / e["path"])
            tt = c.read_json(c.TZ_DIR / e["training_path"])
            full_meta[e["fold_id"]] = {
                "model_id": e["model_id"],
                "encoded_atom_count": len(tt["encoded_atoms"]),
                "rule_count": len(m["clauses"]),
                "clauses": [cl.id for cl in models["APP_FULL"][e["fold_id"]].clauses],
                "fit_elapsed_seconds": m.get("fit", {}).get("elapsed_seconds"),
            }

    mem = c.read_json(c.ROOT / "deliverables/memory_relation_validation_v1/summary.json")
    tz_loc = c.read_json(c.TZ_DIR / "LOCAL_EVALUATION.json")
    ce_checks = c.read_json(
        c.ROOT / "deliverables/cross_endpoint_constrained_extension_v1/results/candidate_checks.json"
    )
    sg15 = c.read_json(c.ROOT / "deliverables/screen_geometry_closeout_v1/v15_replay/SUMMARY.json")
    sg16 = c.read_json(c.ROOT / "deliverables/screen_geometry_closeout_v1/v16_evaluation/SUMMARY.json")
    ar = c.read_json(
        c.ROOT / "deliverables/app_resource_constrained_extension_v1/results/summary/SUMMARY.json"
    )

    return {
        "app177_main": app_main,
        "app177_mtc": app_mtc,
        "app177_specialists_totals": app_spec,
        "app177_paired60": app_p60,
        "app177_tree_input_integrity": app_tree_int,
        "full_model_metadata": full_meta,
        "memory_relation_validation": {
            "controlled_attack": mem["historical"]["controlled/attack"]["conditions"],
            "controlled_normal": mem["historical"]["controlled/normal"]["conditions"],
            "mtc_discovery": mem["historical"]["mtc/discovery"]["conditions"],
            "mtc_development": mem["historical"]["mtc/development"]["conditions"],
            "mtc_reserved": mem["historical"]["mtc/reserved_validation"]["conditions"],
            "new_batch_observable_changes": mem["new_batch"]["observable_changes"]["conditions"],
            "new_batch_normal_phases": mem["new_batch"]["normal_phases"]["conditions"],
            "new_batch_no_observable_effect": mem["new_batch"]["no_observable_effect"]["conditions"],
        },
        "timezone_local_evaluation": {
            "confirmed_normal": tz_loc["confirmed_normal"],
            "normal_system_change": tz_loc["normal_system_change"],
            "web_only_observable_changes": tz_loc["web_only_observable_changes"],
        },
        "cross_endpoint_candidate_checks": [
            {
                "base_model_id": x["base_model_id"],
                "set_id": x["set_id"],
                "feasible": x["feasible"],
                "reasons": x["reasons"],
                "macro": x["macro"]["value"],
                "mtc_discovery": x["normals"]["mtc_discovery"],
                "pilot18": x["normals"]["pilot18"],
                "b2b42": x["normals"]["b2b42"],
                "families": {k: {"n": v["n"], "T": v["T"]} for k, v in x["families"].items()},
            }
            for x in ce_checks
        ],
        "screen_geometry_v15": {
            "confirmed_normal": sg15["confirmed_normal"],
            "observable_intervention": sg15["observable_intervention"],
        },
        "screen_geometry_v16": {
            "all": sg16["all"],
            "geometry_unavailability": sg16["geometry_unavailability"],
        },
        "app_resource_extension_excluded_by_default": {
            "policy_note": "EXCLUDED_FROM_REBUTTAL_BY_DEFAULT (not in 1,509 release or SOURCE_AUDIT.md)",
            "records": ar["records"],
            "selection_records": ar["selection_records"],
            "selections": ar["selections"],
        },
    }


def _build_summary_rows(metrics: dict) -> list[dict]:
    rows = []
    p = metrics["parity"]
    rows.append(
        {
            "section": "parity",
            "item": f"tzdb_{p['tzdb']['actual_version']}_vs_frozen_{p['tzdb']['frozen_pinned_version']}",
            "metric": "mismatches/total_checked",
            "value": f"{p['mismatch_count']}/{p['total_checked']}",
            "note": "passed" if p["passed"] else "FAILED",
        }
    )
    mtc = metrics["mtc_cohorts"]
    for key in ("paired_244_1028", "primary_891", "reserve_app_only_177_654", "reserve_partial_11"):
        st = mtc[key]
        rows.append(
            {
                "section": "mtc_cohort",
                "item": key,
                "metric": "N/brands/models/apis",
                "value": f"{st['N']}/{st['unique_brands']}/{st['unique_models']}/{st['unique_android_apis']}",
                "note": f"API {st['android_api_min']}..{st['android_api_max']}",
            }
        )
    dj = mtc["primary_891_disjointness"]
    rows.append(
        {
            "section": "disjointness",
            "item": "dev_vs_disc",
            "metric": "model_overlap/dev_models",
            "value": f"{dj['dev_vs_disc_model_overlap']}/{dj['dev_vs_disc_model_total']}",
            "note": f"group_overlap={dj['dev_vs_disc_group_overlap']}",
        }
    )
    rows.append(
        {
            "section": "disjointness",
            "item": "res_vs_disc",
            "metric": "model_overlap/res_models",
            "value": f"{dj['res_vs_disc_model_overlap']}/{dj['res_vs_disc_model_total']}",
            "note": f"group_overlap={dj['res_vs_disc_group_overlap']}",
        }
    )
    for fid, info in metrics["alarms_and_candidates"]["app_full_mtc_alarms"].items():
        rows.append(
            {
                "section": "app_full_mtc_alarms",
                "item": fid,
                "metric": "total_alarms",
                "value": str(info["total_alarms"]),
                "note": str(info["by_rule"]),
            }
        )
    return rows


def _render_report(metrics: dict) -> str:
    p = metrics["parity"]
    mtc = metrics["mtc_cohorts"]
    p244 = mtc["paired_244_1028"]
    p891 = mtc["primary_891"]
    ao = mtc["reserve_app_only_177_654"]
    pt = mtc["reserve_partial_11"]
    dj = mtc["primary_891_disjointness"]
    lines = [
        "# E0: Archive Deep Audit & Unified Frozen Ledger",
        "",
        f"- Generated (UTC): `{metrics['generated_at']}`",
        f"- Repro command: `{REPRO_CMD}`",
        f"- Active tzdb: `{p['tzdb']['actual_version']}` (frozen pin: `{p['tzdb']['frozen_pinned_version']}`)",
        "",
        "## 1. Live-vs-Frozen Prediction Parity (tzdb Check)",
        "",
        f"- Checked `{p['total_checked']}` frozen RETENTION/FITTED predictions across 6 primary schemes.",
        f"- Mismatches (decision, state, triggered_rules): **`{p['mismatch_count']}/{p['total_checked']}`**.",
        "",
        "## 2. MTC Cohort Counts (Strictly Separating 1,028 vs 891)",
        "",
        "| Cohort | N | Brands (raw / casefold) | Models | Brand-Model | APIs (min–max) | Native mem `<=2 / <=4 / <=8 / >8` |",
        "| :--- | ---: | :---: | ---: | ---: | :---: | :---: |",
    ]
    for label, st in (
        ("paired_244 (all)", p244),
        ("primary_891", p891),
        ("reserve_app_only_177", ao),
        ("reserve_partial", pt),
    ):
        nb = st["native_total_memory_gb_buckets"]
        lines.append(
            f"| {label} | {st['N']} | {st['unique_brands']} / {st['unique_brands_casefold']} | "
            f"{st['unique_models']} | {st['unique_brand_model_pairs']} | "
            f"{st['unique_android_apis']} ({st['android_api_min']}–{st['android_api_max']}) | "
            f"{nb['<=2']} / {nb['<=4']} / {nb['<=8']} / {nb['>8']} |"
        )
    lines += [
        "",
        f"- **891 web `device_memory`**: `{p891['web_device_memory_counts']}`",
        f"- **1,028 web `device_memory`**: `{p244['web_device_memory_counts']}`",
        f"- **Disjointness**: dev vs disc model overlap `{dj['dev_vs_disc_model_overlap']}/{dj['dev_vs_disc_model_total']}` "
        f"(group overlap `{dj['dev_vs_disc_group_overlap']}`); res vs disc model overlap "
        f"`{dj['res_vs_disc_model_overlap']}/{dj['res_vs_disc_model_total']}` "
        f"(group overlap `{dj['res_vs_disc_group_overlap']}`); dev vs res `{dj['dev_vs_res_model_overlap']}`.",
        f"- **reserve_app_only_177 novelty**: `{ao['unseen_models_vs_discovery_630']}` models "
        f"(`{ao['unseen_records_vs_discovery_630']}` records) unseen in discovery 630; "
        f"`{ao['unseen_models_vs_primary_891']}` models (`{ao['unseen_records_vs_primary_891']}` records) "
        f"unseen in all 891 primary; new brands vs 891: `{ao['unseen_brands_vs_primary_891']}`.",
        f"- **reserve_partial splits**: `{pt['split_counts']}`.",
        "",
        "## 3. APP_FULL Alarm Attribution on MTC 891",
        "",
    ]
    for fid, info in metrics["alarms_and_candidates"]["app_full_mtc_alarms"].items():
        lines.append(
            f"- `{fid}`: `{info['total_alarms']}` alarms; splits `{info['by_split']}`; rules `{info['by_rule']}`"
        )
    lines += [
        "",
        "## 4. Non-UTC+8 Timezone Records in MTC",
        "",
        f"- `paired_244` (1,028): `!= -480` = `{mtc['timezone_audit_paired_244']['non_minus480_count']}`, "
        f"`> -480` = `{mtc['timezone_audit_paired_244']['gt_minus480_count']}`.",
        f"- `primary_891`: `!= -480` = `{mtc['timezone_audit_primary_891']['non_minus480_count']}`, "
        f"`> -480` = `{mtc['timezone_audit_primary_891']['gt_minus480_count']}`.",
        "",
        "## 5. Web-only `device_memory` Candidate Rejection (3 folds)",
        "",
    ]
    for fid, hits in metrics["alarms_and_candidates"]["web_only_device_memory_candidates"].items():
        for h in hits:
            if h["clause_id"].endswith(":NEGATIVE"):
                mn = h["mtc_normal"]
                lines.append(
                    f"- `{fid}` `{h['clause_id']}`: MTC `T={mn['T']}/{mn['defined']}` (`U={mn['U']}`), "
                    f"reasons `{h['selection_reasons']}`"
                )
    lines += [
        "",
        "## 6. Tool Preset Mapping (`w6-tool-*`)",
        "",
    ]
    for r in metrics["recipes"]["recipes"]:
        if r["group"] == "tool_preset":
            lines.append(
                f"- `{r['config_id']}` -> `{r['short_id']}` ({r['name']}), "
                f"attack `device_memory` = `{r['observed_attack_device_memory']}`, "
                f"profile `deviceMemory` = `{r['profile'].get('deviceMemory')}`, "
                f"`hardwareConcurrency` = `{r['profile'].get('hardwareConcurrency')}`"
            )
    lines.append("")
    lines.append("See `metrics.json` for full frozen deliverable ledger and per-record tables.")
    return "\n".join(lines) + "\n"


def main() -> None:
    ev = c.load_all_evaluation()
    models = c.load_ablation_models()
    metrics = {
        "experiment": "E0_archive_audit",
        "generated_at": c.stamp(),
        "repro_command": REPRO_CMD,
        "parity": _verify_tzdb_parity(ev, models),
        "mtc_cohorts": _audit_mtc_cohorts(),
        "recipes": _audit_recipes(ev),
        "alarms_and_candidates": _audit_mtc_alarms_and_web_dm(ev, models),
        "frozen_deliverables": _audit_frozen_deliverables(models),
    }
    if not metrics["parity"]["passed"]:
        raise SystemExit(f"PARITY_FAILED: {metrics['parity']['mismatch_count']} mismatches")
    c.write_json(OUT_DIR / "metrics.json", metrics)
    c.write_csv(OUT_DIR / "summary.csv", _build_summary_rows(metrics))
    c.write_text(OUT_DIR / "REPORT.md", _render_report(metrics))
    print(f"E0 complete: checked={metrics['parity']['total_checked']} mismatches=0")


if __name__ == "__main__":
    main()
