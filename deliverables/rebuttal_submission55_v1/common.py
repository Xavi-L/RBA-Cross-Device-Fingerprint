"""Shared read-only helpers for Submission 55 offline rebuttal experiments.

Never modifies or writes to any frozen deliverable or archive directory.
Explicitly handles host IANA tzdb versions newer than the Oct 2026 pinned 2026c
without altering frozen code or fabricating version strings.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from copy import deepcopy
from datetime import datetime, timezone
import csv
import gzip
import importlib.util
import json
import os
from pathlib import Path
import sys

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from hybridguard_agent.research import app177_ablation as engine
from hybridguard_agent.research import mtc_relation_candidates as prior_cand
from hybridguard_agent.research import mtc_relation_sources as source
from hybridguard_agent.research import mtc_reselection_candidates as base_cand
from hybridguard_agent.research import mtc_resource_relations as memory_rel
from hybridguard_agent.research import mtc_screen_relations as screen_rel
from hybridguard_agent.research import mtc_timezone_candidates as tz_cand
from hybridguard_agent.research import mtc_timezone_relation as tz_rel
from hybridguard_agent.research import mtc_timezone_selection as full_engine
from hybridguard_agent.research import timezone_relation_sources as tz_sources
from hybridguard_agent.research.rule_learning.contracts import cell
from hybridguard_agent.research.rule_learning_v2.relations import (
    fixed_offset,
    timezone_difference,
)

APP177_DIR = ROOT / "deliverables/app177_core_ablation_v1"
TZ_DIR = ROOT / "deliverables/timezone_relation_validation_v1"
MTC_SNAPSHOT = ROOT / "hybridguard_agent/artifacts/mtc_paired244_v2_20260922_final"
MTC_REGISTRY = ROOT / "hybridguard_agent/artifacts/mtc_p2_frozen_20260922/sample_registry.jsonl"
RESELECTION_SETTINGS = ROOT / "deliverables/mtc_constrained_reselection_v1/SETTINGS.json"

FULL_MODEL_IDS = (
    "mtc-rel-tz-6e10284c39b1b601ab406240",
    "mtc-rel-tz-9c5fa0e310ba10a00e520b1c",
    "mtc-rel-tz-4ae67bb9da899cc419dd525f",
)
FOLD_IDS = (
    "WEBGL1-LOEO-v1-01",
    "WEBGL1-LOEO-v1-02",
    "WEBGL1-LOEO-v1-03",
)
STATES = ("T", "F", "U", "FAILED", "EMPTY_MODEL")
PRIMARY_SCHEMES = (
    "APP_FULL",
    "A_NO_MTC_CAP",
    "A_APP_WEB_ONLY",
    "A_NO_MEMORY_REL",
    "A_NO_TIMEZONE_REL",
    "APP_TREE",
)
TOOL_RECIPES = (
    "w6-tool-054-legacy-default-v1",
    "w6-tool-055-legacy-default-v1",
    "w6-tool-056-legacy-default-v1",
    "w6-tool-058-legacy-default-v1",
)
BOUNDARY_RECIPES = (
    "w9-rule-boundary-cdp-ua-only-v1",
    "w9-rule-boundary-cdp-platform-only-v1",
    "w9-rule-boundary-cdp-ua-platform-desktop-v1",
    "w9-stealth-boundary-languages-only-v1",
    "w9-stealth-boundary-plugins-mime-v1",
    "w10-cdp-emulation-timezone-only-v1",
    "w9-rule-boundary-cdp-resource-pair-v1",
    "w10-cdp-emulation-screen-metrics-only-v1",
)
OBSERVABILITY_PROBE_RECIPES = (
    "w9-rule-boundary-cdp-webdriver-only-v1",
    "w9-stealth-boundary-webgl-pair-v1",
)
ALL_14_RECIPES = TOOL_RECIPES + BOUNDARY_RECIPES + OBSERVABILITY_PROBE_RECIPES

_APP177_DATA = None
_APP177_TREE = None
_SETTINGS_CACHE = None
_FULL_MODELS_CACHE = None
_ABLATION_MODELS_CACHE = None
_EVAL_CACHE = None


def stamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def relpath(path: Path | str) -> str:
    p = Path(path).resolve()
    try:
        return str(p.relative_to(ROOT))
    except ValueError:
        return str(p)


def read_json(path: Path | str):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def read_jsonl(path: Path | str) -> list[dict]:
    p = Path(path)
    opener = gzip.open if p.suffix == ".gz" else open
    with opener(p, "rt", encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def write_json(path: Path | str, data) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2, allow_nan=False)
        fh.write("\n")


def write_csv(path: Path | str, rows: list[dict], fieldnames: list[str] | None = None) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    if fieldnames is None:
        fieldnames = list(rows[0].keys()) if rows else []
    with p.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow(r)


def write_text(path: Path | str, text: str) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def state_counts(states) -> dict:
    c = Counter(states)
    unknown = set(c) - set(STATES)
    if unknown:
        raise ValueError(f"UNKNOWN_STATES:{sorted(unknown)}")
    return {
        "N": sum(c.values()),
        **{s: c[s] for s in STATES},
        "defined": c["T"] + c["F"],
    }


def load_module(name: str, path: Path):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load {name} from {path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def app177_data():
    global _APP177_DATA
    if _APP177_DATA is None:
        _APP177_DATA = load_module("rebuttal_app177_data", APP177_DIR / "data.py")
    return _APP177_DATA


def app177_tree():
    global _APP177_TREE
    if _APP177_TREE is None:
        # tree.py does `from data import engine, state_cell`
        if "data" not in sys.modules:
            sys.modules["data"] = app177_data()
        _APP177_TREE = load_module("rebuttal_app177_tree", APP177_DIR / "tree.py")
    return _APP177_TREE


def tzdb_info() -> dict:
    directory = Path(os.environ.get("HYBRIDGUARD_TZDB_DIR", tz_rel.DEFAULT_TZDB))
    version_file = directory / "+VERSION"
    version = version_file.read_text(encoding="utf-8").strip() if version_file.exists() else "unknown"
    return {
        "directory_is_default": directory == Path(tz_rel.DEFAULT_TZDB),
        "actual_version": version,
        "frozen_pinned_version": tz_rel.TZDB_VERSION,
        "matches_frozen": version == tz_rel.TZDB_VERSION,
    }


def evaluate_timezone_relation(record: dict) -> dict:
    """Evaluate MTCREL timezone relation with truthful active tzdb version.

    Delegates verbatim to frozen tz_rel.evaluate when tzdb matches 2026c.
    When the host provides a newer tzdb (e.g. 2026f after OS update), runs the
    identical logic against that directory and records the actual tzdb_version.
    """
    info = tzdb_info()
    if info["matches_frozen"]:
        return tz_rel.evaluate(record)

    directory = Path(os.environ.get("HYBRIDGUARD_TZDB_DIR", tz_rel.DEFAULT_TZDB)).resolve()
    version = info["actual_version"]
    diagnostics = {
        "relation_version": tz_rel.VERSION,
        "tzdb_version": version,
        "frozen_tzdb_version": tz_rel.TZDB_VERSION,
        "fields": [],
        "date_basis": None,
        "expected_web_offset_min": None,
        "native_effective_offset_min": None,
        "native_raw_is_standard_only": True,
    }

    def result(state, reason, category):
        return {
            tz_rel.TIMEZONE_ID: {
                **cell(state, reason),
                "diagnostics": dict(diagnostics, availability_category=category),
            }
        }

    if not isinstance(record, dict):
        return result("FAILED", "TIMEZONE_SOURCE_NOT_AN_OBJECT", "binding_failure")
    binding = record.get("source_binding", {})
    if (
        record.get("status") != "OK"
        or binding.get("binding_valid") is not True
        or binding.get("same_app_record") is not True
        or not binding.get("app_session_id")
    ):
        return result("FAILED", "TIMEZONE_SAME_APP_RECORD_BINDING_REQUIRED", "binding_failure")
    for field in (*tz_rel.FIELDS, tz_rel.WEB_ZONE):
        diagnostics["fields"].append(
            {
                "field": field,
                "value": deepcopy(record.get("features", {}).get(field)),
                "value_present": field in record.get("features", {}),
                "source_status": record.get("field_status", {}).get(field),
                "source_quality": record.get("field_quality", {}).get(field),
            }
        )
    for field in (tz_rel.NATIVE_ZONE, tz_rel.WEB_OFFSET):
        if not tz_rel._observed(record, field):
            return result("U", "TIMEZONE_OPERAND_MISSING_OR_QUALITY:" + field, "missing_or_quality")
    native_id = record["features"][tz_rel.NATIVE_ZONE]
    web = record["features"][tz_rel.WEB_OFFSET]
    diagnostics.update(
        native_timezone_id=native_id,
        web_timezone_offset_min=web,
        web_timezone_id=record["features"].get(tz_rel.WEB_ZONE),
        native_standard_offset_min=record["features"].get(tz_rel.NATIVE_RAW),
    )
    if not isinstance(native_id, str) or not native_id or not tz_rel._minute(web):
        return result("U", "TIMEZONE_OPERAND_INVALID_TYPE_OR_VALUE", "invalid_type_or_value")
    fixed = fixed_offset(native_id)
    if fixed is not None:
        raw = record["features"].get(tz_rel.NATIVE_RAW)
        value = timezone_difference(native_id, raw, web) if tz_rel._observed(record, tz_rel.NATIVE_RAW) else None
        if value is None:
            return result("U", "TIMEZONE_FIXED_NATIVE_RAW_INCONSISTENT_OR_UNAVAILABLE", "quality_or_not_applicable")
        diagnostics.update(
            date_basis="existing_syntactically_fixed_zone_no_date_required",
            native_effective_offset_min=fixed,
            expected_web_offset_min=-fixed,
        )
        return result(
            "T" if value else "F",
            "TIMEZONE_CURRENT_OFFSETS_DIFFER" if value else "TIMEZONE_CURRENT_OFFSETS_MATCH",
            "observed_comparable",
        )
    tinfo = record.get("acquisition_time", {})
    diagnostics["date_basis"] = deepcopy(tinfo)
    if not isinstance(tinfo, dict) or tinfo.get("status") != "observed_device_interval":
        return result("U", "TIMEZONE_RELIABLE_DEVICE_DATE_INTERVAL_REQUIRED", "missing_or_invalid_date")
    if tinfo.get("session_id") != binding["app_session_id"]:
        return result("FAILED", "TIMEZONE_DATE_SESSION_BINDING_MISMATCH", "binding_failure")
    start, finish = tinfo.get("started_at_ms"), tinfo.get("finished_at_ms")
    if (
        not tz_rel._number(start)
        or not tz_rel._number(finish)
        or start != int(start)
        or finish != int(finish)
        or start < 0
        or finish < start
    ):
        return result("U", "TIMEZONE_INVALID_DEVICE_INTERVAL", "missing_or_invalid_date")
    try:
        zone, transitions, tail = tz_rel._load_zone(str(directory), native_id)
    except (OSError, ValueError):
        return result("U", "TIMEZONE_UNKNOWN_NATIVE_ZONE_IN_PINNED_DATABASE", "unknown_zone")
    try:
        expected_native = tz_rel._interval_offset(zone, transitions, tail, start / 1000, finish / 1000)
    except (ValueError, OverflowError, OSError):
        return result("U", "TIMEZONE_INVALID_DEVICE_INTERVAL", "missing_or_invalid_date")
    if expected_native is None:
        return result("U", "TIMEZONE_DEVICE_INTERVAL_CROSSES_OFFSET_CHANGE", "offset_transition")
    if not tz_rel._minute(expected_native):
        return result("U", "TIMEZONE_HISTORICAL_SUBMINUTE_OFFSET_NOT_COMPARABLE", "not_applicable")
    expected = -expected_native
    diagnostics.update(native_effective_offset_min=expected_native, expected_web_offset_min=expected)
    return result(
        "T" if web != expected else "F",
        "TIMEZONE_CURRENT_OFFSETS_DIFFER" if web != expected else "TIMEZONE_CURRENT_OFFSETS_MATCH",
        "observed_comparable",
    )


def _extend_with_active_tz(adapted: dict, bound: dict) -> dict:
    result = prior_cand.extend(adapted, bound)
    cells = evaluate_timezone_relation(bound)
    result["raw"].update(cells)
    for atom in tz_rel.registered_atoms():
        c = cells[atom.atom_id]
        result["candidate_inputs"][atom.atom_id] = {
            "field_refs": atom.provenance["field_refs"],
            "fields": [
                {
                    "field": f,
                    "value": deepcopy(bound.get("features", {}).get(f)),
                    "value_present": f in bound.get("features", {}),
                    "source_status": bound.get("field_status", {}).get(f),
                    "source_quality": bound.get("field_quality", {}).get(f),
                }
                for f in atom.provenance["field_refs"]
            ],
            "state": (
                "FAILED"
                if c["evaluation_status"] != "OK"
                else "U"
                if not c["available"]
                else "T"
                if c["value"]
                else "F"
            ),
            "reason": c["reason"],
            "available": c["available"],
            "evaluation_status": c["evaluation_status"],
            "diagnostics": deepcopy(c.get("diagnostics", {})),
            "source_binding": deepcopy(bound.get("source_binding", {})),
        }
    result.update(adapter_version=tz_cand.VERSION, base_relation_adapter_version=prior_cand.VERSION)
    return result


def adapt_controlled_row(prepared: dict, bound: dict) -> dict:
    sid = prepared.get("opaque_id")
    session = sid.removeprefix("webgl1fresh-") if isinstance(sid, str) and sid.startswith("webgl1fresh-") else None
    return _extend_with_active_tz(base_cand.adapt_controlled(prepared), prior_cand._match_source(bound, sid, session))


def adapt_mtc_row(observation: dict, bound: dict) -> dict:
    return _extend_with_active_tz(
        base_cand.adapt_mtc(observation),
        prior_cand._match_source(bound, observation.get("sample_id"), observation.get("app", {}).get("session_id")),
    )


def adapt_raw_row(raw: dict, session: str, ref: str, version: int, scheme: str = "APP_FULL", required=None) -> dict:
    """Adapt v14/v15/v16 raw payload using active tzdb for the timezone atom."""
    d = app177_data()
    if tzdb_info()["matches_frozen"]:
        return d.adapt_raw(raw, session, ref, version, scheme=scheme, required=required)

    names = list(d.base_names(scheme) if required is None else required)
    need_tz = tz_rel.TIMEZONE_ID in names
    non_tz = [n for n in names if n != tz_rel.TIMEZONE_ID]
    adapted = d.adapt_raw(raw, session, ref, version, scheme=scheme, required=non_tz)
    if need_tz:
        p = raw["canonical_received_payload"]
        cs = p["collection_status"]["fields"]
        m = p["collection_manifest"]
        versions = {
            14: "1.6.7-expanded-v2.2-webgl1",
            15: "1.6.8-expanded-v2.2-geometry",
            16: "1.6.9-expanded-v2.2-geometry",
        }
        refs = set(tz_rel.FIELDS) | {tz_rel.WEB_ZONE}
        f, st, q = {}, {}, {}
        field_issues = {}
        for spec in d.mapping_contract()["fields"]:
            key = spec["field"]
            if key not in refs:
                continue
            paths = (spec["source_logical_path"], spec["legacy_alias"])
            values = [d.at_path(p, x) for x in paths]
            present = [v for v in values if v is not d.MISSING]
            statuses = [cs[x] for x in paths if x in cs]
            if len(present) > 1 and not d.equal_value(*present):
                field_issues[key] = "VALUE_ALIAS_CONFLICT"
            if len(statuses) > 1:
                field_issues[key] = "DUPLICATE_STATUS_ALIAS"
            fs = p.get("field_session_ids", {})
            if not isinstance(fs, dict) or any(fs.get(x, session) != session for x in (key, *paths)):
                field_issues[key] = "FIELD_SESSION_MISMATCH"
            if present:
                f[key] = deepcopy(present[0])
            st[key] = statuses[0] if statuses else None
            q[key] = (
                d.quality_for(key, f.get(key), st[key])
                if isinstance(st[key], str) and st[key] in source.STATUSES
                else None
            )
        bound = source._result(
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
        bound["acquisition_time"] = tz_sources._time_evidence(p, session, ref)
        bad = [field_issues[x] for x in tz_rel.FIELDS if x in field_issues]
        if bad:
            measured = cell("FAILED", ";".join(bad))
        else:
            measured = evaluate_timezone_relation(bound)[tz_rel.TIMEZONE_ID]
        adapted["raw"][tz_rel.TIMEZONE_ID] = {
            k: deepcopy(measured[k]) for k in ("value", "available", "evaluation_status", "reason")
        }
        adapted["candidate_inputs"][tz_rel.TIMEZONE_ID] = {
            "field_refs": list(tz_rel.FIELDS),
            "state": d.state_cell(adapted["raw"][tz_rel.TIMEZONE_ID]),
            "reason": measured["reason"],
        }
    return adapted


def settings() -> dict:
    global _SETTINGS_CACHE
    if _SETTINGS_CACHE is None:
        _SETTINGS_CACHE = app177_data().settings()
    return _SETTINGS_CACHE


def load_full_models() -> dict:
    """Load the 3 frozen B_REL_TZ RETENTION models without failing on newer tzdb."""
    global _FULL_MODELS_CACHE
    if _FULL_MODELS_CACHE is not None:
        return _FULL_MODELS_CACHE
    s = settings()
    freeze = read_json(TZ_DIR / "MODELS_FROZEN.json")
    entries = read_json(TZ_DIR / "models.json")["models"]
    if tuple(freeze["new_model_ids"]) != FULL_MODEL_IDS or freeze["parameters"] != tz_cand.parameters():
        raise ValueError("FULL_FREEZE_CHANGED")
    out = {}
    for f, mid in zip(s["folds"], FULL_MODEL_IDS, strict=True):
        e = next(x for x in entries if x["model_id"] == mid)
        if e["stage"] != "RETENTION" or e["scheme"] != "B_REL_TZ":
            raise ValueError("FULL_STAGE_CHANGED")
        m = full_engine.RelationModel.from_dict(read_json(TZ_DIR / e["path"]))
        training = read_json(TZ_DIR / e["training_path"])
        if (
            m.binding["fold_id"] != f["fold_id"]
            or m.fit["train_ids"] != f["train_ids"]
            or m.fit["mtc_train_ids"] != s["mtc_normal_train_ids"]
            or m.encoder != read_json(TZ_DIR / "folds" / f["fold_id"] / "encoder.json")
            or json.loads(json.dumps([engine.asdict(a) for a in engine.frozen_atoms(m.encoder)]))
            != training["encoded_atoms"]
        ):
            raise ValueError("FULL_ENCODER_OR_TRAIN_OR_POOL_MISMATCH")
        out[f["fold_id"]] = m
    _FULL_MODELS_CACHE = out
    return out


def load_ablation_models() -> dict[str, dict]:
    """Load all frozen App177 RETENTION/FITTED models by scheme -> fold_id."""
    global _ABLATION_MODELS_CACHE
    if _ABLATION_MODELS_CACHE is not None:
        return _ABLATION_MODELS_CACHE
    res_dir = APP177_DIR / "results"
    entries = read_json(res_dir / "models.json")["models"]
    models: dict[str, dict] = {"APP_FULL": load_full_models()}
    for scheme in (*engine.SCHEMES, "APP_TREE"):
        stage = "FITTED" if scheme == "APP_TREE" else "RETENTION"
        models[scheme] = {}
        for e in entries:
            if e["scheme"] == scheme and e["stage"] == stage:
                p = res_dir / e["path"]
                models[scheme][e["fold_id"]] = (
                    read_json(p) if scheme == "APP_TREE" else engine.AppModel.from_dict(read_json(p))
                )
        if set(models[scheme]) != set(FOLD_IDS):
            raise ValueError(f"MISSING_FOLDS_FOR:{scheme}")
    _ABLATION_MODELS_CACHE = models
    return models


def predict_model(model, raw_cells: dict, sample_id: str, scheme: str) -> dict:
    if scheme == "APP_TREE":
        t = app177_tree()
        p = t.predict(model, sample_id, raw_cells)
        return {
            "decision": p["decision"],
            "state": p["state"],
            "probability": p.get("probability"),
            "triggered_rules": [],
            "rules": [],
            "missing_atoms": p.get("missing_atoms", []),
            "missing_path_dependencies": p.get("missing_path_dependencies", []),
            "failure_reason": p.get("failure_reason"),
            "atom_states": [],
        }
    impl = full_engine if scheme == "APP_FULL" else engine
    p = impl.predict_current(model, sample_id, raw_cells)
    return {
        "decision": p["decision"],
        "state": p.get("logical_state") or p["decision"],
        "rules": p["clause_explanations"],
        "triggered_rules": [r["clause_id"] for r in p["clause_explanations"] if r["state"] == "T"],
        "selected_atoms_available": p["selected_atoms_available"],
        "selected_atoms_expected": p["selected_atoms_expected"],
        "failure_reason": p["failure_reason"],
        "atom_states": [
            {"atom_id": r["atom_id"], "state": r["state"], "reason": r["reason"]}
            for r in p["atom_explanations"]
        ],
    }


def load_controlled(ids: list[str] | None = None):
    d = app177_data()
    s = settings()
    if ids is None:
        ids = [i for f in s["folds"] for i in f["outer_test_ids"]]
    path = ROOT / s["controlled_source"]
    meta = d.prior.controlled_metadata(path, ids)
    raw = d.prior.controlled_rows(path, ids, ids)
    bound = tz_sources.load_controlled_sources(ids, allowed_ids=ids)
    rows = {}
    members = []
    for sid in ids:
        try:
            rows[sid] = adapt_controlled_row(raw[sid], bound[sid])
        except Exception as exc:
            rows[sid] = d.failed(str(exc))
        m = meta[sid]
        members.append(
            dict(
                sample_id=sid,
                cohort="controlled",
                subset="heldout",
                identity="EFFECTIVE_INTERVENTION" if m["phase"] == "attack" else "NORMAL",
                scenario=m["config_id"],
                phase=m["phase"],
                environment=m["environment_group_id"],
                group_id=m["triplet_id"],
                raw_reference=bound[sid].get("source_binding", {}).get("raw_reference"),
                affected_endpoint="App",
                original_metadata=m,
            )
        )
    return rows, meta, members, bound


def load_registry() -> dict[str, dict]:
    return {r["sample_id"]: r for r in read_jsonl(MTC_REGISTRY)}


def load_mtc_primary(ids: list[str] | None = None):
    d = app177_data()
    s = settings()
    if ids is None:
        ids = [i for v in s["mtc_primary_ids"].values() for i in v]
    index = d.prior.registry(s)
    basis = d.prior.normal_evidence(s)
    obs, issues = d.selected_mtc(index, ids, ROOT / s["mtc_snapshot"])
    bound = tz_sources.load_mtc_sources(obs, index, ids, allowed_ids=ids)
    rows, members, meta = {}, [], {}
    for sid in ids:
        if not basis[sid]["supported"]:
            raise ValueError("NORMAL_BASIS_CHANGED")
        try:
            if sid in issues:
                raise ValueError(issues[sid])
            rows[sid] = adapt_mtc_row(obs[sid], bound[sid])
            rows[sid]["binding_status"] = bound[sid]["status"]
        except Exception as exc:
            rows[sid] = d.failed(str(exc))
        r = index[sid]
        meta[sid] = {"split": r["split"], "normal_basis": True, "group_id": r["group_id"]}
        members.append(
            dict(
                sample_id=sid,
                cohort="mtc",
                subset=r["split"],
                identity="NORMAL",
                scenario="routine_mtc",
                phase="observation",
                group_id=r["group_id"],
                raw_reference=bound[sid]["source_binding"].get("timezone_raw_reference"),
                affected_endpoint=None,
            )
        )
    return rows, meta, members, obs, bound


def load_mtc_view(view_name: str):
    """Load non-primary MTC view (app_only_177 or partial) using frozen P2 registry."""
    d = app177_data()
    index = load_registry()
    view_rows = read_jsonl(MTC_SNAPSHOT / f"{view_name}.jsonl")
    ids = [r["sample_id"] for r in view_rows]
    obs, issues = d.selected_mtc(index, ids, MTC_SNAPSHOT)
    bound = tz_sources.load_mtc_sources(obs, index, ids, allowed_ids=ids)
    rows = {}
    adapt_errors = {}
    for sid in ids:
        try:
            if sid in issues:
                raise ValueError(issues[sid])
            rows[sid] = adapt_mtc_row(obs[sid], bound[sid])
            rows[sid]["binding_status"] = bound[sid]["status"]
        except Exception as exc:
            adapt_errors[sid] = f"{type(exc).__name__}:{exc}"
            rows[sid] = d.failed(adapt_errors[sid])
    return ids, rows, obs, bound, index, issues, adapt_errors


def load_specialists():
    d = app177_data()
    out, members = {}, []
    mem_review = d.unique(d.read(TZ_DIR / "MEMORY_NORMAL_REVIEW.json")["records"])
    mem_effect = {
        r["active_sample_id"]: r
        for r in d.read(ROOT / "deliverables/memory_relation_validation_v1/summary.json")["new_batch"]["triplets"]
    }
    tz_effect = {sid: t for t in d.read(TZ_DIR / "LOCAL_EVALUATION.json")["trios"] for sid in t["sample_ids"]}
    sc_effect = {
        sid: t
        for t in d.read(ROOT / "deliverables/screen_geometry_observation_v1/SUMMARY.json")["trios"]
        for sid in t["sample_ids"]
    }
    sources = [
        ("memory", "memory_relation_validation_v1/new_batch.jsonl.gz", 14),
        ("timezone", "timezone_relation_validation_v1/new_batch.jsonl.gz", 14),
        ("screen", "screen_geometry_closeout_v1/v15_replay/predictions.jsonl.gz", 15),
    ]
    raw_refs = {}
    for cohort, path, v in sources:
        rs = d.records(ROOT / "deliverables" / path)
        for rec in rs:
            r = rec["value"]
            sid = r["sample_id"]
            bind = r["source_binding"]
            ref = r.get("raw_reference", bind.get("raw_reference"))
            normal = mem_review[sid]["normal_basis"] if cohort == "memory" else r["normal_basis"]
            effect = mem_effect.get(sid, {}) if cohort == "memory" else (tz_effect if cohort == "timezone" else sc_effect)[sid]
            positive = (
                effect.get("effect_positive")
                if cohort == "memory"
                else effect.get("observable_intervention") and r["phase"] == "change"
            )
            identity = (
                "NORMAL"
                if normal.get("supported")
                else "EFFECTIVE_INTERVENTION"
                if positive
                else "NO_OBSERVABLE_EFFECT"
                if effect.get("effect") == "NO_OBSERVABLE_EFFECT"
                else "UNCONFIRMED"
            )
            scenario = (
                ("memory_" + str(r["target_gib"]) + "GiB")
                if cohort == "memory"
                else r["process_type"] + "_" + r.get("target_timezone", "screen")
            )
            m = dict(
                sample_id=sid,
                cohort=cohort,
                subset="historical_specialist",
                identity=identity,
                scenario=scenario,
                phase=r["phase"],
                environment=r["environment"],
                group_id=cohort + ":" + r["environment"] + ":" + r["step_id"].rsplit("-", 1)[0],
                raw_reference=ref,
                app_session_id=bind["app_session_id"],
                affected_endpoint="App",
                version=v,
            )
            try:
                raw_obj = d.raw_at(ref, bind["app_session_id"])
                out[sid] = adapt_raw_row(raw_obj, bind["app_session_id"], ref, v)
                raw_refs[sid] = (ref, bind["app_session_id"], v)
            except Exception as exc:
                out[sid] = d.failed(f"{type(exc).__name__}:{exc}")
            members.append(m)
    return out, members, raw_refs


def load_paired60():
    d = app177_data()
    rs = d.records(ROOT / "deliverables/cross_endpoint_constrained_extension_v1/results/members.jsonl")
    selected = [r for r in rs if r["value"]["cohort"] in ("pilot18", "b2b42")]
    out, members = {}, []
    for rec in selected:
        r = rec["value"]
        sid = r["sample_id"]
        sm = r["source_meta"]
        ref = sm["app_reference"]
        m = dict(
            sample_id=sid,
            cohort="paired60",
            subset=r["cohort"],
            identity=r["identity"],
            scenario=r["scenario"],
            phase=r["phase"],
            group_id=r["group_id"],
            raw_reference=ref,
            affected_endpoint=(
                "App"
                if (r.get("family") or "").startswith("App_")
                else "Browser"
                if (r.get("family") or "").startswith("Browser_")
                else "normal_setting"
            ),
            family=r.get("family"),
            version=16,
        )
        try:
            raw_obj = d.raw_at(ref)
            m["app_session_id"] = raw_obj["session_id"]
            out[sid] = adapt_raw_row(raw_obj, raw_obj["session_id"], ref, 16)
        except Exception as exc:
            out[sid] = d.failed(f"{type(exc).__name__}:{exc}")
        members.append(m)
    return out, members


def load_all_evaluation():
    global _EVAL_CACHE
    if _EVAL_CACHE is not None:
        return _EVAL_CACHE
    c_rows, c_meta, c_members, c_bound = load_controlled()
    m_rows, m_meta, m_members, m_obs, m_bound = load_mtc_primary()
    s_rows, s_members, s_refs = load_specialists()
    p_rows, p_members = load_paired60()
    rows = {}
    for part in (c_rows, m_rows, s_rows, p_rows):
        rows.update(part)
    members = c_members + m_members + s_members + p_members
    _EVAL_CACHE = {
        "rows": rows,
        "members": members,
        "controlled": (c_rows, c_meta, c_members, c_bound),
        "mtc": (m_rows, m_meta, m_members, m_obs, m_bound),
        "specialists": (s_rows, s_members, s_refs),
        "paired60": (p_rows, p_members),
    }
    return _EVAL_CACHE
