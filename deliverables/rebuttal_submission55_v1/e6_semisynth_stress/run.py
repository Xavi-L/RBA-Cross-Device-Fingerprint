"""E6: Semi-synthetic counterfactual stress test on real-device MTC baselines.

IMPORTANT DISCLAIMER:
This is a *semi-synthetic counterfactual stress test on real-device baselines*.
It perturbs Web-side (or synchronized Native+Web) fields offline to quantify
structural decision-boundary differences on heterogeneous real-device hardware
and timezone distributions. It does NOT represent end-to-end real-device attacks.

Strictly read-only on all frozen deliverables and archives.
"""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

sys.dont_write_bytecode = True

OUT_DIR = Path(__file__).resolve().parent
PARENT = OUT_DIR.parent
if str(PARENT) not in sys.path:
    sys.path.insert(0, str(PARENT))

import common as c  # noqa: E402
from hybridguard_agent.research import mtc_resource_relations as mem_rel  # noqa: E402
from hybridguard_agent.research import mtc_timezone_relation as tz_rel  # noqa: E402

REPRO_CMD = (
    "deliverables/cross_endpoint_four_view_comparison_v1/.runtime/bin/python -B "
    "deliverables/rebuttal_submission55_v1/e6_semisynth_stress/run.py"
)

DISCLAIMER = (
    "Semi-synthetic counterfactual stress test on real-device MTC baselines. "
    "Quantifies structural boundary differences across heterogeneous real-device "
    "RAM and timezone distributions; does NOT replace end-to-end real-device attacks."
)

F_DEV_MEM = mem_rel.WEB_MEMORY
F_NAT_MEM = mem_rel.NATIVE_MEMORY
F_NAT_TZ = tz_rel.NATIVE_ZONE
F_NAT_RAW = tz_rel.NATIVE_RAW
F_WEB_OFF = tz_rel.WEB_OFFSET

MEM_TARGETS = (2.0, 4.0, 8.0, 16.0)
TZ_DELTAS = (-480, -120, -60, 60, 120, 480)
# Realistic city travel targets for synchronized legitimate shifts (evaluated at actual acquisition_time)
SYNC_CITIES = ("Asia/Phnom_Penh", "Asia/Tokyo", "Europe/London", "America/New_York", "UTC")


def _fmt_gmt(east_min: int) -> str | None:
    """Format an exact integer-hour UTC offset as GMT+HH:MM / GMT-HH:MM (within [-12h, +14h])."""
    if east_min % 60 != 0:
        return None
    h = east_min // 60
    if h < -12 or h > 14:
        return None
    if h == 0:
        return "GMT+00:00"
    sign = "+" if h > 0 else "-"
    return f"GMT{sign}{abs(h):02d}:00"


def _eval_memory_subset(sids: list[str], m_bound: dict) -> dict:
    valid = []
    for sid in sids:
        b = m_bound[sid]
        res = mem_rel.evaluate(b)[mem_rel.MEMORY_ID]
        if res["available"] and res["evaluation_status"] == "OK":
            valid.append((sid, b, res))

    # Baseline FP on unperturbed real-device records
    base_fp = Counter()
    for _, b, res in valid:
        w = float(b["features"][F_DEV_MEM])
        if res["value"] is True:
            base_fp["R_REL"] += 1
        if w > 8.0:
            base_fp["W_gt_8"] += 1
        if w > 4.0:
            base_fp["W_gt_4"] += 1
        if w > 2.0:
            base_fp["W_gt_2"] += 1

    # Upward spoof counterfactuals: W_new > upper_power2(N)
    by_target = {}
    all_pos = 0
    all_hits = Counter()
    stealth_pos = 0  # W_new <= 8 (within W3C cap)
    stealth_hits = Counter()

    for w_new in MEM_TARGETS:
        pos = 0
        hits = Counter()
        for _, b, _ in valid:
            n_gib = float(b["features"][F_NAT_MEM])
            env = mem_rel.power_two_upper_envelope(n_gib)
            if w_new <= env:
                continue
            pos += 1
            b2 = deepcopy(b)
            b2["features"][F_DEV_MEM] = w_new
            r_rel = mem_rel.evaluate(b2)[mem_rel.MEMORY_ID]
            if r_rel["available"] and r_rel["value"] is True:
                hits["R_REL"] += 1
            if w_new > 8.0:
                hits["W_gt_8"] += 1
            if w_new > 4.0:
                hits["W_gt_4"] += 1
            if w_new > 2.0:
                hits["W_gt_2"] += 1
        by_target[str(int(w_new))] = {
            "W_new_gib": w_new,
            "positive_pairs": pos,
            "hits": {k: hits[k] for k in ("R_REL", "W_gt_8", "W_gt_4", "W_gt_2")},
        }
        all_pos += pos
        all_hits.update(hits)
        if w_new <= 8.0:
            stealth_pos += pos
            stealth_hits.update(hits)

    return {
        "total_records": len(sids),
        "evaluable_records": len(valid),
        "unperturbed_baseline_alarms": {k: base_fp[k] for k in ("R_REL", "W_gt_8", "W_gt_4", "W_gt_2")},
        "all_upward_spoofs": {
            "positive_pairs": all_pos,
            "hits": {k: all_hits[k] for k in ("R_REL", "W_gt_8", "W_gt_4", "W_gt_2")},
        },
        "within_spec_upward_spoofs_W_le_8": {
            "positive_pairs": stealth_pos,
            "hits": {k: stealth_hits[k] for k in ("R_REL", "W_gt_8", "W_gt_4", "W_gt_2")},
        },
        "by_target": by_target,
    }


