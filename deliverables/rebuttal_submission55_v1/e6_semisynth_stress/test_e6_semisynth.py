"""Unit tests for E6 semi-synthetic counterfactual stress test outputs."""
from __future__ import annotations

import json
from pathlib import Path
import unittest

OUT_DIR = Path(__file__).resolve().parent


class TestE6Semisynth(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.metrics = json.loads((OUT_DIR / "metrics.json").read_text(encoding="utf-8"))
        cls.report = (OUT_DIR / "REPORT.md").read_text(encoding="utf-8")

    def test_disclaimer_present(self) -> None:
        self.assertIn("semi-synthetic", self.metrics["disclaimer"].lower())
        self.assertIn("semi-synthetic", self.report.lower())

    def test_memory_evaluable_and_boundaries(self) -> None:
        m891 = self.metrics["memory"]["all_primary_891"]
        self.assertEqual(m891["evaluable_records"], 826)
        self.assertEqual(m891["unperturbed_baseline_alarms"]["R_REL"], 0)
        self.assertEqual(m891["unperturbed_baseline_alarms"]["W_gt_8"], 0)
        self.assertEqual(m891["all_upward_spoofs"]["hits"]["R_REL"], m891["all_upward_spoofs"]["positive_pairs"])
        self.assertEqual(m891["within_spec_upward_spoofs_W_le_8"]["hits"]["W_gt_8"], 0)
        self.assertGreater(m891["within_spec_upward_spoofs_W_le_8"]["hits"]["R_REL"], 0)

    def test_timezone_boundaries(self) -> None:
        t891 = self.metrics["timezone"]["all_primary_891"]
        self.assertEqual(t891["unperturbed_baseline_alarms"]["R_TZ"], 0)
        self.assertEqual(t891["web_only_spoof"]["hits"]["R_TZ"], t891["web_only_spoof"]["positive_pairs"])
        self.assertEqual(t891["sync_legit_shift_delta"]["alarms"]["R_TZ"], 0)
        self.assertEqual(t891["sync_legit_shift_iana_city"]["alarms"]["R_TZ"], 0)
        self.assertGreater(t891["sync_legit_shift_delta"]["alarms"]["web_off_gt_minus480"], 0)

    def test_no_local_paths(self) -> None:
        self.assertNotIn("/Users/", self.report)
        self.assertNotIn("/Users/", (OUT_DIR / "metrics.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
