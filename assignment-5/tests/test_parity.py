"""Feature parity: serving must build exactly the features (and probability) A4 trained/scored with.

example.json is the A4 Part 5 hand-off: raw PLUTO inputs + sale date -> features -> probability.
"""

import hashlib
import json
from datetime import date
from pathlib import Path

import pytest

from app import settings
from app.features import FEATURES, build_features

A4_FEATURES = settings.ROOT.parent / "assignment-4" / "src" / "features.py"


def test_features_module_is_an_unchanged_copy_of_a4():
    """One feature module, not a second version: app/features.py must equal A4's byte for byte."""
    if not A4_FEATURES.exists():
        pytest.skip("../assignment-4 not present (e.g. inside the Docker image)")
    ours = (settings.ROOT / "app" / "features.py").read_bytes()
    assert hashlib.sha256(ours).hexdigest() == hashlib.sha256(A4_FEATURES.read_bytes()).hexdigest()


def test_example_features_match_a4(example):
    raw = example["raw_inputs"]
    feats = build_features(raw["pluto_record"], raw["sale_date"])
    for k, v in example["features"].items():
        assert feats[k] == v, k                       # exact equality, not approx


def test_example_probability_and_class_match_a4(example, predictor):
    raw = example["raw_inputs"]
    prob = predictor.predict_proba(build_features(raw["pluto_record"], raw["sale_date"]))
    assert prob == example["prob_above_median"]
    assert (prob >= predictor.threshold) is example["above_median"]
    assert predictor.threshold == example["threshold"]


def test_serving_path_from_imported_lot_matches_a4(example, service):
    """Full serving path: address -> imported lot (not raw file) -> features -> prob, same as A4."""
    raw = example["raw_inputs"]
    p = service.predict("63-15 Everton Street, Queens, NY 11374", date.fromisoformat(raw["sale_date"]))
    assert p.bbl == raw["bbl"] and p.zipcode == raw["zipcode"]
    for k, v in example["features"].items():
        assert p.features[k] == v, k
    assert p.prob == example["prob_above_median"]
    assert p.above_median is example["above_median"]


def test_model_input_has_all_a4_columns_in_order(predictor):
    df = predictor.frame({"age_at_sale": 1.0})
    assert list(df.columns) == FEATURES
    assert df.isna().sum().sum() == len(FEATURES) - 1   # missing -> NaN, imputed inside the pipeline


def test_model_file_matches_metadata_sha256(predictor):
    meta = json.loads(Path(settings.metadata_path()).read_text(encoding="utf-8"))
    from app.model import sha256_of
    assert sha256_of(settings.model_path()) == meta["model_sha256"]


def test_tampered_model_is_refused(tmp_path):
    from app.model import ModelIntegrityError, Predictor
    fake = tmp_path / "model.joblib"
    fake.write_bytes(b"not the model")
    with pytest.raises(ModelIntegrityError):
        Predictor.load(fake, settings.metadata_path())
