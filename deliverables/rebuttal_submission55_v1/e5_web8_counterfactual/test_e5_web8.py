"""Unit tests for E5 R_WEB8 counterfactual admission outputs."""
from __future__ import annotations

import json
from pathlib import Path
import unittest

OUT_DIR = Path(__file__).resolve().parent


class TestE5Web8(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.metrics = json.loads((OUT_DIR / "metrics.json").read_text(encoding="utf-8"))
        cls.report = (OUT_DIR / "REPORT.md").read_text(encoding="utf-8")

    def test_baselines_match_frozen(self) -> None:
        r = self.metrics["results"]
        self.assertEqual(r["web_only_base"]["main_attack"]["T"], 96)
        self.assertEqual(r["full_base"]["main_attack"]["T"], 105)
        self.assertEqual(r["web_only_base"]["folds"]["WEBGL1-LOEO-v1-01"]["memory_specialist_eff"]["T"], 0)
        self.assertEqual(r["full_base"]["folds"]["WEBGL1-LOEO-v1-01"]["memory_specialist_eff"]["T"], 18)

    def test_web8_hits_6_of_18_on_memory_specialist(self) -> None:
        r = self.metrics["results"]
        for v in ("web_only_plus_web8_ctrl", "web_only_plus_web8_cat"):
            for fid, fv in r[v]["folds"].items():
                self.assertEqual(fv["memory_specialist_eff"]["T"], 6, f"{v}/{fid}")
                self.assertEqual(fv["memory_specialist_norm"]["T"], 0, f"{v}/{fid}")

    def test_no_local_paths(self) -> None:
        self.assertNotIn("/Users/", self.report)
        self.assertNotIn("/Users/", (OUT_DIR / "metrics.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
