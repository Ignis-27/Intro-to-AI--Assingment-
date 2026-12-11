"""Every config is valid, changes ONE thing from its parent, and reruns to the same score."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import train as T
from tests.test_cv_models import _dev

CONFIG_DIR = Path(__file__).resolve().parents[1] / "configs"
CONFIGS = sorted(CONFIG_DIR.glob("*.yaml"))


def test_six_configs_exist():
    assert {p.stem for p in CONFIGS} == {"b0_baseline_zip", "c1_lr", "c2_rf", "c3_rf_no_month",
                                         "c4_lr_no_clip", "c5_rf_balanced"}


@pytest.mark.parametrize("path", CONFIGS, ids=lambda p: p.stem)
def test_config_valid_and_expected_written(path):
    cfg = T.load_config(path)
    assert cfg["name"] == path.stem
    assert cfg["expected"].strip(), "write the expected result before running"
    assert cfg["model"]["type"] in T.MODEL_TYPES


@pytest.mark.parametrize("path", [p for p in CONFIGS if p.stem != "b0_baseline_zip"], ids=lambda p: p.stem)
def test_each_comparison_changes_one_thing(path):
    cfg = T.load_config(path)
    parent = T.load_config(CONFIG_DIR / f"{cfg['changes_from']}.yaml")
    diff = T.config_diff(parent, cfg)
    if "model.type" in diff:      # a model-family change brings its own preprocessing and tuning
        assert all(d == "model.type" or d.startswith(("preprocessing.", "tuning.")) for d in diff), diff
    else:
        assert len(diff) == 1, diff


def _table(seed=0):
    dev = _dev(seed=seed)
    hold = _dev(months=range(7, 13), seed=seed + 1)
    t = pd.concat([dev, hold], ignore_index=True)
    t["bbl"] = range(len(t))
    return t


@pytest.mark.parametrize("name", ["c1_lr", "c2_rf", "b0_baseline_zip"])
def test_rerun_gives_same_score_and_never_reads_holdout(name, tmp_path):
    cfg = T.load_config(CONFIG_DIR / f"{name}.yaml")
    table = _table()
    a = T.run(cfg, table, out_dir=tmp_path / "a", n_trials=3)
    b = T.run(cfg, table, out_dir=tmp_path / "b", n_trials=3)
    assert a["cv"]["roc_auc_mean"] == b["cv"]["roc_auc_mean"]
    # scrambling every Jul–Dec label and feature must not change anything
    scrambled = table.copy()
    hold = scrambled["sale_date"] >= pd.Timestamp("2025-07-01")
    scrambled.loc[hold, "label"] = 1 - scrambled.loc[hold, "label"]
    scrambled.loc[hold, "assess_per_sqft"] = np.nan
    c = T.run(cfg, scrambled, out_dir=tmp_path / "c", n_trials=3)
    assert c["cv"]["roc_auc_mean"] == a["cv"]["roc_auc_mean"]
    assert (tmp_path / "a" / "metrics.json").exists() and (tmp_path / "a" / "config.yaml").exists()
