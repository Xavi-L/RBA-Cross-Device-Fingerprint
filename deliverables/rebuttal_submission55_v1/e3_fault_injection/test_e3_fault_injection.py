"""Unit tests for E3 fault injection outputs."""
from __future__ import annotations

import json
from pathlib import Path
import unittest

OUT_DIR = Path(__file__).resolve().parent


class TestE3FaultInjection(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.metrics = json.loads((OUT_DIR / "metrics.json").read_text(encoding="utf-8"))
        cls.report = (OUT_DIR / "REPORT.md").read_text(encoding="utf-8")

    def test_baseline_matches_main_table(self) -> None:
        base = self.metrics["scenarios"]["baseline"]["summary"]
        self.assertEqual(base["ctrl_attack"]["APP_FULL"]["T"], 105)
        self.assertEqual(base["ctrl_attack"]["APP_FULL"]["F"], 21)
        self.assertEqual(base["ctrl_normal"]["APP_FULL"]["T"], 0)
        self.assertEqual(base["ctrl_normal"]["APP_FULL"]["F"], 252)
        self.assertEqual(base["mem_eff_f01"]["APP_FULL"]["T"], 18)
        self.assertEqual(base["tz_eff_f01"]["APP_FULL"]["T"], 6)
        self.assertEqual(base["tz_norm_f01"]["APP_FULL"]["T"], 0)

    def test_dst_crossing_produces_U(self) -> None:
        chk = self.metrics["dst_reason_check"]
        self.assertFalse(chk["available"])
        self.assertEqual(chk["evaluation_status"], "OK")
        self.assertIn("CROSSES_OFFSET_CHANGE", chk["reason"])
        dst_norm = self.metrics["scenarios"]["dst_transition_crossing"]["summary"]["ctrl_normal"]["APP_FULL"]
        self.assertEqual(dst_norm["U"], 252)

    def test_unselected_drop_zero_degradation(self) -> None:
        rd = self.metrics["raw_mtc_unselected_drop"]
        self.assertGreaterEqual(rd["removed_unselected_keys"], 150)
        self.assertEqual(rd["state_diffs_vs_baseline"], 0)
        for sc in ("drop_unselected_atoms_to_U", "drop_unselected_atoms_to_FAILED"):
            for key, st in self.metrics["scenarios"][sc]["summary"].items():
                self.assertEqual(st["changed_from_baseline_full"], 0, f"{sc}/{key}")

    def test_binding_failure_produces_FAILED(self) -> None:
        bf = self.metrics["scenarios"]["binding_session_mismatch"]["summary"]
        self.assertEqual(bf["ctrl_attack"]["APP_FULL"]["FAILED"], 126)
        self.assertEqual(bf["ctrl_normal"]["APP_FULL"]["FAILED"], 252)

    def test_no_local_paths(self) -> None:
        self.assertNotIn("/Users/", self.report)
        self.assertNotIn("/Users/", (OUT_DIR / "metrics.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
