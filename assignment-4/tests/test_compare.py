"""compare.py only tabulates experiment runs, not the holdout folder."""
import json

from src import compare as C


def test_rows_skip_holdout_metrics(tmp_path):
    (tmp_path / "c1_lr").mkdir()
    (tmp_path / "c1_lr" / "metrics.json").write_text(json.dumps({"name": "c1_lr", "cv": {"roc_auc_mean": 0.7}}))
    (tmp_path / "holdout").mkdir()
    (tmp_path / "holdout" / "metrics.json").write_text(json.dumps({"config": "c3", "all_rows": {}}))
    assert [m["name"] for m in C.rows(tmp_path)] == ["c1_lr"]
