"""Unit tests for E0 archive audit outputs."""
from __future__ import annotations

import csv
import json
from pathlib import Path
import unittest

OUT_DIR = Path(__file__).resolve().parent


class TestE0Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.metrics = json.loads((OUT_DIR / "metrics.json").read_text(encoding="utf-8"))
        cls.report = (OUT_DIR / "REPORT.md").read_text(encoding="utf-8")

    def test_parity_zero_mismatches(self) -> None:
        p = self.metrics["parity"]
        self.assertTrue(p["passed"])
        self.assertEqual(p["mismatch_count"], 0)
        self.assertGreater(p["total_checked"], 10000)

    def test_mtc_denominators_and_disjointness(self) -> None:
        mtc = self.metrics["mtc_cohorts"]
        self.assertEqual(mtc["paired_244_1028"]["N"], 1028)
        self.assertEqual(mtc["primary_891"]["N"], 891)
        self.assertEqual(mtc["reserve_app_only_177_654"]["N"], 654)
        self.assertEqual(mtc["reserve_partial_11"]["N"], 11)
        sp = mtc["primary_891_splits"]
        self.assertEqual(sp["discovery"]["N"], 630)
        self.assertEqual(sp["development"]["N"], 144)
        self.assertEqual(sp["reserved_validation"]["N"], 117)
        dj = mtc["primary_891_disjointness"]
        self.assertEqual(dj["dev_vs_disc_model_overlap"], 0)
        self.assertEqual(dj["res_vs_disc_model_overlap"], 0)
        self.assertEqual(dj["dev_vs_res_model_overlap"], 0)

    def test_web_dm_rejection_all_folds(self) -> None:
        dm = self.metrics["alarms_and_candidates"]["web_only_device_memory_candidates"]
        self.assertEqual(len(dm), 3)
        for fold_id, hits in dm.items():
            negs = [h for h in hits if h["clause_id"].endswith("LE:2.0:NEGATIVE")]
            self.assertEqual(len(negs), 1, fold_id)
            self.assertEqual(negs[0]["mtc_normal"]["T"], 554)
            self.assertEqual(negs[0]["mtc_normal"]["U"], 51)
            self.assertIn("MTC_SET_NORMAL_BUDGET", negs[0]["selection_reasons"])

    def test_recipes_count_and_no_local_paths(self) -> None:
        self.assertEqual(len(self.metrics["recipes"]["recipes"]), 14)
        self.assertNotIn("/Users/", self.report)
        self.assertNotIn("/Users/", (OUT_DIR / "metrics.json").read_text(encoding="utf-8"))
        with (OUT_DIR / "summary.csv").open(encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        self.assertGreaterEqual(len(rows), 8)


if __name__ == "__main__":
    unittest.main()
