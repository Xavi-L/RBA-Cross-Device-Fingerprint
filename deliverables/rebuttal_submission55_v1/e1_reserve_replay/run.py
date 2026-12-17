"""E1: Frozen-model replay on reserve_app_only_177 (654) and reserve_partial (11).

Zero model refits, zero new collection, strictly read-only on frozen archives.
Mandatory disclosure: reserve_app_only_177 (654) was never used in B_REL_TZ /
App177 selection, training, or development evaluation, but was previously
replayed diagnostically on 2026-10-02 in deliverables/mtc_cap8_replay_v1 with
early unconstrained CAP8__WEBGL50 models.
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
    "deliverables/rebuttal_submission55_v1/e1_reserve_replay/run.py"
)

DISCLOSURE = (
    "reserve_app_only_177 (654) never entered B_REL_TZ / App177 selection, "
    "training, or development evaluation, and is documented in "
    "dataset_release/hybridguard_v1/SOURCE_AUDIT.md. However, it was previously "
    "evaluated in a diagnostic replay (deliverables/mtc_cap8_replay_v1, "
    "2026-10-02) using early unconstrained CAP8__WEBGL50 models, so it is "
    "reported as a frozen historical reserve replay rather than an untouched "
    "blind test set."
)


def _check_app_key_parity(ao_obs: dict) -> dict:
    paired_sample = c.read_jsonl(c.MTC_SNAPSHOT / "paired_244.jsonl")[0]
    paired_app_keys = {k for k in paired_sample["features"] if k.startswith("app.")}
    ao_key_diffs = 0
    for obs in ao_obs.values():
        keys = {k for k in obs["features"] if k.startswith("app.")}
        if keys != paired_app_keys:
            ao_key_diffs += 1
    return {
        "paired_244_app_key_count": len(paired_app_keys),
        "app_only_177_rows_with_key_diff": ao_key_diffs,
    }


def _eval_subset(
    ids: list[str],
    rows: dict,
    models: dict,
    schemes=c.PRIMARY_SCHEMES,
) -> dict:
    out = {}
    for scheme in schemes:
        out[scheme] = {}
        for fold_id in c.FOLD_IDS:
            m = models[scheme][fold_id]
            states = []
            rule_counts = Counter()
            tree_has_missing = 0
            tree_path_missing = 0
            for sid in ids:
                r = rows[sid]
                if r.get("status") == "FAILED" and "raw" not in r:
                    states.append("FAILED")
                    continue
                pred = c.predict_model(m, r.get("raw", {}), sid, scheme)
                states.append(pred["state"])
                for rule in pred.get("triggered_rules", []):
                    rule_counts[rule] += 1
                if scheme == "APP_TREE":
                    if pred.get("missing_atoms"):
                        tree_has_missing += 1
                    if pred.get("missing_path_dependencies"):
                        tree_path_missing += 1
            sc = c.state_counts(states)
            entry = {**sc, "triggered_rules": dict(sorted(rule_counts.items()))}
            if scheme == "APP_TREE":
                entry["has_missing_atoms"] = tree_has_missing
                entry["path_uses_missing_atom"] = tree_path_missing
            out[scheme][fold_id] = entry
    return out


def _app_full_alarm_records(ids: list[str], rows: dict, obs: dict, index: dict, models: dict) -> dict:
    alarms = {}
    for fold_id in c.FOLD_IDS:
        m = models["APP_FULL"][fold_id]
        recs = []
        rule_counts = Counter()
        for sid in ids:
            pred = c.predict_model(m, rows[sid].get("raw", {}), sid, "APP_FULL")
            if pred["state"] == "T":
                for r in pred["triggered_rules"]:
                    rule_counts[r] += 1
                f = obs[sid]["features"]
                prof = index[sid]["profile"]
                recs.append(
                    {
                        "sample_id": sid,
                        "split": index[sid].get("split"),
                        "manufacturer": prof.get("manufacturer"),
                        "model": prof.get("model"),
                        "android_api": prof.get("android_api"),
                        "triggered_rules": pred["triggered_rules"],
                        "inner_height": f.get("app.web_data.screen_layer.inner_height"),
                        "device_memory": f.get("app.web_data.navigator_layer.device_memory"),
                        "total_memory_gb": f.get("app.android_native_data.memory_layer.total_memory_gb"),
                        "mime_types_count": f.get("app.web_data.automation_surface_layer.mime_types_count"),
                        "native_timezone_id": f.get(
                            "app.android_native_data.locale_timezone_layer.native_timezone_id"
                        ),
                        "web_timezone_offset": f.get("app.web_data.execution_layer.timezone_offset"),
                    }
                )
        alarms[fold_id] = {
            "total_alarms": len(recs),
            "by_rule": dict(sorted(rule_counts.items())),
            "records": recs,
        }
    return alarms


def _partial_details(ids: list[str], rows: dict, obs: dict, index: dict, models: dict, issues: dict, adapt_errors: dict) -> list[dict]:
    details = []
    for sid in ids:
        raw_entry = obs.get(sid, {})
        qc = raw_entry.get("qc", {})
        rec = {
            "sample_id": sid,
            "split": index[sid].get("split"),
            "manufacturer": index[sid]["profile"].get("manufacturer"),
            "model": index[sid]["profile"].get("model"),
            "android_api": index[sid]["profile"].get("android_api"),
            "collector_version": raw_entry.get("app", {}).get("collector_version_code"),
            "layers_without_observed_fields": qc.get("layers_without_observed_fields", []),
            "load_issue": issues.get(sid),
            "adapt_error": adapt_errors.get(sid),
            "predictions": {},
        }
        for scheme in ("APP_FULL", "A_APP_WEB_ONLY", "APP_TREE"):
            rec["predictions"][scheme] = {}
            for fold_id in c.FOLD_IDS:
                r = rows[sid]
                if r.get("status") == "FAILED" and "raw" not in r:
                    rec["predictions"][scheme][fold_id] = {"state": "FAILED", "decision": "FAILED"}
                else:
                    p = c.predict_model(models[scheme][fold_id], r.get("raw", {}), sid, scheme)
                    rec["predictions"][scheme][fold_id] = {
                        "state": p["state"],
                        "decision": p["decision"],
                        "failure_reason": p.get("failure_reason"),
                        "missing_atoms_count": len(p.get("missing_atoms", [])) if scheme == "APP_TREE" else None,
                    }
        details.append(rec)
    return details


def _build_csv_rows(metrics: dict) -> list[dict]:
    rows = []
    for stratum in ("all_654", "unseen_vs_discovery_630", "unseen_vs_primary_891", "reserve_partial_11"):
        block = metrics["results"][stratum]
        for scheme in c.PRIMARY_SCHEMES:
            for fold_id in c.FOLD_IDS:
                st = block[scheme][fold_id]
                rows.append(
                    {
                        "stratum": stratum,
                        "scheme": scheme,
                        "fold_id": fold_id,
                        "N": st["N"],
                        "T": st["T"],
                        "F": st["F"],
                        "U": st["U"],
                        "FAILED": st["FAILED"],
                        "EMPTY_MODEL": st["EMPTY_MODEL"],
                        "defined": st["defined"],
                        "triggered_rules": str(st["triggered_rules"]),
                    }
                )
    return rows


def _fmt_fold_triple(block: dict, scheme: str) -> str:
    parts = []
    for fid in c.FOLD_IDS:
        st = block[scheme][fid]
        parts.append(f"{st['T']}/{st['defined']} (U={st['U']}, FAILED={st['FAILED']})")
    return " ; ".join(parts)


def _render_report(metrics: dict) -> str:
    inv = metrics["inventory"]
    res = metrics["results"]
    lines = [
        "# E1: Frozen-Model Replay on `reserve_app_only_177` (654) & `reserve_partial` (11)",
        "",
        f"- Generated (UTC): `{metrics['generated_at']}`",
        f"- Repro command: `{REPRO_CMD}`",
        f"- Active tzdb: `{metrics['tzdb']['actual_version']}` (frozen pin: `{metrics['tzdb']['frozen_pinned_version']}`)",
        f"- Refits: `0`",
        f"- **Disclosure**: {DISCLOSURE}",
        "",
        "## 1. Inventory & Key Parity",
        "",
        f"- `app_only_177`: `N={inv['app_only_177']['N']}`, brands=`{inv['app_only_177']['brands']}`, "
        f"models=`{inv['app_only_177']['models']}`, APIs=`{inv['app_only_177']['apis']}`, "
        f"collector versions=`{inv['app_only_177']['collector_versions']}`.",
        f"- App key parity vs `paired_244`: `{inv['key_parity']['paired_244_app_key_count']}` keys, "
        f"`{inv['key_parity']['app_only_177_rows_with_key_diff']}` rows with diff.",
        f"- Unseen vs `discovery 630`: `{inv['unseen_vs_discovery_630']['models']}` models, "
        f"`{inv['unseen_vs_discovery_630']['N']}` records.",
        f"- Unseen vs all `primary 891`: `{inv['unseen_vs_primary_891']['models']}` models, "
        f"`{inv['unseen_vs_primary_891']['N']}` records, new brands=`{inv['unseen_vs_primary_891']['new_brands']}`.",
        f"- `reserve_partial`: `N={inv['reserve_partial']['N']}`, splits=`{inv['reserve_partial']['splits']}`, "
        f"load_issues=`{inv['reserve_partial']['load_issue_count']}`, adapt_errors=`{inv['reserve_partial']['adapt_error_count']}`.",
        "",
        "## 2. Replay Results (fold 01 ; fold 02 ; fold 03 — `T/defined (U, FAILED)`)",
        "",
    ]
    for title, key in (
        ("All `reserve_app_only_177` (N=654)", "all_654"),
        (f"Unseen Models vs `discovery 630` (N={inv['unseen_vs_discovery_630']['N']})", "unseen_vs_discovery_630"),
        (f"Unseen Models vs all `primary 891` (N={inv['unseen_vs_primary_891']['N']})", "unseen_vs_primary_891"),
        ("`reserve_partial` (N=11)", "reserve_partial_11"),
    ):
        lines.append(f"### {title}")
        lines.append("")
        lines.append("| Scheme | Fold 01 ; Fold 02 ; Fold 03 |")
        lines.append("| :--- | :--- |")
        for scheme in c.PRIMARY_SCHEMES:
            lines.append(f"| `{scheme}` | {_fmt_fold_triple(res[key], scheme)} |")
        lines.append("")

    lines.append("## 3. `APP_FULL` Alarm Attribution on `reserve_app_only_177` (654)")
    lines.append("")
    for fid, info in metrics["app_full_alarms_654"].items():
        lines.append(f"- `{fid}`: `{info['total_alarms']}` alarms; by rule `{info['by_rule']}`")
    lines.append("")
    lines.append("## 4. `reserve_partial` (11) Per-Record Summary (`APP_FULL` vs `APP_TREE`)")
    lines.append("")
    for d in metrics["partial_details"]:
        af = [d["predictions"]["APP_FULL"][f]["state"] for f in c.FOLD_IDS]
        tr = [d["predictions"]["APP_TREE"][f]["state"] for f in c.FOLD_IDS]
        lines.append(
            f"- `{d['sample_id']}` ({d['split']}, missing={d['layers_without_observed_fields']}): "
            f"`APP_FULL={af}`, `APP_TREE={tr}`"
        )
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    models = c.load_ablation_models()
    ao_ids, ao_rows, ao_obs, _, index, ao_issues, ao_errors = c.load_mtc_view("app_only_177")
    pt_ids, pt_rows, pt_obs, _, _, pt_issues, pt_errors = c.load_mtc_view("partial")

    primary_reg = [r for r in index.values() if r["analysis_role"] == "primary_representative"]
    disc_models = {r["profile"]["model"] for r in primary_reg if r["split"] == "discovery"}
    prim_models = {r["profile"]["model"] for r in primary_reg}
    prim_brands = {r["profile"]["manufacturer"] for r in primary_reg}

    unseen_disc_ids = [sid for sid in ao_ids if index[sid]["profile"]["model"] not in disc_models]
    unseen_prim_ids = [sid for sid in ao_ids if index[sid]["profile"]["model"] not in prim_models]

    cap8_run = c.read_json(c.ROOT / "deliverables/mtc_cap8_replay_v1/RUN.json")

    inventory = {
        "app_only_177": {
            "N": len(ao_ids),
            "brands": len({index[s]["profile"]["manufacturer"] for s in ao_ids}),
            "models": len({index[s]["profile"]["model"] for s in ao_ids}),
            "apis": len({index[s]["profile"]["android_api"] for s in ao_ids}),
            "collector_versions": dict(
                sorted(Counter(str(ao_obs[s]["app"].get("collector_version_code")) for s in ao_ids).items())
            ),
            "load_issue_count": len(ao_issues),
            "adapt_error_count": len(ao_errors),
        },
        "key_parity": _check_app_key_parity(ao_obs),
        "unseen_vs_discovery_630": {
            "N": len(unseen_disc_ids),
            "models": len({index[s]["profile"]["model"] for s in unseen_disc_ids}),
        },
        "unseen_vs_primary_891": {
            "N": len(unseen_prim_ids),
            "models": len({index[s]["profile"]["model"] for s in unseen_prim_ids}),
            "new_brands": sorted({index[s]["profile"]["manufacturer"] for s in unseen_prim_ids} - prim_brands),
            "model_list": sorted({index[s]["profile"]["model"] for s in unseen_prim_ids}),
        },
        "reserve_partial": {
            "N": len(pt_ids),
            "splits": dict(sorted(Counter(index[s]["split"] for s in pt_ids).items())),
            "load_issue_count": len(pt_issues),
            "adapt_error_count": len(pt_errors),
        },
        "prior_diagnostic_replay_ref": {
            "path": "deliverables/mtc_cap8_replay_v1/RUN.json",
            "finished_at": cap8_run.get("finished_at"),
            "evaluation_role": cap8_run.get("evaluation_role"),
        },
    }

    results = {
        "all_654": _eval_subset(ao_ids, ao_rows, models),
        "unseen_vs_discovery_630": _eval_subset(unseen_disc_ids, ao_rows, models),
        "unseen_vs_primary_891": _eval_subset(unseen_prim_ids, ao_rows, models),
        "reserve_partial_11": _eval_subset(pt_ids, pt_rows, models),
    }

    metrics = {
        "experiment": "E1_reserve_replay",
        "generated_at": c.stamp(),
        "repro_command": REPRO_CMD,
        "tzdb": c.tzdb_info(),
        "disclosure": DISCLOSURE,
        "inventory": inventory,
        "results": results,
        "app_full_alarms_654": _app_full_alarm_records(ao_ids, ao_rows, ao_obs, index, models),
        "partial_details": _partial_details(pt_ids, pt_rows, pt_obs, index, models, pt_issues, pt_errors),
    }
    c.write_json(OUT_DIR / "metrics.json", metrics)
    c.write_csv(OUT_DIR / "summary.csv", _build_csv_rows(metrics))
    c.write_text(OUT_DIR / "REPORT.md", _render_report(metrics))
    print(
        "E1 complete:",
        f"ao={len(ao_ids)} unseen_disc={len(unseen_disc_ids)} unseen_prim={len(unseen_prim_ids)} partial={len(pt_ids)}",
    )


if __name__ == "__main__":
    main()
