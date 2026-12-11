"""data.py: eligibility, label window, splits. Synthetic data only."""
import pandas as pd
import pytest

from src import data as D


def _eligible(rows):
    """rows: (zipcode, price, date)."""
    return pd.DataFrame({
        "bbl": range(len(rows)),
        "zipcode": [r[0] for r in rows],
        "sale_price": [float(r[1]) for r in rows],
        "sale_date": pd.to_datetime([r[2] for r in rows]),
    })


def test_label_window_is_previous_12_months_excluding_same_day():
    comps = [(11374, 100 + i, "2024-03-15") for i in range(19)]
    comps += [(11374, 1, "2024-03-14")]            # 12 months + 1 day before: outside
    comps += [(11374, 10_000, "2025-03-15")]       # same day as target: outside
    comps += [(11374, 10_000, "2025-03-16")]       # after target: outside
    target = [(11374, 200, "2025-03-15")]
    out = D.label_sales(_eligible(comps + target), min_comps=19)
    row = out[(out["sale_price"] == 200)].iloc[0]
    assert row["comp_count"] == 19
    assert row["label"] == 1.0


def test_window_includes_exactly_12_months_before():
    comps = [(11374, 100, "2024-03-15")] * 20
    out = D.label_sales(_eligible(comps + [(11374, 50, "2025-03-15")]))
    assert out.iloc[0]["comp_count"] == 20 and out.iloc[0]["label"] == 0.0


def test_other_zip_not_counted_and_too_few_comps_unlabelled():
    comps = [(11375, 100, "2024-06-01")] * 30 + [(11374, 100, "2024-06-01")] * 19
    out = D.label_sales(_eligible(comps + [(11374, 500, "2025-01-10")]))
    row = out.iloc[0]
    assert row["comp_count"] == 19 and pd.isna(row["label"])


def test_price_equal_to_median_is_zero():
    comps = [(11374, 100, "2024-06-01")] * 20
    out = D.label_sales(_eligible(comps + [(11374, 100, "2025-01-10")]))
    assert out.iloc[0]["label"] == 0.0


def test_split_is_by_month_and_disjoint():
    df = pd.DataFrame({"sale_date": pd.to_datetime(["2025-06-30", "2025-07-01", "2025-01-01", "2025-12-31"])})
    dev, hold = D.split_dev_holdout(df)
    assert dev["sale_date"].max() < pd.Timestamp("2025-07-01")
    assert hold["sale_date"].min() >= pd.Timestamp("2025-07-01")
    assert len(dev) + len(hold) == len(df)


def test_repeat_lots_are_lots_in_both_halves():
    df = pd.DataFrame({"bbl": [1, 1, 2, 2, 3],
                       "sale_date": pd.to_datetime(["2025-02-01", "2025-08-01", "2025-02-01", "2025-03-01", "2025-09-01"])})
    assert D.repeat_lots_across_halves(df) == {1}


def test_check_reference_counts_flags_mismatch():
    ok = dict(D.REFERENCE_COUNTS)
    assert D.check_reference_counts(ok) == []
    bad = {**ok, "labelled": ok["labelled"] - 1}
    assert D.check_reference_counts(bad) == ["labelled: expected 7894, got 7893"]
