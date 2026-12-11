"""Holdout lock (used once), PSI, and the A5 hand-off artifacts."""
import json

import joblib
import numpy as np
import pandas as pd
import pytest

from src import evaluate_holdout as H
from src import features as F


# ---------- holdout lock ----------

def test_lock_refuses_second_run_without_force(tmp_path):
    lock = tmp_path / "LOCK.json"
    H.acquire_lock(lock, "c3_rf_no_month", force=False)
    assert json.loads(lock.read_text())["config"] == "c3_rf_no_month"
    with pytest.raises(SystemExit):
        H.acquire_lock(lock, "c3_rf_no_month", force=False)
    H.acquire_lock(lock, "c3_rf_no_month", force=True)       # explicit override is allowed and logged
    assert json.loads(lock.read_text())["forced"] is True


# ---------- PSI (copied from A3) ----------

def test_psi_zero_for_same_distribution_and_large_for_shift():
    rng = np.random.default_rng(0)
    a = pd.Series(rng.normal(0, 1, 5000))
    assert H.psi(a, a) == pytest.approx(0.0, abs=1e-9)
    assert H.psi(a, a + 2) > 0.2


# ---------- A5 hand-off: runs only once the artifacts exist ----------

needs_artifacts = pytest.mark.skipif(not H.MODEL_FILE.exists(), reason="holdout not scored yet")


@needs_artifacts
def test_metadata_has_what_a5_needs():
    meta = json.loads(H.METADATA_FILE.read_text(encoding="utf-8"))
    for k in ["model_version", "training_date_range", "pluto_version", "features", "threshold"]:
        assert k in meta
    assert meta["pluto_version"] == "24v2"
    assert meta["training_date_range"][1] < "2025-07-01"
    assert all(f in F.FEATURES for f in meta["features"])


@needs_artifacts
def test_model_loads_and_example_reproduces_exactly():
    meta = json.loads(H.METADATA_FILE.read_text(encoding="utf-8"))
    ex = json.loads(H.EXAMPLE_FILE.read_text(encoding="utf-8"))
    model = joblib.load(H.MODEL_FILE)
    feats = F.build_features(ex["raw_inputs"]["pluto_record"], ex["raw_inputs"]["sale_date"])
    assert {k: feats[k] for k in meta["features"]} == ex["features"]
    X = pd.DataFrame([{k: (np.nan if feats[k] is None else feats[k]) for k in F.FEATURES}])
    p = float(model.predict_proba(X)[:, 1][0])
    assert p == ex["prob_above_median"]
    assert (p >= meta["threshold"]) == ex["above_median"]
