"""Tuning folds, preprocessing, baseline, cut-off: leakage guards for step 5."""
import numpy as np
import pandas as pd
import pytest

from src import cv, models as M
from src.features import FEATURES


def _dev(n_per_month=40, months=range(1, 7), seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for m in months:
        for i in range(n_per_month):
            rows.append({"sale_date": pd.Timestamp(2025, m, 1 + i % 28), "zipcode": 11370 + i % 3,
                         "age_at_sale": rng.normal(90, 20), "sale_month": m,
                         "log_lotarea": rng.normal(8, 0.5), "assess_per_sqft": rng.normal(30, 8),
                         "latitude": 40.7 + rng.normal(0, .05), "longitude": -73.8 + rng.normal(0, .05)})
    df = pd.DataFrame(rows)
    df["label"] = (df["assess_per_sqft"] + rng.normal(0, 5, len(df)) < 30).astype(int)
    return df


# ---------- folds ----------

def test_five_expanding_monthly_folds_train_before_val():
    dev = _dev()
    folds = cv.monthly_folds(dev)
    assert len(folds) == 5
    for k, (tr, va) in enumerate(folds, start=2):
        assert set(dev.iloc[va]["sale_date"].dt.month) == {k}
        assert set(dev.iloc[tr]["sale_date"].dt.month) == set(range(1, k))
        assert dev.iloc[tr]["sale_date"].max() < dev.iloc[va]["sale_date"].min()


def test_folds_refuse_holdout_rows():
    dev = _dev()
    bad = pd.concat([dev, dev.iloc[[0]].assign(sale_date=pd.Timestamp("2025-07-01"))], ignore_index=True)
    with pytest.raises(ValueError, match="holdout"):
        cv.monthly_folds(bad)


# ---------- preprocessing fit on training rows only ----------

def test_clipper_uses_training_quantiles():
    c = M.Clipper((0.01, 0.99)).fit(np.arange(1, 101, dtype=float).reshape(-1, 1))
    lo, hi = np.quantile(np.arange(1, 101), [0.01, 0.99])
    out = c.transform(np.array([[-1e6], [50.0], [1e6]]))
    assert out[:, 0].tolist() == [lo, 50.0, hi]


@pytest.mark.parametrize("model_type", ["logistic_regression", "random_forest"])
def test_imputer_median_comes_from_training_rows_only(model_type):
    dev = _dev()
    train, other = dev.iloc[:100].copy(), dev.iloc[100:].copy()
    other["age_at_sale"] = 10_000.0          # would shift the median if it leaked in
    train.loc[train.index[:5], "age_at_sale"] = np.nan
    pipe = M.build_pipeline({"type": model_type}, FEATURES, {"clip_quantiles": [0.01, 0.99]}, {}, seed=0)
    pipe.fit(train, train["label"])
    imp = M.find_imputer(pipe)
    assert imp.statistics_[0] == pytest.approx(np.nanmedian(train["age_at_sale"]))


def test_missing_flag_survives_clipping_and_scaling():
    dev = _dev()
    dev.loc[dev.index[:3], "age_at_sale"] = np.nan   # under 1% missing: a clipped flag would become all 0
    pipe = M.build_pipeline({"type": "logistic_regression"}, FEATURES, {"clip_quantiles": [0.01, 0.99]}, {}, seed=0)
    Xt = pipe[:-1].fit_transform(dev, dev["label"])
    names = list(pipe[:-1].get_feature_names_out())
    flag = Xt[:, names.index("flags__missingindicator_age_at_sale")]
    assert flag[:3].tolist() == [1, 1, 1] and flag[3:].sum() == 0


def test_pipeline_ignores_label_and_leaky_columns():
    dev = _dev().assign(**{"BUILDING CLASS AT PRESENT": "A1", "sale_price": 1.0})
    for t in ["logistic_regression", "random_forest"]:
        pipe = M.build_pipeline({"type": t}, FEATURES, {}, {}, seed=0)
        pipe[:-1].fit(dev, dev["label"])
        names = " ".join(pipe[:-1].get_feature_names_out())
        assert "label" not in names and "BUILDING" not in names and "sale_price" not in names


def test_dropping_a_feature_removes_it():
    feats = [f for f in FEATURES if f != "sale_month"]
    pipe = M.build_pipeline({"type": "random_forest"}, feats, {}, {}, seed=0)
    pipe[:-1].fit(_dev(), _dev()["label"])
    assert not any("sale_month" in n for n in pipe[:-1].get_feature_names_out())


# ---------- baseline and cut-off ----------

def test_zip_baseline_uses_training_rate_and_global_fallback():
    tr = pd.DataFrame({"zipcode": [1, 1, 1, 2], "label": [1, 1, 0, 0]})
    b = M.ZipBaseline().fit(tr, tr["label"])
    p = b.predict_proba(pd.DataFrame({"zipcode": [1, 2, 99]}))[:, 1]
    assert p.tolist() == pytest.approx([2 / 3, 0.0, 0.5])


def test_youden_threshold():
    y = np.array([0, 0, 0, 1, 1, 1])
    p = np.array([0.1, 0.2, 0.3, 0.6, 0.7, 0.8])
    t = M.youden_threshold(y, p)
    assert 0.3 < t <= 0.6
