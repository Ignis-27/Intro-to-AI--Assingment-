"""Import PLUTO lots: extract (raw zip/CSV) -> validate (contract.py) -> load (upsert into Parquet).

Run from assignment-5/:
    .venv\\Scripts\\python -m app.etl                                         # the PLUTO 24v2 zip
    .venv\\Scripts\\python -m app.etl --source tests\\fixtures\\bad_records.csv  # demo: contract-breaking rows

Rerunnable: the clean table is keyed by BBL. New valid rows replace existing rows with the same BBL
(upsert), so importing the same source twice leaves the row count unchanged. Rejected rows never reach
the clean table; each run rewrites the rejects file with a reason per row.
Writes are atomic (temp file + rename), so a failed run leaves the previous table intact.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from . import settings
from .contract import CLEAN_SCHEMA, RAW_COLUMNS, validate
from .features import PLUTO_VERSION


def extract(path: Path) -> pd.DataFrame:
    """Read the source as strings (so the contract sees what was really there), Queens rows only."""
    kw = dict(dtype=str, keep_default_na=False, usecols=lambda c: c.strip().lower() in RAW_COLUMNS)
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as z:
            csvs = [n for n in z.namelist() if n.lower().endswith(".csv")]
            if len(csvs) != 1:
                raise ValueError(f"expected exactly one .csv in {path.name}, found {csvs}")
            with z.open(csvs[0]) as f:
                df = pd.read_csv(f, **kw)
    else:
        df = pd.read_csv(path, **kw)
    df.columns = [c.strip().lower() for c in df.columns]
    df = df.replace("", pd.NA)
    return df[df["borough"].astype("string").str.strip().str.upper() == "QN"].reset_index(drop=True)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _atomic_write(path: Path, write) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    write(tmp)
    os.replace(tmp, path)


def load(clean: pd.DataFrame, lots_path: Path) -> pd.DataFrame:
    """Upsert by BBL into the Parquet table. Returns the full table that was written."""
    if lots_path.exists():
        existing = pd.read_parquet(lots_path).astype(CLEAN_SCHEMA)
        combined = pd.concat([existing, clean], ignore_index=True)
    else:
        combined = clean
    table = (combined.drop_duplicates("bbl", keep="last")
             .sort_values("bbl", kind="stable").reset_index(drop=True).astype(CLEAN_SCHEMA))
    _atomic_write(lots_path, lambda p: table.to_parquet(p, index=False))
    return table


def run(sources: list[Path], lots_path: Path, rejects_path: Path,
        pluto_version: str = PLUTO_VERSION) -> dict:
    run_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    cleans, rejects, rows_in = [], [], 0
    for src in sources:
        raw = extract(src)
        rows_in += len(raw)
        clean, rej = validate(raw, pluto_version)
        rej.insert(0, "source", src.name)
        rej.insert(0, "run_at", run_at)
        cleans.append(clean)
        rejects.append(rej)
    new = pd.concat(cleans, ignore_index=True).drop_duplicates("bbl", keep="last")
    before = len(pd.read_parquet(lots_path, columns=["bbl"])) if lots_path.exists() else 0
    table = load(new, lots_path)
    rej_all = pd.concat(rejects, ignore_index=True)
    _atomic_write(rejects_path, lambda p: rej_all.to_csv(p, index=False))
    summary = {
        "run_at": run_at,
        "sources": [{"file": s.name, "sha256": _sha256(s)} for s in sources],
        "pluto_version": pluto_version,
        "rows_read": rows_in,
        "rows_valid": int(len(new)),
        "rows_rejected": int(len(rej_all)),
        "table_rows_before": before,
        "table_rows_after": int(len(table)),
        "lots_path": str(lots_path),
        "rejects_path": str(rejects_path),
    }
    _atomic_write(lots_path.with_name("manifest.json"),
                  lambda p: p.write_text(json.dumps(summary, indent=2), encoding="utf-8"))
    return summary


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Import PLUTO lots into the clean Parquet table.")
    ap.add_argument("--source", action="append", type=Path,
                    help="PLUTO zip or CSV (repeatable). Default: data/raw/nyc_pluto_24v2_csv.zip")
    ap.add_argument("--pluto-version", default=PLUTO_VERSION)
    args = ap.parse_args(argv)
    sources = args.source or [settings.raw_pluto_path()]
    summary = run(sources, settings.lots_path(), settings.rejects_path(), args.pluto_version)
    print(json.dumps(summary, indent=2))
    if summary["rows_rejected"]:
        rej = pd.read_csv(settings.rejects_path())
        print(f"\n{len(rej)} rejected rows (first 10) -> {settings.rejects_path()}")
        print(rej[["source", "bbl", "address", "reason"]].head(10).to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
