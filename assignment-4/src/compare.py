"""Collect results/*/metrics.json into one table (A4.md Part 4.1).

Usage (from assignment-4/):  python -m src.compare     -> prints and writes results/summary.md
"""

from __future__ import annotations

import json
import sys

from src.data import ROOT

RESULTS_DIR = ROOT / "results"


def rows(results_dir=RESULTS_DIR) -> list[dict]:
    """Experiment runs only: results/holdout/metrics.json has no CV scores, so it is skipped."""
    out = []
    for p in sorted(results_dir.glob("*/metrics.json")):
        m = json.loads(p.read_text(encoding="utf-8"))
        if "cv" in m:
            out.append(m)
    return out


def to_markdown(ms: list[dict]) -> str:
    lines = ["| Run | Model | Changes from | One change | CV ROC-AUC (mean ± sd) | CV Brier | Cut-off |",
             "|---|---|---|---|---|---|---|"]
    for m in ms:
        c = m["cv"]
        lines.append(f"| `{m['name']}` | {m['model']} | {m.get('changes_from') or '—'} | {m.get('one_change') or '—'} "
                     f"| {c['roc_auc_mean']:.4f} ± {c['roc_auc_std']:.4f} | {c['brier_mean']:.4f} | {m['threshold_youden']:.3f} |")
    lines.append("")
    lines.append("Per-fold ROC-AUC (validation month 2→6):")
    lines.append("")
    for m in ms:
        lines.append(f"- `{m['name']}`: " + ", ".join(f"{f['roc_auc']:.3f}" for f in m["cv"]["per_fold"]))
    return "\n".join(lines) + "\n"


def main() -> int:
    ms = rows()
    if not ms:
        print("No results yet. Run: python -m src.train configs/*.yaml", file=sys.stderr)
        return 1
    md = to_markdown(ms)
    (RESULTS_DIR / "summary.md").write_text("# CV results (Jan–Jun only)\n\n" + md, encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # Windows console: allow ± and →
    sys.exit(main())
