"""Prediction-time features: one lot's PLUTO 24v2 record + a proposed sale date -> 6 features.
 
Single source of truth for training (A4) and serving (A5). The single-lot path uses only the
standard library, so A5 can import this file on its own. Definitions: ../assignment-3/A3.md Part 4.
Logic adapted from ../assignment-3/checks/feature_checks.py::build_features (table version).
"""

from __future__ import annotations

import math
from datetime import date, datetime
from typing import Any, Mapping

FEATURES = ["age_at_sale", "sale_month", "log_lotarea", "assess_per_sqft", "latitude", "longitude"]
PLUTO_INPUTS = ["yearbuilt", "lotarea", "assesstot", "bldgarea", "latitude", "longitude"]
PLUTO_VERSION = "24v2"


def _num(v: Any) -> float | None:
    """Number or None. Blank, unparseable and NaN all become None."""
    if v is None or isinstance(v, bool):
        return None
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(x) or math.isinf(x) else x


def _positive(v: Any) -> float | None:
    """A3 rule: 0 in yearbuilt / bldgarea is impossible, so it counts as missing."""
    x = _num(v)
    return x if x is not None and x > 0 else None


def _as_date(d: Any) -> date:
    if isinstance(d, str):
        return date.fromisoformat(d[:10])
    if isinstance(d, (date, datetime)) or (hasattr(d, "year") and hasattr(d, "month")):
        return date(int(d.year), int(d.month), int(d.day))
    raise TypeError(f"sale_date must be a date or ISO string, got {type(d).__name__}")


def build_features(pluto_record: Mapping[str, Any], sale_date: Any) -> dict[str, float | None]:
    """Return the features in FEATURES order. Missing values are None (the model's imputer fills them)."""
    d = _as_date(sale_date)
    yb = _positive(pluto_record.get("yearbuilt"))
    ba = _positive(pluto_record.get("bldgarea"))
    lot = _num(pluto_record.get("lotarea"))
    assess = _num(pluto_record.get("assesstot"))
    return {
        "age_at_sale": None if yb is None else d.year - yb,
        "sale_month": d.month,
        "log_lotarea": None if lot is None or lot < 0 else math.log1p(lot),
        "assess_per_sqft": None if assess is None or ba is None else assess / ba,
        "latitude": _num(pluto_record.get("latitude")),
        "longitude": _num(pluto_record.get("longitude")),
    }


def build_feature_frame(df):
    """Table version for training: calls build_features row by row, so both paths always agree.

    df needs PLUTO_INPUTS columns and a sale_date column. Returns a float DataFrame on df's index.
    """
    import pandas as pd  # local import: the single-lot path must not need pandas

    rows = [build_features(r, r["sale_date"]) for r in df[PLUTO_INPUTS + ["sale_date"]].to_dict("records")]
    return pd.DataFrame(rows, index=df.index, columns=FEATURES).astype(float)
