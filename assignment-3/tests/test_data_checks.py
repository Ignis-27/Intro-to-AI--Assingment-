"""Tests for checks.data_checks — synthetic data only, no downloads needed.

Run from assignment-3/:  python -m unittest discover -s tests -v
"""

import tempfile
import unittest
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from checks import data_checks as dc


def _pluto(rows):
    """rows: list of (block, lot, zipcode)."""
    return pd.DataFrame(
        {
            "bbl": [dc.make_bbl(4, b, l) for b, l, _ in rows],
            "zipcode": [z for _, _, z in rows],
            "lotarea": [2500] * len(rows),
        }
    )


def _sales(rows):
    """rows: list of (block, lot, category, price, date)."""
    return pd.DataFrame(
        {
            "BOROUGH": [4] * len(rows),
            "BLOCK": [r[0] for r in rows],
            "LOT": [r[1] for r in rows],
            "BUILDING CLASS CATEGORY": [r[2] for r in rows],
            "SALE PRICE": [r[3] for r in rows],
            "SALE DATE": pd.to_datetime([r[4] for r in rows]),
        }
    )


def _eligible(rows):
    """rows: list of (zipcode, price, date) -> frame shaped like filter_eligible output."""
    return pd.DataFrame(
        {
            "bbl": range(len(rows)),
            "zipcode": [r[0] for r in rows],
            "sale_price": [float(r[1]) for r in rows],
            "sale_date": pd.to_datetime([r[2] for r in rows]),
        }
    )


class TestParsing(unittest.TestCase):
    def test_make_bbl(self):
        self.assertEqual(dc.make_bbl(4, 123, 45), 4_00123_0045)  # 1 + 5-digit block + 4-digit lot

    def test_normalize_columns_collapses_whitespace_and_case(self):
        df = pd.DataFrame(columns=["building class\ncategory ", " Sale  Price"])
        self.assertEqual(list(dc.normalize_columns(df).columns), ["BUILDING CLASS CATEGORY", "SALE PRICE"])

    def test_category_code(self):
        s = pd.Series(["01 ONE FAMILY DWELLINGS", "02  TWO FAMILY", "3 THREE FAMILY", "21 OFFICE", None])
        self.assertEqual(dc.category_code(s).tolist(), ["01", "02", "03", "21", None])

    def test_parse_price(self):
        out = dc.parse_price(pd.Series(["$1,200,000", 500000, "-", None, " 10,000 "]))
        self.assertEqual(out.iloc[0], 1_200_000)
        self.assertEqual(out.iloc[1], 500_000)
        self.assertTrue(np.isnan(out.iloc[2]) and np.isnan(out.iloc[3]))
        self.assertEqual(out.iloc[4], 10_000)

    def test_find_header_row_skips_title_rows(self):
        raw = pd.DataFrame(
            [
                ["Queens Annualized Sales", None, None],
                [None, None, None],
                ["BOROUGH", "SALE PRICE", "SALE DATE"],
                [4, 100, "2025-01-01"],
            ]
        )
        self.assertEqual(dc.find_header_row(raw), 2)

    def test_find_header_row_raises_when_missing(self):
        with self.assertRaises(ValueError):
            dc.find_header_row(pd.DataFrame([["a", "b"], [1, 2]]))

    def test_valid_zip(self):
        s = pd.Series([11375, 11375.0, "11375", None, 0, 1137, "abc"])
        self.assertEqual(dc.valid_zip(s).tolist(), [True, True, True, False, False, False, False])

    def test_check_columns(self):
        present, missing = dc.check_columns(["lotarea", "zipcode"], ["zipcode", "yearbuilt"])
        self.assertEqual((present, missing), (["zipcode"], ["yearbuilt"]))


