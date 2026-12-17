"""Unit tests for E1 reserve replay outputs."""
from __future__ import annotations

import csv
import json
from pathlib import Path
import unittest

OUT_DIR = Path(__file__).resolve().parent


class TestE1ReserveReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.metrics = json.loads((OUT_DIR / "metrics.json").read_text(encoding="utf-8"))
        cls.report = (OUT_DIR / "REPORT.md").read_text(encoding="utf-8")

    def test_inventory_and_key_parity(self) -> None:
        inv = self.metrics["inventory"]
        self.assertEqual(inv["app_only_177"]["N"], 654)
        self.assertEqual(inv["app_only_177"]["load_issue_count"], 0)
        self.assertEqual(inv["app_only_177"]["adapt_error_count"], 0)
        self.assertEqual(inv["key_parity"]["paired_244_app_key_count"], 177)
        self.assertEqual(inv["key_parity"]["app_only_177_rows_with_key_diff"], 0)
        self.assertEqual(inv["reserve_partial"]["N"], 11)

    def test_state_sums_and_disclosure(self) -> None:
        self.assertIn("mtc_cap8_replay_v1", self.metrics["disclosure"])
        self.assertIn("mtc_cap8_replay_v1", self.report)
        for stratum, block in self.metrics["results"].items():
            for scheme, folds in block.items():
                for fid, st in folds.items():
                    total = st["T"] + st["F"] + st["U"] + st["FAILED"] + st["EMPTY_MODEL"]
                    self.assertEqual(total, st["N"], f"{stratum}/{scheme}/{fid}")
                    self.assertEqual(st["T"] + st["F"], st["defined"])

    def test_partial_explicit_non_binary_vs_tree(self) -> None:
        pt = self.metrics["results"]["reserve_partial_11"]
        for fid, st in pt["APP_FULL"].items():
            self.assertEqual(st["N"], 11)
            self.assertGreater(st["U"] + st["FAILED"], 0, fid)
        for fid, st in pt["APP_TREE"].items():
            self.assertEqual(st["N"], 11)

    def test_no_local_paths_and_csv(self) -> None:
        self.assertNotIn("/Users/", self.report)
        self.assertNotIn("/Users/", (OUT_DIR / "metrics.json").read_text(encoding="utf-8"))
        with (OUT_DIR / "summary.csv").open(encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual(len(rows), 4 * 6 * 3)


if __name__ == "__main__":
    unittest.main()
