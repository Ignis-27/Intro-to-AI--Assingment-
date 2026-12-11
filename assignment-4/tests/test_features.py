"""features.py: one lot's PLUTO record + a sale date -> the 6 A3 features (A3.md Part 4)."""
import math
from datetime import date

import pandas as pd
import pytest

from src import features as F

LOT = {"yearbuilt": 1925, "lotarea": 2500, "assesstot": 60000, "bldgarea": 2000,
       "latitude": 40.72, "longitude": -73.85}


def test_feature_order_is_fixed():
    assert F.FEATURES == ["age_at_sale", "sale_month", "log_lotarea",
                          "assess_per_sqft", "latitude", "longitude"]


def test_single_lot_values():
    out = F.build_features(LOT, date(2025, 3, 14))
    assert list(out) == F.FEATURES
    assert out["age_at_sale"] == 100
    assert out["sale_month"] == 3
    assert out["log_lotarea"] == pytest.approx(math.log1p(2500))
    assert out["assess_per_sqft"] == pytest.approx(30.0)
    assert (out["latitude"], out["longitude"]) == (40.72, -73.85)


@pytest.mark.parametrize("col,feat", [("yearbuilt", "age_at_sale"), ("bldgarea", "assess_per_sqft")])
@pytest.mark.parametrize("bad", [0, None, float("nan"), "", "abc"])
def test_zero_or_missing_becomes_none(col, feat, bad):
    out = F.build_features({**LOT, col: bad}, date(2025, 3, 14))
    assert out[feat] is None


def test_accepts_string_and_timestamp_dates():
    a = F.build_features(LOT, "2025-03-14")
    b = F.build_features(LOT, pd.Timestamp("2025-03-14"))
    assert a == b == F.build_features(LOT, date(2025, 3, 14))


def test_frame_version_matches_single_lot_version():
    df = pd.DataFrame([LOT, {**LOT, "yearbuilt": 0, "bldgarea": 0, "lotarea": 12_250_000}])
    df["sale_date"] = pd.to_datetime(["2025-03-14", "2025-11-02"])
    frame = F.build_feature_frame(df)
    assert list(frame.columns) == F.FEATURES
    for i, row in df.iterrows():
        single = F.build_features(row.to_dict(), row["sale_date"])
        for k in F.FEATURES:
            v = frame.at[i, k]
            assert (single[k] is None and pd.isna(v)) or single[k] == pytest.approx(v)


def test_no_leaky_or_post_sale_columns():
    banned = {"BUILDING CLASS AT PRESENT", "TAX CLASS AT PRESENT", "sale_price", "label",
              "comp_median", "comp_count"}
    assert not banned & set(F.FEATURES)
    assert not banned & set(F.PLUTO_INPUTS)


def test_features_module_imports_without_pandas():
    """A5 imports features.py on its own; the single-lot path must not need pandas."""
    import ast, inspect
    tree = ast.parse(inspect.getsource(F))
    top_imports = {a.name.split(".")[0] for n in tree.body if isinstance(n, ast.Import) for a in n.names}
    top_imports |= {n.module.split(".")[0] for n in tree.body if isinstance(n, ast.ImportFrom) and n.module}
    assert "pandas" not in top_imports and "src" not in top_imports
