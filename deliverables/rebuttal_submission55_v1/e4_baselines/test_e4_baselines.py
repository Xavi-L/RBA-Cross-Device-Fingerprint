"""Unit tests for E4 ML and spatial/temporal baseline outputs."""
from __future__ import annotations

import json
from pathlib import Path
import unittest

OUT_DIR = Path(__file__).resolve().parent


class TestE4Baselines(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.metrics = json.loads((OUT_DIR / "metrics.json").read_text(encoding="utf-8"))
        cls.report = (OUT_DIR / "REPORT.md").read_text(encoding="utf-8")

    def test_dt_d3_matches_frozen_app_tree(self) -> None:
        e4a = self.metrics["e4a_ml_baselines"]
        for fid, ok in e4a["dt_d3_matches_frozen_app_tree"].items():
            self.assertTrue(ok, fid)
        self.assertEqual(e4a["models"]["DT_d3"]["main_atk_T"], 72)
        self.assertEqual(e4a["models"]["DT_d3"]["main_norm_T"], 0)

    def test_calibrated_models_respect_mtc_budget(self) -> None:
        for mkey, info in self.metrics["e4a_ml_baselines"]["models"].items():
            if info["calibration"] == "mtc_calibrated":
                for fid, fv in info["folds"].items():
                    self.assertLessEqual(fv["mtc_disc"], 31, f"{mkey}/{fid}")

    def test_spatial_and_temporal_proxies(self) -> None:
        sp = self.metrics["e4b_spatial_temporal"]["intra_web_spatial_proxy"]
        self.assertEqual(sp["mem_eff_4_8_12"]["T"], 0)
        self.assertEqual(sp["mem_eff_16_6"]["T"], 6)
        self.assertEqual(sp["tz_eff_6"]["T"], 0)
        tp = self.metrics["e4b_spatial_temporal"]["intra_web_temporal_proxy"]
        self.assertEqual(tp["tz_legit_change_6"]["tz_jump_T"], 6)
        self.assertEqual(tp["tz_eff_6"]["tz_jump_T"], 6)

    def test_no_local_paths(self) -> None:
        self.assertNotIn("/Users/", self.report)
        self.assertNotIn("/Users/", (OUT_DIR / "metrics.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
