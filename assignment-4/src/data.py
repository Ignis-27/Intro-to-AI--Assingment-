"""Raw files -> eligible sales -> PLUTO join -> labels, plus splits and reference counts.

Copied (not imported) from ../assignment-3/checks/data_checks.py, per the per-assignment isolation rule:
  normalize_columns, make_bbl, _code, category_code, parse_price, valid_zip, find_header_row,
  prepare_sales, load_sales_xlsx, _read_pluto_csv, load_pluto, filter_eligible, label_sales  (unchanged logic)
New in A4: split_dev_holdout, repeat_lots_across_halves, compute_counts, REFERENCE_COUNTS, check_reference_counts.
Terms: ../GLOSSARY.md.
"""

from __future__ import annotations

import re
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"

SALES_FILES = {2024: "2024_queens.xlsx", 2025: "2025_queens.xlsx"}
PLUTO_FILE = "nyc_pluto_24v2_csv.zip"

ELIGIBLE_CATEGORIES = {"01", "02", "03"}
MIN_PRICE = 10_000
MIN_COMPS = 20
WINDOW_MONTHS = 12
TARGET_YEAR = 2025
HOLDOUT_START = pd.Timestamp("2025-07-01")  # Jul–Dec 2025 is the holdout; everything before is dev

# A4 brief, Part 2 reference counts. Shares are compared rounded to 3 decimals (54.1%, 53.1%).
REFERENCE_COUNTS = {
    "eligible_2025": 7908,
    "labelled": 7894,
    "dev_rows": 3750,
    "dev_share": 0.541,
    "holdout_rows": 4144,
    "holdout_share": 0.531,
}


# ---------- parsing helpers (copied from A3) ----------

def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [re.sub(r"\s+", " ", str(c)).strip().upper() for c in df.columns]
    return df


def make_bbl(borough, block, lot):
    return borough * 10**9 + block * 10**4 + lot


def _code(v) -> str | None:
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return None
    m = re.match(r"^\s*(\d{1,2})\b", str(v))
    return m.group(1).zfill(2) if m else None


def category_code(s: pd.Series) -> pd.Series:
    """'01 ONE FAMILY DWELLINGS' -> '01'; missing/unparseable -> None."""
    return pd.Series([_code(v) for v in s], index=s.index, dtype="object")


def parse_price(s: pd.Series) -> pd.Series:
    cleaned = s.map(lambda v: re.sub(r"[\$,\s]", "", str(v)) if v is not None else "")
    return pd.to_numeric(cleaned, errors="coerce").astype(float)


def valid_zip(s: pd.Series) -> pd.Series:
    num = pd.to_numeric(s, errors="coerce")
    return (num.notna() & (num == num.round()) & num.between(10_000, 99_999)).astype(bool)


def find_header_row(raw: pd.DataFrame) -> int:
    for i, row in raw.iterrows():
        cells = {re.sub(r"\s+", " ", str(v)).strip().upper() for v in row if pd.notna(v)}
        if {"BOROUGH", "SALE PRICE"} <= cells:
            return int(i)
    raise ValueError("No header row containing BOROUGH and SALE PRICE found")


# ---------- loaders (copied from A3) ----------

def prepare_sales(df: pd.DataFrame) -> pd.DataFrame:
    df = normalize_columns(df)
    df = df.dropna(how="all")
    num = {c: pd.to_numeric(df[c], errors="coerce") for c in ("BOROUGH", "BLOCK", "LOT")}
    df["bbl"] = make_bbl(num["BOROUGH"], num["BLOCK"], num["LOT"]).astype("Int64")
    df["category_code"] = category_code(df["BUILDING CLASS CATEGORY"])
    df["sale_price"] = parse_price(df["SALE PRICE"])
    df["sale_date"] = pd.to_datetime(df["SALE DATE"], errors="coerce")
    return df.reset_index(drop=True)


def load_sales_xlsx(path: Path) -> pd.DataFrame:
    raw = pd.read_excel(path, header=None)
    h = find_header_row(raw)
    df = raw.iloc[h + 1 :].copy()
    df.columns = raw.iloc[h].tolist()
    return prepare_sales(df)


def _read_pluto_csv(path: Path, **kw) -> pd.DataFrame:
    """Read the single .csv inside a PLUTO zip (which also ships PDFs), or a plain CSV."""
    if path.suffix.lower() != ".zip":
        return pd.read_csv(path, **kw)
    with zipfile.ZipFile(path) as z:
        csvs = [n for n in z.namelist() if n.lower().endswith(".csv")]
        if len(csvs) != 1:
            raise ValueError(f"Expected exactly one .csv in {path.name}, found {csvs}")
        with z.open(csvs[0]) as f:
            return pd.read_csv(f, **kw)


