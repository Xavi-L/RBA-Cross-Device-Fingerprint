"""Unit tests for E2 leave-out generalization outputs."""
from __future__ import annotations

import json
from pathlib import Path
import unittest

OUT_DIR = Path(__file__).resolve().parent


class TestE2LeaveOut(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.metrics = json.loads((OUT_DIR / "metrics.json").read_text(encoding="utf-8"))
        cls.report = (OUT_DIR / "REPORT.md").read_text(encoding="utf-8")

    def test_selector_parity_with_frozen_full(self) -> None:
        self.assertTrue(self.metrics["selector_parity"]["all_matched"])
        base = self.metrics["e2c_leave_attr"]["targeted_groups"]["baseline_none"]
        self.assertEqual(base["attack"]["T"], 105)
        self.assertEqual(base["normal"]["T"], 0)

    def test_loro_denominators_and_prior_gain(self) -> None:
        self.assertEqual(len(self.metrics["e2a_loro"]["per_recipe"]), 14)
        for r, info in self.metrics["e2a_loro"]["per_recipe"].items():
            self.assertEqual(info["data_driven"]["attack"]["N"], 9, r)
            self.assertEqual(info["data_driven"]["normal"]["N"], 18, r)
        # Prior should capture CPU+memory and timezone even when held out
        self.assertEqual(
            self.metrics["e2a_loro"]["per_recipe"]["w9-rule-boundary-cdp-resource-pair-v1"]["with_prior"]["attack"]["T"],
            9,
        )
        self.assertEqual(
            self.metrics["e2a_loro"]["per_recipe"]["w10-cdp-emulation-timezone-only-v1"]["with_prior"]["attack"]["T"],
            9,
        )

    def test_lofo_denominators(self) -> None:
        self.assertEqual(self.metrics["e2b_lofo"]["boundary8_to_tool4"]["data_driven"]["attack"]["N"], 36)
        self.assertEqual(self.metrics["e2b_lofo"]["tool4_to_boundary8"]["data_driven"]["attack"]["N"], 72)

    def test_no_local_paths(self) -> None:
        self.assertNotIn("/Users/", self.report)
        self.assertNotIn("/Users/", (OUT_DIR / "metrics.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
