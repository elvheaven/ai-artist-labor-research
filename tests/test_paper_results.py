"""Tests that the paper's numbers are what src/paper_results.py produces from data/extracted/."""
import json
import math
import subprocess
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import paper_results as pr  # noqa: E402


class FormulaTests(unittest.TestCase):
    def test_pct_reexpression_eq2(self):
        self.assertAlmostEqual(float(pr.pct(-0.379)), -31.545, places=2)
        self.assertAlmostEqual(float(pr.pct(0.390)), 47.698, places=2)
        self.assertEqual(float(pr.pct(0.0)), 0.0)

    def test_wilson_known_value(self):
        # p = 0.5, n = 100 -> [0.4038, 0.5962] (Wilson 1927 score interval)
        lo, hi = pr.wilson(0.5, 100)
        self.assertAlmostEqual(lo, 0.4038, places=3)
        self.assertAlmostEqual(hi, 0.5962, places=3)

    def test_wilson_missing_n_gives_nan(self):
        lo, hi = pr.wilson(0.26, float("nan"))
        self.assertTrue(math.isnan(lo) and math.isnan(hi))

    def test_fixed_effect_equal_se_is_plain_mean(self):
        fe = pr.fixed_effect(np.array([-0.1, -0.3]), np.array([0.1, 0.1]))
        self.assertAlmostEqual(fe["mu"], -0.2)
        self.assertAlmostEqual(fe["weights"].sum(), 1.0)

    def test_i2_truncated_at_zero(self):
        fe = pr.fixed_effect(np.array([-0.1, -0.1001]), np.array([0.1, 0.1]))
        self.assertEqual(fe["I2_pct"], 0.0)

    def test_random_effects_no_heterogeneity_equals_fixed(self):
        b, se = np.array([-0.1, -0.1, -0.1]), np.array([0.05, 0.1, 0.2])
        self.assertAlmostEqual(pr.dersimonian_laird(b, se)["mu"], pr.fixed_effect(b, se)["mu"])
        self.assertEqual(pr.dersimonian_laird(b, se)["tau2"], 0.0)


class PaperNumbersTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run([sys.executable, str(ROOT / "src" / "paper_results.py")], cwd=ROOT, check=True,
                       stdout=subprocess.DEVNULL)
        with open(ROOT / "reports" / "paper" / "paper_numbers.json", encoding="utf-8") as fh:
            cls.n = json.load(fh)

    def test_library_and_table1(self):
        self.assertEqual(self.n["library_records"], 14)
        self.assertEqual(self.n["library_peer_reviewed"], 11)
        self.assertEqual(self.n["library_by_tier"], {"A": 4, "B": 5, "C": 2, "D": 3})
        eff = self.n["verification"]["Effect estimates"]
        self.assertEqual((eff["fulltext_cross_checked"], eff["fulltext_single_read"],
                          eff["abstract_or_secondary"], eff["total"]), (10, 32, 9, 51))
        self.assertEqual(self.n["effect_rows_with_se"], 24)

    def test_table5_pooling_values_printed_in_paper(self):
        p = self.n["pooling"]
        self.assertEqual((p["k_rows"], p["k_studies"]), (5, 2))
        self.assertEqual(round(p["fe_pct"], 1), -3.1)
        self.assertEqual(round(p["max_weight_share_pct"]), 90)
        self.assertEqual(round(p["re_pct"], 1), -15.7)
        self.assertEqual(round(p["I2_pct"]), 96)
        self.assertEqual(round(p["Q"], 1), 93.1)
        self.assertLess(p["re_pi_pct"][0], 0)
        self.assertGreater(p["re_pi_pct"][1], 0)
        self.assertEqual(round(p["leave_one_study_out"]["without_Hui"]["fe_pct"], 1), -23.3)

    def test_study_level_direction_count(self):
        self.assertEqual(self.n["study_directions"], {"core_studies": 4, "core_declines": 3})

    def test_survey_range_and_unknown_denominator(self):
        self.assertEqual(self.n["survey_loss_range_pct"], [22.0, 90.0])
        sv = pd.read_csv(ROOT / "reports" / "paper" / "survey_items_wilson.csv")
        self.assertTrue(sv.loc[sv.item_id == "SOA-01", "wilson_lo"].isna().all())

    def test_every_library_key_is_cited_in_paper_bib(self):
        lib = pd.read_csv(ROOT / "data" / "extracted" / "library.csv")
        bib = (ROOT / "paper" / "refs.bib").read_text(encoding="utf-8")
        for key in lib["bib_key"]:
            self.assertIn("{" + key + ",", bib)

    def test_figures_written(self):
        for name in ("fig_forest.pdf", "fig_survey.pdf"):
            path = ROOT / "paper" / name
            self.assertTrue(path.exists() and path.stat().st_size > 5000, name)


if __name__ == "__main__":
    unittest.main()