def load_pluto(path: Path, usecols: list[str]) -> pd.DataFrame:
    all_cols = list(_read_pluto_csv(path, nrows=0).columns)
    cols = [c for c in dict.fromkeys(["borough", "bbl", "zipcode", *usecols]) if c in all_cols]
    missing = set(usecols) - set(cols)
    if missing:
        raise ValueError(f"PLUTO is missing columns {sorted(missing)}")
    df = _read_pluto_csv(path, usecols=cols, low_memory=False)
    df = df[df["borough"].astype(str).str.strip().str.upper() == "QN"].copy()
    df["bbl"] = pd.to_numeric(df["bbl"], errors="coerce").round().astype("Int64")
    return df.dropna(subset=["bbl"]).reset_index(drop=True)


# ---------- core logic (copied from A3) ----------

def filter_eligible(sales: pd.DataFrame, pluto: pd.DataFrame) -> pd.DataFrame:
    s = sales[sales["category_code"].isin(ELIGIBLE_CATEGORIES)]
    s = s[s["sale_price"] >= MIN_PRICE]
    s = s.dropna(subset=["bbl", "sale_date"]).copy()
    s["bbl"] = s["bbl"].astype("int64")
    p = pluto.drop_duplicates("bbl").copy()
    p["bbl"] = p["bbl"].astype("int64")
    p = p.rename(columns={c: f"pluto_{c}" for c in p.columns if c in s.columns and c != "bbl"})
    m = s.merge(p, on="bbl", how="inner")
    m = m[valid_zip(m["zipcode"])].copy()
    m["zipcode"] = pd.to_numeric(m["zipcode"]).astype("int64")
    return m.reset_index(drop=True)


def label_sales(eligible: pd.DataFrame, target_year: int = TARGET_YEAR,
                min_comps: int = MIN_COMPS, months: int = WINDOW_MONTHS) -> pd.DataFrame:
    """Label each target-year sale vs same-ZIP eligible sales in [date - months, date - 1 day]."""
    df = eligible.sort_values("sale_date", kind="stable").reset_index(drop=True)
    targets = df[df["sale_date"].dt.year == target_year].copy()
    counts = pd.Series(0, index=targets.index, dtype="int64")
    medians = pd.Series(np.nan, index=targets.index, dtype=float)
    for z, grp in df.groupby("zipcode", sort=False):
        dates = grp["sale_date"].to_numpy()
        prices = grp["sale_price"].to_numpy(dtype=float)
        for idx in targets.index[targets["zipcode"] == z]:
            d = targets.at[idx, "sale_date"]
            lo = np.searchsorted(dates, np.datetime64(d - pd.DateOffset(months=months)), "left")
            hi = np.searchsorted(dates, np.datetime64(d), "left")  # excludes same-day sales
            counts[idx] = hi - lo
            if hi > lo:
                medians[idx] = float(np.median(prices[lo:hi]))
    targets["comp_count"] = counts
    targets["comp_median"] = medians
    ok = targets["comp_count"] >= min_comps
    targets["label"] = np.where(ok, (targets["sale_price"] > targets["comp_median"]).astype(float), np.nan)
    return targets.reset_index(drop=True)


# ---------- A4 additions ----------

def split_dev_holdout(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Dev = Jan–Jun 2025, holdout = Jul–Dec 2025. Time-ordered, never random."""
    is_hold = df["sale_date"] >= HOLDOUT_START
    return df[~is_hold].copy(), df[is_hold].copy()


def repeat_lots_across_halves(df: pd.DataFrame) -> set[int]:
    """Lots (bbl) with a labelled sale in both Jan–Jun and Jul–Dec (A3 Part 2: 159 lots)."""
    dev, hold = split_dev_holdout(df)
    return {int(b) for b in set(dev["bbl"]) & set(hold["bbl"])}


def compute_counts(eligible: pd.DataFrame, labelled: pd.DataFrame) -> dict:
    dev, hold = split_dev_holdout(labelled)
    return {
        "eligible_2025": int((eligible["sale_date"].dt.year == TARGET_YEAR).sum()),
        "labelled": int(len(labelled)),
        "dev_rows": int(len(dev)),
        "dev_share": round(float(dev["label"].mean()), 3),
        "holdout_rows": int(len(hold)),
        "holdout_share": round(float(hold["label"].mean()), 3),
        "repeat_lots_across_halves": len(repeat_lots_across_halves(labelled)),
    }


def check_reference_counts(counts: dict) -> list[str]:
    """Empty list = all A4 reference counts match. Otherwise one message per mismatch."""
    return [f"{k}: expected {v}, got {counts.get(k)}"
            for k, v in REFERENCE_COUNTS.items() if counts.get(k) != v]