def _eval_timezone_subset(sids: list[str], m_bound: dict) -> dict:
    valid = []
    for sid in sids:
        b = m_bound[sid]
        res = c.evaluate_timezone_relation(b)[tz_rel.TIMEZONE_ID]
        if res["available"] and res["evaluation_status"] == "OK":
            valid.append((sid, b, res))

    base_fp = Counter()
    for _, b, res in valid:
        wo = int(b["features"][F_WEB_OFF])
        if res["value"] is True:
            base_fp["R_TZ"] += 1
        if wo > -480:
            base_fp["web_off_gt_minus480"] += 1

    # (a) Web-only offset shift (positive counterfactual spoof)
    web_only_by_delta = {}
    web_only_total = 0
    web_only_hits = Counter()
    for delta in TZ_DELTAS:
        n_pos = 0
        hits = Counter()
        for _, b, _ in valid:
            wo = int(b["features"][F_WEB_OFF])
            new_wo = wo + delta
            if new_wo < -840 or new_wo > 720:
                continue
            b2 = deepcopy(b)
            b2["features"][F_WEB_OFF] = new_wo
            res2 = c.evaluate_timezone_relation(b2)[tz_rel.TIMEZONE_ID]
            if not res2["available"] or res2["evaluation_status"] != "OK":
                continue
            n_pos += 1
            if res2["value"] is True:
                hits["R_TZ"] += 1
            if new_wo > -480:
                hits["web_off_gt_minus480"] += 1
        web_only_by_delta[str(delta)] = {
            "delta_min": delta,
            "positive_pairs": n_pos,
            "hits": {k: hits[k] for k in ("R_TZ", "web_off_gt_minus480")},
        }
        web_only_total += n_pos
        web_only_hits.update(hits)

    # (b) Synchronized legitimate shift by fixed delta (GMT±HH:MM)
    sync_delta_by_d = {}
    sync_delta_total = 0
    sync_delta_fp = Counter()
    for delta in TZ_DELTAS:
        n_neg = 0
        fp = Counter()
        for _, b, res in valid:
            wo = int(b["features"][F_WEB_OFF])
            new_wo = wo + delta
            new_east = -new_wo
            gmt = _fmt_gmt(new_east)
            if gmt is None:
                continue
            b2 = deepcopy(b)
            b2["features"][F_WEB_OFF] = new_wo
            b2["features"][F_NAT_TZ] = gmt
            b2["features"][F_NAT_RAW] = new_east
            b2["field_status"][F_NAT_TZ] = "observed"
            b2["field_quality"][F_NAT_TZ] = "observed_value"
            b2["field_status"][F_NAT_RAW] = "observed"
            b2["field_quality"][F_NAT_RAW] = "observed_value"
            res2 = c.evaluate_timezone_relation(b2)[tz_rel.TIMEZONE_ID]
            if not res2["available"] or res2["evaluation_status"] != "OK":
                continue
            n_neg += 1
            if res2["value"] is True:
                fp["R_TZ"] += 1
            if new_wo > -480:
                fp["web_off_gt_minus480"] += 1
        sync_delta_by_d[str(delta)] = {
            "delta_min": delta,
            "negative_pairs": n_neg,
            "alarms": {k: fp[k] for k in ("R_TZ", "web_off_gt_minus480")},
        }
        sync_delta_total += n_neg
        sync_delta_fp.update(fp)

    # (c) Synchronized legitimate shift across real IANA cities (at record acquisition_time)
    sync_city_by_c = {}
    sync_city_total = 0
    sync_city_fp = Counter()
    for city in SYNC_CITIES:
        zi = ZoneInfo(city)
        n_neg = 0
        fp = Counter()
        for _, b, _ in valid:
            tinfo = b.get("acquisition_time", {})
            if tinfo.get("status") != "observed_device_interval":
                continue
            mid_s = (tinfo["started_at_ms"] + tinfo["finished_at_ms"]) / 2000.0
            off = datetime.fromtimestamp(mid_s, tz=timezone.utc).astimezone(zi).utcoffset()
            if off is None:
                continue
            east_min = int(off.total_seconds() // 60)
            new_wo = -east_min
            b2 = deepcopy(b)
            b2["features"][F_NAT_TZ] = city
            b2["features"][F_NAT_RAW] = east_min
            b2["features"][F_WEB_OFF] = new_wo
            b2["field_status"][F_NAT_TZ] = "observed"
            b2["field_quality"][F_NAT_TZ] = "observed_value"
            b2["field_status"][F_NAT_RAW] = "observed"
            b2["field_quality"][F_NAT_RAW] = "observed_value"
            res2 = c.evaluate_timezone_relation(b2)[tz_rel.TIMEZONE_ID]
            if not res2["available"] or res2["evaluation_status"] != "OK":
                continue
            n_neg += 1
            if res2["value"] is True:
                fp["R_TZ"] += 1
            if new_wo > -480:
                fp["web_off_gt_minus480"] += 1
        sync_city_by_c[city] = {
            "city": city,
            "negative_pairs": n_neg,
            "alarms": {k: fp[k] for k in ("R_TZ", "web_off_gt_minus480")},
        }
        sync_city_total += n_neg
        sync_city_fp.update(fp)

    return {
        "total_records": len(sids),
        "evaluable_records": len(valid),
        "unperturbed_baseline_alarms": {k: base_fp[k] for k in ("R_TZ", "web_off_gt_minus480")},
        "web_only_spoof": {
            "positive_pairs": web_only_total,
            "hits": {k: web_only_hits[k] for k in ("R_TZ", "web_off_gt_minus480")},
            "by_delta": web_only_by_delta,
        },
        "sync_legit_shift_delta": {
            "negative_pairs": sync_delta_total,
            "alarms": {k: sync_delta_fp[k] for k in ("R_TZ", "web_off_gt_minus480")},
            "by_delta": sync_delta_by_d,
        },
        "sync_legit_shift_iana_city": {
            "negative_pairs": sync_city_total,
            "alarms": {k: sync_city_fp[k] for k in ("R_TZ", "web_off_gt_minus480")},
            "by_city": sync_city_by_c,
        },
    }


def main() -> None:
    ev = c.load_all_evaluation()
    _, _, m_members, _, m_bound = ev["mtc"]
    all_891 = [m["sample_id"] for m in m_members]
    dev_res_261 = [m["sample_id"] for m in m_members if m["subset"] in ("development", "reserved_validation")]

    subsets = {"dev_plus_reserved_261": dev_res_261, "all_primary_891": all_891}
    mem_out = {k: _eval_memory_subset(ids, m_bound) for k, ids in subsets.items()}
    tz_out = {k: _eval_timezone_subset(ids, m_bound) for k, ids in subsets.items()}

    csv_rows = []
    for k in subsets:
        mm = mem_out[k]
        csv_rows.append(
            {
                "subset": k,
                "task": "memory_all_upward",
                "evaluable": mm["evaluable_records"],
                "pairs": mm["all_upward_spoofs"]["positive_pairs"],
                "cross_layer": mm["all_upward_spoofs"]["hits"]["R_REL"],
                "baseline_1": mm["all_upward_spoofs"]["hits"]["W_gt_8"],
                "baseline_2": mm["all_upward_spoofs"]["hits"]["W_gt_4"],
                "baseline_3": mm["all_upward_spoofs"]["hits"]["W_gt_2"],
                "note": f"base_fp={mm['unperturbed_baseline_alarms']}",
            }
        )
        csv_rows.append(
            {
                "subset": k,
                "task": "memory_within_spec_le_8",
                "evaluable": mm["evaluable_records"],
                "pairs": mm["within_spec_upward_spoofs_W_le_8"]["positive_pairs"],
                "cross_layer": mm["within_spec_upward_spoofs_W_le_8"]["hits"]["R_REL"],
                "baseline_1": mm["within_spec_upward_spoofs_W_le_8"]["hits"]["W_gt_8"],
                "baseline_2": mm["within_spec_upward_spoofs_W_le_8"]["hits"]["W_gt_4"],
                "baseline_3": mm["within_spec_upward_spoofs_W_le_8"]["hits"]["W_gt_2"],
                "note": "W_new <= 8",
            }
        )
        tt = tz_out[k]
        csv_rows.append(
            {
                "subset": k,
                "task": "tz_web_only_spoof",
                "evaluable": tt["evaluable_records"],
                "pairs": tt["web_only_spoof"]["positive_pairs"],
                "cross_layer": tt["web_only_spoof"]["hits"]["R_TZ"],
                "baseline_1": tt["web_only_spoof"]["hits"]["web_off_gt_minus480"],
                "baseline_2": "",
                "baseline_3": "",
                "note": "positive=spoof",
            }
        )
        csv_rows.append(
            {
                "subset": k,
                "task": "tz_sync_legit_delta_FP",
                "evaluable": tt["evaluable_records"],
                "pairs": tt["sync_legit_shift_delta"]["negative_pairs"],
                "cross_layer": tt["sync_legit_shift_delta"]["alarms"]["R_TZ"],
                "baseline_1": tt["sync_legit_shift_delta"]["alarms"]["web_off_gt_minus480"],
                "baseline_2": "",
                "baseline_3": "",
                "note": "lower_is_better",
            }
        )

    lines = [
        "# E6: Semi-Synthetic Counterfactual Stress Test on Real-Device MTC Baselines",
        "",
        f"> **Disclaimer**: {DISCLAIMER}",
        "",
        f"- Generated (UTC): `{c.stamp()}`",
        f"- Repro command: `{REPRO_CMD}`",
        f"- Active tzdb: `{c.tzdb_info()['actual_version']}`",
        "",
        "## 1. Memory Upward Spoofing (`W_new in {2, 4, 8, 16}` GiB, positive iff `W_new > upper_power2(N)`)",
        "",
    ]
    for k in subsets:
        mm = mem_out[k]
        bfp = mm["unperturbed_baseline_alarms"]
        a = mm["all_upward_spoofs"]
        w8 = mm["within_spec_upward_spoofs_W_le_8"]
        lines += [
            f"### `{k}` (evaluable `{mm['evaluable_records']}/{mm['total_records']}`)",
            f"- Unperturbed baseline alarms (FP): `R_REL={bfp['R_REL']}`, `W>8={bfp['W_gt_8']}`, `W>4={bfp['W_gt_4']}`, `W>2={bfp['W_gt_2']}`",
            f"- All upward spoofs (`{a['positive_pairs']}` pairs): `R_REL={a['hits']['R_REL']}`, `W>8={a['hits']['W_gt_8']}`, `W>4={a['hits']['W_gt_4']}`, `W>2={a['hits']['W_gt_2']}`",
            f"- Within-spec (`W_new <= 8`, `{w8['positive_pairs']}` pairs): `R_REL={w8['hits']['R_REL']}`, `W>8={w8['hits']['W_gt_8']}`, `W>4={w8['hits']['W_gt_4']}`, `W>2={w8['hits']['W_gt_2']}`",
            "",
        ]
    lines += [
        "## 2. Timezone Spoofing vs Legitimate Synchronized Shift",
        "",
    ]
    for k in subsets:
        tt = tz_out[k]
        bfp = tt["unperturbed_baseline_alarms"]
        wo = tt["web_only_spoof"]
        sd = tt["sync_legit_shift_delta"]
        sc = tt["sync_legit_shift_iana_city"]
        lines += [
            f"### `{k}` (evaluable `{tt['evaluable_records']}/{tt['total_records']}`)",
            f"- Unperturbed baseline alarms (FP): `R_TZ={bfp['R_TZ']}`, `web_off>-480={bfp['web_off_gt_minus480']}`",
            f"- Web-only spoof (`±60/±120/±480` min, `{wo['positive_pairs']}` pairs): `R_TZ={wo['hits']['R_TZ']}`, `web_off>-480={wo['hits']['web_off_gt_minus480']}`",
            f"- Sync legit shift (fixed `GMT±HH:MM`, `{sd['negative_pairs']}` pairs, FP): `R_TZ={sd['alarms']['R_TZ']}`, `web_off>-480={sd['alarms']['web_off_gt_minus480']}`",
            f"- Sync legit shift (5 IANA cities, `{sc['negative_pairs']}` pairs, FP): `R_TZ={sc['alarms']['R_TZ']}`, `web_off>-480={sc['alarms']['web_off_gt_minus480']}`",
            "",
        ]

    metrics = {
        "experiment": "E6_semisynth_stress",
        "generated_at": c.stamp(),
        "repro_command": REPRO_CMD,
        "disclaimer": DISCLAIMER,
        "tzdb": c.tzdb_info(),
        "memory": mem_out,
        "timezone": tz_out,
    }
    c.write_json(OUT_DIR / "metrics.json", metrics)
    c.write_csv(OUT_DIR / "summary.csv", csv_rows)
    c.write_text(OUT_DIR / "REPORT.md", "\n".join(lines))
    print("E6 complete.")


if __name__ == "__main__":
    main()