class TestLoaders(unittest.TestCase):
    def test_load_sales_xlsx_finds_header_and_builds_bbl(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "s.xlsx"
            rows = [
                ["Title row", None, None, None, None, None],
                ["BOROUGH", "BLOCK", "LOT", "BUILDING CLASS\nCATEGORY", "SALE PRICE", "SALE DATE"],
                [4, 10, 5, "01 ONE FAMILY", "$900,000", "2025-02-03"],
            ]
            pd.DataFrame(rows).to_excel(path, header=False, index=False)
            df = dc.load_sales_xlsx(path)
        self.assertEqual(len(df), 1)
        self.assertEqual(df["bbl"].iloc[0], dc.make_bbl(4, 10, 5))
        self.assertEqual(df["sale_price"].iloc[0], 900_000)
        self.assertEqual(df["sale_date"].iloc[0], pd.Timestamp("2025-02-03"))

    def test_load_pluto_from_zip_keeps_queens_only(self):
        csv = "borough,block,lot,bbl,zipcode,lotarea\nQN,10,5,4000100005,11375,2500\nMN,1,1,1000010001,10001,900\n"
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "p.zip"
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("pluto.csv", csv)
            df, all_cols = dc.load_pluto(path, usecols=["borough", "bbl", "zipcode", "lotarea"])
        self.assertEqual(len(df), 1)
        self.assertEqual(int(df["bbl"].iloc[0]), 4000100005)
        self.assertIn("block", all_cols)

    def test_load_pluto_from_zip_with_extra_non_csv_members(self):
        csv = "borough,bbl,zipcode\nQN,4000100005,11375\n"
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "p.zip"
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("pluto_24v2.csv", csv)
                z.writestr("pluto_readme.pdf", b"%PDF-1.4")
                z.writestr("pluto_datadictionary.pdf", b"%PDF-1.4")
            df, _ = dc.load_pluto(path, usecols=["zipcode"])
        self.assertEqual(len(df), 1)


class TestEligibility(unittest.TestCase):
    def test_filter_eligible_applies_all_three_rules(self):
        pluto = _pluto([(1, 1, 11375), (2, 2, 11375), (3, 3, None)])
        sales = _sales(
            [
                (1, 1, "01 ONE FAMILY", 10_000, "2025-01-10"),  # eligible (boundary price)
                (1, 1, "01 ONE FAMILY", 9_999, "2025-01-11"),  # price too low
                (2, 2, "04 TAX CLASS 1 CONDOS", 500_000, "2025-01-12"),  # wrong category
                (3, 3, "02 TWO FAMILY", 500_000, "2025-01-13"),  # PLUTO zip missing
                (9, 9, "03 THREE FAMILY", 500_000, "2025-01-14"),  # unmatched lot
            ]
        )
        sales = dc.prepare_sales(sales)
        eligible, stats = dc.filter_eligible(sales, pluto)
        self.assertEqual(len(eligible), 1)
        self.assertEqual(eligible["sale_price"].iloc[0], 10_000)
        self.assertEqual(stats["total_sales"], 5)
        self.assertEqual(stats["after_category_filter"], 4)
        self.assertEqual(stats["after_price_filter"], 3)
        self.assertEqual(stats["after_pluto_match"], 2)
        self.assertEqual(stats["eligible"], 1)
        self.assertIn("zipcode", eligible.columns)


class TestLabels(unittest.TestCase):
    TARGET = "2025-06-15"

    def _comps(self, n, zipcode=11375, price=100.0, date="2025-01-01"):
        return [(zipcode, price + i, date) for i in range(n)]  # median of 100..100+n-1

    def test_above_median_is_1(self):
        rows = self._comps(20) + [(11375, 1_000.0, self.TARGET)]
        out = dc.label_sales(_eligible(rows))
        t = out[out["sale_date"] == self.TARGET].iloc[0]
        self.assertEqual(t["comp_count"], 20)
        self.assertEqual(t["comp_median"], 109.5)
        self.assertEqual(t["label"], 1)

    def test_equal_to_median_is_0(self):
        rows = self._comps(21) + [(11375, 110.0, self.TARGET)]  # median of 100..120 = 110
        out = dc.label_sales(_eligible(rows))
        self.assertEqual(out[out["sale_date"] == self.TARGET].iloc[0]["label"], 0)

    def test_fewer_than_20_comps_is_skipped(self):
        rows = self._comps(19) + [(11375, 1_000.0, self.TARGET)]
        out = dc.label_sales(_eligible(rows))
        t = out[out["sale_date"] == self.TARGET].iloc[0]
        self.assertEqual(t["comp_count"], 19)
        self.assertTrue(pd.isna(t["label"]))

    def test_window_boundaries(self):
        # 19 comps safely inside, plus boundary probes
        rows = self._comps(19)
        rows.append((11375, 100.0, "2024-06-15"))  # exactly 12 months before -> included
        rows.append((11375, 100.0, "2024-06-14"))  # 12 months + 1 day -> excluded
        rows.append((11375, 100.0, self.TARGET))  # same day as target -> excluded
        rows.append((11400, 100.0, "2025-05-01"))  # other ZIP -> excluded
        rows.append((11375, 1_000.0, self.TARGET))  # the target
        out = dc.label_sales(_eligible(rows))
        t = out[(out["sale_date"] == self.TARGET) & (out["sale_price"] == 1_000.0)].iloc[0]
        self.assertEqual(t["comp_count"], 20)

    def test_only_2025_sales_are_targets(self):
        rows = self._comps(25, date="2024-03-01") + [(11375, 1_000.0, self.TARGET)]
        out = dc.label_sales(_eligible(rows))
        self.assertTrue((out["sale_date"].dt.year == 2025).all())
        self.assertEqual(len(out), 1)

    def test_label_does_not_use_future_sales(self):
        rows = self._comps(20) + [(11375, 1_000.0, self.TARGET), (11375, 5.0, "2025-07-01")]
        out = dc.label_sales(_eligible(rows))
        t = out[out["sale_date"] == self.TARGET].iloc[0]
        self.assertEqual(t["comp_count"], 20)


class TestSummary(unittest.TestCase):
    def test_summary_share_and_splits(self):
        labeled = pd.DataFrame(
            {
                "sale_date": pd.to_datetime(["2025-01-05", "2025-03-01", "2025-07-01", "2025-12-31", "2025-02-02"]),
                "label": [1, 0, 1, 1, np.nan],
                "bbl": [1, 1, 2, 3, 4],
            }
        )
        s = dc.summarize_labels(labeled)
        self.assertEqual(s["target_sales"], 5)
        self.assertEqual(s["labeled"], 4)
        self.assertEqual(s["skipped_lt_min_comps"], 1)
        self.assertAlmostEqual(s["share_of_1s"], 0.75)
        self.assertEqual(s["dev_jan_jun"]["labeled"], 2)
        self.assertAlmostEqual(s["dev_jan_jun"]["share_of_1s"], 0.5)
        self.assertEqual(s["holdout_jul_dec"]["labeled"], 2)
        self.assertEqual(s["lots_with_repeat_labeled_sales"], 1)

    def test_summary_empty(self):
        s = dc.summarize_labels(pd.DataFrame({"sale_date": pd.to_datetime([]), "label": [], "bbl": []}))
        self.assertEqual(s["labeled"], 0)
        self.assertIsNone(s["share_of_1s"])


if __name__ == "__main__":
    unittest.main()
