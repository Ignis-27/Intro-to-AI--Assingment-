"""Run one experiment from its config: tune with Optuna on 5 monthly Jan–Jun folds, save results.

Usage (from assignment-4/):  python -m src.train configs/c1_lr.yaml [configs/c2_rf.yaml ...]
Writes results/<name>/{config.yaml, metrics.json, best_params.json, trials.json}.
Never reads Jul–Dec: the holdout rows are dropped before anything else happens.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import optuna
import pandas as pd
import sklearn
import yaml
from sklearn.metrics import brier_score_loss, roc_auc_score

from src import cv, models as M
from src.data import ROOT, split_dev_holdout
from src.features import FEATURES

MODEL_TYPES = {"zip_baseline", "logistic_regression", "random_forest"}
META_KEYS = {"name", "description", "changes_from", "one_change", "expected"}
TABLE_FILE = ROOT / "data" / "processed" / "labelled.pkl"
RESULTS_DIR = ROOT / "results"


def load_config(path) -> dict:
    cfg = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if cfg["model"]["type"] not in MODEL_TYPES:
        raise ValueError(f"{path}: unknown model type {cfg['model']['type']!r}")
    bad = set(cfg.get("features", [])) - set(FEATURES)
    if bad:
        raise ValueError(f"{path}: unknown features {sorted(bad)}")
    return cfg


def _flatten(d: dict, prefix="") -> dict:
    out = {}
    for k, v in d.items():
        key = f"{prefix}{k}"
        if isinstance(v, dict):
            out.update(_flatten(v, key + "."))
        else:
            out[key] = v
    return out


def config_diff(a: dict, b: dict) -> list[str]:
    """Paths whose values differ, ignoring the description keys."""
    fa = _flatten({k: v for k, v in a.items() if k not in META_KEYS})
    fb = _flatten({k: v for k, v in b.items() if k not in META_KEYS})
    return sorted(k for k in fa.keys() | fb.keys() if fa.get(k) != fb.get(k))


def _r(x: float) -> float:
    return round(float(x), 6)


def _evaluate(cfg, params, dev, folds, seed):
    """Fit on each fold's training months, score its validation month."""
    y = dev["label"].to_numpy()
    per_fold, oof_y, oof_p = [], [], []
    for tr, va in folds:
        pipe = M.build_pipeline(cfg["model"], cfg["features"], cfg.get("preprocessing", {}), params, seed)
        pipe.fit(dev.iloc[tr], y[tr])
        p = pipe.predict_proba(dev.iloc[va])[:, 1]
        per_fold.append({"val_month": int(dev.iloc[va[0]]["sale_date"].month), "n_train": len(tr),
                         "n_val": len(va), "roc_auc": _r(roc_auc_score(y[va], p)),
                         "brier": _r(brier_score_loss(y[va], p))})
        oof_y.append(y[va]); oof_p.append(p)
    return per_fold, np.concatenate(oof_y), np.concatenate(oof_p)


def run(cfg: dict, table: pd.DataFrame, out_dir: Path | None = None, n_trials: int | None = None) -> dict:
    dev, _ = split_dev_holdout(table)          # holdout discarded here; nothing below can see it
    dev = dev.sort_values("sale_date", kind="stable").reset_index(drop=True)
    folds = cv.monthly_folds(dev)
    seed = int(cfg.get("tuning", {}).get("seed", 42))
    mtype = cfg["model"]["type"]

    trials_log, best_params = [], {}
    if mtype != "zip_baseline":
        n = int(n_trials or cfg["tuning"]["n_trials"])
        optuna.logging.set_verbosity(optuna.logging.WARNING)
        study = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=seed))

        def objective(trial):
            per_fold, _, _ = _evaluate(cfg, M.suggest_params(trial, mtype), dev, folds, seed)
            return float(np.mean([f["roc_auc"] for f in per_fold]))

        study.optimize(objective, n_trials=n)
        best_params = M.params_from_trial(mtype, study.best_params)
        trials_log = [{"number": t.number, "params": t.params, "cv_roc_auc": _r(t.value)}
                      for t in study.trials]

    per_fold, oof_y, oof_p = _evaluate(cfg, best_params, dev, folds, seed)
    thr = M.youden_threshold(oof_y, oof_p)
    aucs = [f["roc_auc"] for f in per_fold]
    metrics = {
        "name": cfg["name"], "model": mtype, "one_change": cfg.get("one_change"),
        "changes_from": cfg.get("changes_from"), "features": cfg["features"],
        "n_dev_rows": len(dev), "dev_date_range": [str(dev["sale_date"].min().date()), str(dev["sale_date"].max().date())],
        "cv": {"roc_auc_mean": _r(np.mean(aucs)), "roc_auc_std": _r(np.std(aucs)),
               "brier_mean": _r(np.mean([f["brier"] for f in per_fold])),
               "oof_roc_auc": _r(roc_auc_score(oof_y, oof_p)), "per_fold": per_fold},
        "threshold_youden": _r(thr),
        "oof_accuracy_at_threshold": _r(np.mean((oof_p >= thr) == oof_y)),
        "best_params": best_params, "n_trials": len(trials_log),
        "versions": {"sklearn": sklearn.__version__, "optuna": optuna.__version__},
        "run_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
    }
    if out_dir is not None:
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "config.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True), encoding="utf-8")
        for fname, obj in [("metrics.json", metrics), ("best_params.json", best_params), ("trials.json", trials_log)]:
            (out_dir / fname).write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")
    return metrics


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("configs", nargs="+")
    ap.add_argument("--n-trials", type=int, default=None, help="override for quick checks only")
    args = ap.parse_args(argv)
    if not TABLE_FILE.exists():
        print("No table. Run: python -m src.build_table", file=sys.stderr)
        return 1
    table = pd.read_pickle(TABLE_FILE)
    for path in args.configs:
        cfg = load_config(path)
        out = RESULTS_DIR / cfg["name"]
        m = run(cfg, table, out_dir=out, n_trials=args.n_trials)
        print(f"{cfg['name']:18} CV ROC-AUC {m['cv']['roc_auc_mean']:.4f} ± {m['cv']['roc_auc_std']:.4f}"
              f"  Brier {m['cv']['brier_mean']:.4f}  cut-off {m['threshold_youden']:.3f}  -> {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # Windows console: allow ± and →
    sys.exit(main())
