"""Model pipelines (A3 Part 3.2/3.4), the ZIP baseline, Optuna search spaces, and the cut-off rule.

Every step lives inside one sklearn Pipeline, so imputing, clipping and scaling are fit on the
training rows of each fold only. Columns not listed as features (label, price, leaky columns) are dropped.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, ClassifierMixin, OneToOneFeatureMixin, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import MissingIndicator, SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_curve
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

# A3 Part 3.4: zeros in yearbuilt / bldgarea become missing, so only these two features can be missing.
CAN_BE_MISSING = ["age_at_sale", "assess_per_sqft"]
MONTHS = [float(m) for m in range(1, 13)]


class Clipper(OneToOneFeatureMixin, TransformerMixin, BaseEstimator):
    """Clip each column to quantiles learned in fit() (training rows only)."""

    def __init__(self, quantiles=(0.01, 0.99)):
        self.quantiles = quantiles

    def fit(self, X, y=None):
        X = np.asarray(X, dtype=float)
        self.n_features_in_ = X.shape[1]
        self.lo_, self.hi_ = np.nanquantile(X, self.quantiles, axis=0)
        return self

    def transform(self, X):
        return np.clip(np.asarray(X, dtype=float), self.lo_, self.hi_)


class ZipBaseline(ClassifierMixin, BaseEstimator):
    """B0: each ZIP's rate of 1s in the training rows; the overall rate for a ZIP never seen."""

    def fit(self, X, y):
        y = pd.Series(np.asarray(y), index=X.index)
        self.rates_ = y.groupby(X["zipcode"]).mean().to_dict()
        self.global_rate_ = float(y.mean())
        self.classes_ = np.array([0, 1])
        return self

    def predict_proba(self, X):
        p = X["zipcode"].map(self.rates_).fillna(self.global_rate_).to_numpy(dtype=float)
        return np.column_stack([1 - p, p])

    def predict(self, X):
        return (self.predict_proba(X)[:, 1] >= 0.5).astype(int)


def _to_float(X):
    return np.asarray(X, dtype=float)


def _flags_branch(features):
    cols = [c for c in CAN_BE_MISSING if c in features]
    return [("flags", MissingIndicator(features="all"), cols)] if cols else []


def build_pipeline(model_cfg: dict, features: list[str], preprocessing: dict, params: dict, seed: int):
    """model_cfg: {"type": ..., "class_weight": ...}. params: tuned hyperparameters."""
    t = model_cfg["type"]
    cw = model_cfg.get("class_weight")
    if t == "zip_baseline":
        return ZipBaseline()

    if t == "logistic_regression":
        num = [f for f in features if f != "sale_month"]
        steps = [("impute", SimpleImputer(strategy="median"))]
        if preprocessing.get("clip_quantiles"):
            steps.append(("clip", Clipper(tuple(preprocessing["clip_quantiles"]))))
        steps.append(("scale", StandardScaler()))
        branches = [("num", Pipeline(steps), num)] + _flags_branch(features)
        if "sale_month" in features:
            month = Pipeline([("float", FunctionTransformer(_to_float, feature_names_out="one-to-one")),
                              ("onehot", OneHotEncoder(categories=[MONTHS], handle_unknown="ignore"))])
            branches.append(("month", month, ["sale_month"]))
        est = LogisticRegression(solver="liblinear", class_weight=cw, max_iter=2000,
                                 random_state=seed, **params)
    elif t == "random_forest":
        # Trees need no logs, scaling or clipping: raw numbers, median-filled, plus missing flags.
        branches = [("num", Pipeline([("impute", SimpleImputer(strategy="median"))]), list(features))]
        branches += _flags_branch(features)
        est = RandomForestClassifier(class_weight=cw, random_state=seed, n_jobs=-1, **params)
    else:
        raise ValueError(f"unknown model type {t!r}")

    prep = ColumnTransformer(branches, remainder="drop", verbose_feature_names_out=True)
    return Pipeline([("prep", prep), ("model", est)])


def find_imputer(pipe) -> SimpleImputer:
    return pipe.named_steps["prep"].named_transformers_["num"].named_steps["impute"]


def suggest_params(trial, model_type: str) -> dict:
    """Optuna search spaces (A3 Part 3.7). LR 'penalty' is expressed as l1_ratio 0 (L2) or 1 (L1)."""
    if model_type == "logistic_regression":
        return {"C": trial.suggest_float("C", 1e-3, 1e2, log=True),
                "l1_ratio": trial.suggest_categorical("l1_ratio", [0.0, 1.0])}
    if model_type == "random_forest":
        mf = trial.suggest_categorical("max_features", ["sqrt", "0.5", "1.0"])
        return {"n_estimators": trial.suggest_int("n_estimators", 100, 400, step=50),
                "max_depth": trial.suggest_int("max_depth", 3, 20),
                "min_samples_leaf": trial.suggest_int("min_samples_leaf", 1, 50, log=True),
                "max_features": mf if mf == "sqrt" else float(mf)}
    return {}


def params_from_trial(model_type: str, raw: dict) -> dict:
    """Turn a study's best_params back into estimator kwargs."""
    p = dict(raw)
    if model_type == "random_forest" and p.get("max_features") not in (None, "sqrt"):
        p["max_features"] = float(p["max_features"])
    return p


def youden_threshold(y, p) -> float:
    """Cut-off that maximises TPR − FPR on out-of-fold Jan–Jun predictions (A4.md Part 1)."""
    fpr, tpr, thr = roc_curve(y, p)
    return float(min(thr[int(np.argmax(tpr - fpr))], 1.0))
