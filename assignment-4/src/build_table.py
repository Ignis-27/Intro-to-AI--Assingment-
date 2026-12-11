"""One command rebuilds the labelled 2025 table from the raw files.

Usage (from assignment-4/):  python -m src.build_table
Writes data/processed/labelled.pkl (git-ignored) and results/build_table_counts.json (committed).
Exits 1 if any A4 reference count differs.
"""

from __future__ import annotations

import json
import sys

import pandas as pd

from src import data as D
from src import features as F

COUNTS_FILE = D.ROOT / "results" / "build_table_counts.json"
TABLE_FILE = D.PROCESSED_DIR / "labelled.pkl"
KEEP = ["bbl", "zipcode", "sale_date", "sale_price", "comp_count", "comp_median", "label"]


def raw_files_present() -> bool:
    return all((D.RAW_DIR / f).exists() for f in [*D.SALES_FILES.values(), D.PLUTO_FILE])


def build() -> tuple[pd.DataFrame, dict]:
    sales = pd.concat([D.load_sales_xlsx(D.RAW_DIR / f) for f in D.SALES_FILES.values()], ignore_index=True)
    pluto = D.load_pluto(D.RAW_DIR / D.PLUTO_FILE, F.PLUTO_INPUTS)
    eligible = D.filter_eligible(sales, pluto)
    targets = D.label_sales(eligible)
    labelled = targets[targets["label"].notna()].reset_index(drop=True)
    feats = F.build_feature_frame(labelled)
    raw_inputs = [c for c in F.PLUTO_INPUTS if c not in F.FEATURES]  # latitude/longitude are already features
    table = pd.concat([labelled[KEEP + raw_inputs], feats], axis=1)
    table["label"] = table["label"].astype(int)
    if table.columns.duplicated().any():
        raise ValueError(f"duplicate columns: {list(table.columns[table.columns.duplicated()])}")
    return table, D.compute_counts(eligible, labelled)


def main() -> int:
    if not raw_files_present():
        print(f"Raw files missing in {D.RAW_DIR}. Copy them from ../assignment-3/data/raw/.", file=sys.stderr)
        return 1
    table, counts = build()
    D.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    table.to_pickle(TABLE_FILE)
    errors = D.check_reference_counts(counts)
    COUNTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    COUNTS_FILE.write_text(json.dumps({"counts": counts, "reference": D.REFERENCE_COUNTS,
                                       "match": not errors}, indent=2) + "\n", encoding="utf-8")
    for k, v in counts.items():
        ref = D.REFERENCE_COUNTS.get(k)
        mark = "" if ref is None else ("OK" if ref == v else f"MISMATCH (expected {ref})")
        print(f"{k:28} {v!s:>8}  {mark}")
    print(f"Wrote {TABLE_FILE.relative_to(D.ROOT)} ({len(table)} rows) and {COUNTS_FILE.relative_to(D.ROOT)}")
    if errors:
        print("Reference counts differ:\n  " + "\n  ".join(errors), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # Windows console: allow ± and →
    sys.exit(main())
