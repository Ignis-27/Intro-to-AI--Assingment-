"""Tests for checks.feature_checks — synthetic data only."""

import unittest

import numpy as np
import pandas as pd

from checks import feature_checks as fc


class TestBuildFeatures(unittest.TestCase):
    def test_features_from_pluto_and_date(self):
        df = pd.DataFrame(
            {
                "sale_date": pd.to_datetime(["2025-03-10", "2025-08-01"]),
                "yearbuilt": [1930, 0],
                "lotarea": [2500, 4000],
                "assesstot": [60000, 90000],
                "bldgarea": [1500, 0],
                "latitude": [40.7, 40.6],
                "longitude": [-73.8, -73.9],
            }
        )
        f = fc.build_features(df)
        self.assertEqual(list(f.columns), fc.FEATURES)
        self.assertEqual(f["age_at_sale"].iloc[0], 95)
        self.assertTrue(np.isnan(f["age_at_sale"].iloc[1]))  # yearbuilt 0 -> missing
        self.assertEqual(f["sale_month"].tolist(), [3, 8])
        self.assertEqual(f["assess_per_sqft"].iloc[0], 40.0)
        self.assertTrue(np.isnan(f["assess_per_sqft"].iloc[1]))  # bldgarea 0 -> missing


class TestStats(unittest.TestCase):
    def test_psi_identical_is_zero_and_shift_is_large(self):
        rng = np.random.default_rng(0)
        a = pd.Series(rng.normal(0, 1, 5000))
        self.assertAlmostEqual(fc.psi(a, a), 0.0, places=6)
        self.assertGreater(fc.psi(a, a + 2), 0.2)

    def test_psi_handles_missing_and_constant(self):
        self.assertEqual(fc.psi(pd.Series([1.0] * 10), pd.Series([1.0] * 10)), 0.0)
        self.assertGreaterEqual(fc.psi(pd.Series([1.0, np.nan, 2.0, 3.0]), pd.Series([1.0, 2.0, 3.0, 4.0])), 0.0)

    def test_vif_independent_near_one_collinear_high(self):
        rng = np.random.default_rng(1)
        x = rng.normal(size=2000)
        df = pd.DataFrame({"a": x, "b": rng.normal(size=2000), "c": x * 2 + rng.normal(scale=0.01, size=2000)})
        v = fc.vif(df)
        self.assertLess(v["b"], 1.1)
        self.assertGreater(v["a"], 10)


if __name__ == "__main__":
    unittest.main()
