"""Score the chosen config on Jul–Dec ONCE, explain it, check drift, and save the A5 hand-off.

Usage (from assignment-4/):  python -m src.evaluate_holdout configs/c3_rf_no_month.yaml
A lock file makes a second run fail unless --force is given (and the override is recorded).
Writes results/holdout/{LOCK,metrics,shap_summary,psi}.json and artifacts/{model.joblib,metadata.json,example.json}.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.metrics import accuracy_score, brier_score_loss, precision_score, recall_score, roc_auc_score

from src import data as D
from src import features as F
from src import models as M
from src import train as T

HOLDOUT_DIR = D.ROOT / "results" / "holdout"
LOCK_FILE = HOLDOUT_DIR / "LOCK.json"
ARTIFACTS = D.ROOT / "artifacts"
MODEL_FILE = ARTIFACTS / "model.joblib"          # git-ignored (*.joblib); rebuilt by this command
METADATA_FILE = ARTIFACTS / "metadata.json"
EXAMPLE_FILE = ARTIFACTS / "example.json"
# A3 Part 2 worked example: 63-15 Everton St, 11374, sold 2025-12-08 for $1.30M.
EXAMPLE_KEY = {"zipcode": 11374, "sale_date": "2025-12-08"}


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def acquire_lock(lock: Path, config_name: str, force: bool) -> None:
    """Holdout is used once. A second run needs --force, and the lock records that it was forced."""
    if lock.exists() and not force:
        prev = json.loads(lock.read_text(encoding="utf-8"))
        sys.exit(f"Holdout already scored at {prev['scored_utc']} with {prev['config']}. "
                 "Refusing to score it again (use --force only to rebuild identical artifacts).")
    lock.parent.mkdir(parents=True, exist_ok=True)
    lock.write_text(json.dumps({"config": config_name, "scored_utc": _now(), "forced": bool(force)}, indent=2) + "\n",
                    encoding="utf-8")


def psi(expected: pd.Series, actual: pd.Series, bins: int = 10) -> float:
    """Population Stability Index on decile edges of `expected`. Copied from ../assignment-3/checks/feature_checks.py."""
    e, a = expected.dropna().to_numpy(float), actual.dropna().to_numpy(float)
    edges = np.unique(np.quantile(e, np.linspace(0, 1, bins + 1)))
    if len(edges) < 2:
        return 0.0
    edges[0], edges[-1] = -np.inf, np.inf
    pe = np.histogram(e, edges)[0] / len(e)
    pa = np.histogram(a, edges)[0] / len(a)
    pe, pa = np.clip(pe, 1e-6, None), np.clip(pa, 1e-6, None)
    return float(np.sum((pa - pe) * np.log(pa / pe)))


def _r(x) -> float:
    return round(float(x), 6)


def _scores(y, p, thr) -> dict:
    yhat = (p >= thr).astype(int)
    return {"n": int(len(y)), "share_of_1s": _r(np.mean(y)), "mean_predicted": _r(np.mean(p)),
            "roc_auc": _r(roc_auc_score(y, p)), "brier": _r(brier_score_loss(y, p)),
            "accuracy_at_threshold": _r(accuracy_score(y, yhat)),
            "precision_at_threshold": _r(precision_score(y, yhat, zero_division=0)),
            "recall_at_threshold": _r(recall_score(y, yhat))}


def _feature_frame(feats: dict) -> pd.DataFrame:
    """One row in the exact shape the saved pipeline expects (A5 builds it the same way)."""
    return pd.DataFrame([{k: (np.nan if feats[k] is None else feats[k]) for k in F.FEATURES}])


def _shap_summary(pipe, X: pd.DataFrame, seed: int) -> dict:
    import shap

    sample = X.sample(min(1000, len(X)), random_state=seed)
    Xt = pipe[:-1].transform(sample)
    names = [n.split("__", 1)[1] for n in pipe[:-1].get_feature_names_out()]
    sv = shap.TreeExplainer(pipe[-1]).shap_values(Xt)
    sv = sv[1] if isinstance(sv, list) else (sv[..., 1] if sv.ndim == 3 else sv)
    out = {}
    for j, n in enumerate(names):
        col = pd.Series(Xt[:, j])
        direction = pd.Series(sv[:, j]).corr(col, method="spearman") if col.nunique() > 1 else 0.0
        out[n] = {"mean_abs_shap": _r(np.abs(sv[:, j]).mean()),
                  "direction_spearman": _r(0.0 if pd.isna(direction) else direction)}
    return {"rows_explained": len(sample), "source": "Jul–Dec holdout sample",
            "features": dict(sorted(out.items(), key=lambda kv: -kv[1]["mean_abs_shap"]))}


def _json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, default=str) + "\n", encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("config")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args(argv)

    cfg = T.load_config(args.config)
    name, seed = cfg["name"], int(cfg["tuning"]["seed"])
    run_dir = T.RESULTS_DIR / name
    cv_metrics = json.loads((run_dir / "metrics.json").read_text(encoding="utf-8"))
    params = M.params_from_trial(cfg["model"]["type"], json.loads((run_dir / "best_params.json").read_text(encoding="utf-8")))
    thr = float(cv_metrics["threshold_youden"])      # chosen on Jan–Jun out-of-fold predictions

    table = pd.read_pickle(T.TABLE_FILE)
    dev, hold = D.split_dev_holdout(table)
    dev = dev.sort_values("sale_date", kind="stable").reset_index(drop=True)
    hold = hold.sort_values("sale_date", kind="stable").reset_index(drop=True)

    # 1. Fit on all of Jan–Jun with the tuned settings. Nothing from Jul–Dec is used here.
    pipe = M.build_pipeline(cfg["model"], cfg["features"], cfg.get("preprocessing", {}), params, seed)
    pipe.fit(dev, dev["label"])
    pipe.set_params(model__n_jobs=1)                 # single thread: predictions are bit-for-bit repeatable

    # 2. Score Jul–Dec once.
    acquire_lock(LOCK_FILE, name, args.force)
    y, p = hold["label"].to_numpy(), pipe.predict_proba(hold)[:, 1]
    repeat = D.repeat_lots_across_halves(table)
    keep = ~hold["bbl"].isin(repeat).to_numpy()
    base = M.ZipBaseline().fit(dev, dev["label"])
    pb = base.predict_proba(hold)[:, 1]
    by_month = {int(m): _scores(y[idx], p[idx], thr)
                for m, idx in hold.groupby(hold["sale_date"].dt.month).indices.items()}
    holdout = {
        "config": name, "scored_utc": _now(), "threshold": _r(thr),
        "all_rows": _scores(y, p, thr),
        "without_repeat_lots": {**_scores(y[keep], p[keep], thr), "repeat_lots": len(repeat),
                                "rows_removed": int((~keep).sum())},
        "zip_baseline": {"roc_auc": _r(roc_auc_score(y, pb)), "brier": _r(brier_score_loss(y, pb))},
        "by_month": by_month,
        "cv_reference": {"roc_auc_mean": cv_metrics["cv"]["roc_auc_mean"], "brier_mean": cv_metrics["cv"]["brier_mean"]},
    }
    _json(HOLDOUT_DIR / "metrics.json", holdout)

    # 3. Explain (A3: SHAP for the random forest) and check drift (PSI, alert above 0.2).
    if cfg["model"]["type"] == "random_forest":
        _json(HOLDOUT_DIR / "shap_summary.json", _shap_summary(pipe, hold, seed))
    drift_feats = [f for f in F.FEATURES if f != "sale_month"]   # month is the split axis (A3)
    psi_vals = {f: _r(psi(dev[f], hold[f])) for f in drift_feats}
    _json(HOLDOUT_DIR / "psi.json", {
        "psi_dev_vs_holdout": psi_vals, "alert_threshold": 0.2,
        "alerts": [f for f, v in psi_vals.items() if v > 0.2],
        "class_share": {"dev_jan_jun": {"n": len(dev), "share_of_1s": _r(dev["label"].mean())},
                        "holdout_jul_dec": {"n": len(hold), "share_of_1s": _r(hold["label"].mean())},
                        "by_month": {int(m): {"n": int(len(g)), "share_of_1s": _r(g["label"].mean())}
                                     for m, g in table.groupby(table["sale_date"].dt.month)}},
    })

    # 4. Hand-off to A5: model, metadata, one worked example.
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipe, MODEL_FILE)
    sha = hashlib.sha256(MODEL_FILE.read_bytes()).hexdigest()
    _json(METADATA_FILE, {
        "model_version": f"{name}@{datetime.now(timezone.utc).date()}",
        "config": f"configs/{name}.yaml", "model_file": "artifacts/model.joblib", "model_sha256": sha,
        "model_type": cfg["model"]["type"], "params": params,
        "training_date_range": [str(dev["sale_date"].min().date()), str(dev["sale_date"].max().date())],
        "n_train_rows": len(dev), "pluto_version": F.PLUTO_VERSION,
        "features": cfg["features"],
        "model_input": "pandas DataFrame with every column in src/features.py FEATURES; missing values as NaN",
        "threshold": _r(thr), "threshold_rule": "Youden's J on Jan–Jun out-of-fold predictions",
        "cv_roc_auc": cv_metrics["cv"]["roc_auc_mean"], "holdout_roc_auc": holdout["all_rows"]["roc_auc"],
        "sklearn_version": sklearn.__version__,
    })
    hit = hold[(hold["zipcode"] == EXAMPLE_KEY["zipcode"]) &
               (hold["sale_date"] == pd.Timestamp(EXAMPLE_KEY["sale_date"]))]
    row = (hit.sort_values("sale_price", ascending=False) if len(hit) else hold).iloc[0]
    pluto_record = {c: (None if pd.isna(row[c]) else float(row[c])) for c in F.PLUTO_INPUTS}
    feats = F.build_features(pluto_record, row["sale_date"])
    pe = float(pipe.predict_proba(_feature_frame(feats))[:, 1][0])
    _json(EXAMPLE_FILE, {
        "note": "A5 must rebuild these features and this probability exactly from raw_inputs.",
        "raw_inputs": {"bbl": int(row["bbl"]), "zipcode": int(row["zipcode"]),
                       "sale_date": str(row["sale_date"].date()), "pluto_record": pluto_record},
        "features": {k: feats[k] for k in cfg["features"]},
        "prob_above_median": pe, "above_median": bool(pe >= thr), "threshold": _r(thr),
        "actual": {"sale_price": float(row["sale_price"]), "comp_median": float(row["comp_median"]),
                   "comp_count": int(row["comp_count"]), "label": int(row["label"])},
    })

    a, w = holdout["all_rows"], holdout["without_repeat_lots"]
    print(f"{name} HOLDOUT (Jul–Dec, scored once): ROC-AUC {a['roc_auc']:.4f}  Brier {a['brier']:.4f}  "
          f"acc@{thr:.3f} {a['accuracy_at_threshold']:.4f}")
    print(f"  without {w['rows_removed']} repeat-lot rows: ROC-AUC {w['roc_auc']:.4f}  Brier {w['brier']:.4f}")
    print(f"  ZIP baseline: ROC-AUC {holdout['zip_baseline']['roc_auc']:.4f}  | CV was {cv_metrics['cv']['roc_auc_mean']:.4f}")
    print(f"  PSI: {psi_vals}")
    print(f"Wrote results/holdout/ and artifacts/ (model sha256 {sha[:12]}…)")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # Windows console: allow – and …
    sys.exit(main())
