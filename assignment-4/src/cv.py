"""Time-ordered tuning folds on Jan–Jun 2025 only (A3 Part 3.5): Jan→Feb, Jan–Feb→Mar, … Jan–May→Jun."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.data import HOLDOUT_START, TARGET_YEAR

VAL_MONTHS = (2, 3, 4, 5, 6)


def monthly_folds(dev: pd.DataFrame, val_months=VAL_MONTHS) -> list[tuple[np.ndarray, np.ndarray]]:
    """Positional (train_idx, val_idx) pairs. Training months are always strictly before the val month."""
    dates = dev["sale_date"]
    if (dates >= HOLDOUT_START).any():
        raise ValueError("monthly_folds got holdout (Jul–Dec) rows; pass Jan–Jun only")
    if (dates.dt.year != TARGET_YEAR).any():
        raise ValueError(f"monthly_folds expects {TARGET_YEAR} sales only")
    m = dates.dt.month.to_numpy()
    return [(np.flatnonzero(m < v), np.flatnonzero(m == v)) for v in val_months]
