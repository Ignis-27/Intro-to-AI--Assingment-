"""Read-only evidence for A3: PLUTO columns, eligible sales, labels, share of 1s.

Usage (from assignment-3/):  python -m checks.data_checks
Reads data/raw/ and writes evidence/data_check_summary.{json,md}. Trains nothing.
Definitions follow ../GLOSSARY.md.
"""

from __future__ import annotations

import json
import re
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
EVIDENCE_DIR = ROOT / "evidence"

SALES_FILES = {2024: "2024_queens.xlsx", 2025: "2025_queens.xlsx"}
PLUTO_FILE = "nyc_pluto_24v2_csv.zip"

QUEENS_BOROUGH_CODE = 4
ELIGIBLE_CATEGORIES = {"01", "02", "03"}
MIN_PRICE = 10_000
MIN_COMPS = 20
WINDOW_MONTHS = 12
TARGET_YEAR = 2025

# Candidate PLUTO columns to verify for Part 4. Edit this list to match your features.
CANDIDATE_PLUTO_COLUMNS = [
    "zipcode", "lotarea", "bldgarea", "resarea", "yearbuilt", "yearalter1", "numfloors",
    "numbldgs", "unitsres", "unitstotal", "lotfront", "lotdepth", "bldgfront", "bldgdepth",
    "bldgclass", "landuse", "assesstot", "assessland", "builtfar", "residfar", "latitude",
    "longitude", "histdist", "proxcode", "irrlotcode", "lottype", "bsmtcode",
]
NUMERIC_PROFILE_COLUMNS = ["lotarea", "bldgarea", "yearbuilt", "numfloors", "unitsres", "assesstot"]


# ---------- parsing helpers ----------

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


def check_columns(available, wanted) -> tuple[list[str], list[str]]:
    avail = set(available)
    return [c for c in wanted if c in avail], [c for c in wanted if c not in avail]


# ---------- loaders ----------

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


def load_pluto(path: Path, usecols: list[str]) -> tuple[pd.DataFrame, list[str]]:
    all_cols = list(_read_pluto_csv(path, nrows=0).columns)
    cols = [c for c in dict.fromkeys(["borough", "bbl", "zipcode", *usecols]) if c in all_cols]
    df = _read_pluto_csv(path, usecols=cols, low_memory=False)
    df = df[df["borough"].astype(str).str.strip().str.upper() == "QN"].copy()
    df["bbl"] = pd.to_numeric(df["bbl"], errors="coerce").round().astype("Int64")
    return df.dropna(subset=["bbl"]).reset_index(drop=True), all_cols


# ---------- core logic ----------

def filter_eligible(sales: pd.DataFrame, pluto: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    stats = {"total_sales": int(len(sales))}
    s = sales[sales["category_code"].isin(ELIGIBLE_CATEGORIES)]
    stats["after_category_filter"] = int(len(s))
    s = s[s["sale_price"] >= MIN_PRICE]
    stats["after_price_filter"] = int(len(s))
    s = s.dropna(subset=["bbl", "sale_date"]).copy()
    s["bbl"] = s["bbl"].astype("int64")
    p = pluto.drop_duplicates("bbl").copy()
    p["bbl"] = p["bbl"].astype("int64")
    p = p.rename(columns={c: f"pluto_{c}" for c in p.columns if c in s.columns and c != "bbl"})
    m = s.merge(p, on="bbl", how="inner")
    stats["after_pluto_match"] = int(len(m))
    m = m[valid_zip(m["zipcode"])].copy()
    m["zipcode"] = pd.to_numeric(m["zipcode"]).astype("int64")
    stats["eligible"] = int(len(m))
    return m.reset_index(drop=True), stats


def label_sales(eligible: pd.DataFrame, target_year: int = TARGET_YEAR,
                min_comps: int = MIN_COMPS, months: int = WINDOW_MONTHS) -> pd.DataFrame:
    """Label each target-year sale vs same-ZIP eligible sales in [date - months, date - 1 day]."""
    df = eligible.sort_values("sale_date").reset_index(drop=True)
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


def _share(labels: pd.Series):
    labels = labels.dropna()
    return None if labels.empty else round(float(labels.mean()), 4)


def summarize_labels(labeled: pd.DataFrame) -> dict:
    has = labeled["label"].notna()
    month = labeled["sale_date"].dt.month
    dev, hold = labeled[has & (month <= 6)], labeled[has & (month >= 7)]
    repeat = labeled.loc[has, "bbl"].value_counts()
    return {
        "target_sales": int(len(labeled)),
        "labeled": int(has.sum()),
        "skipped_lt_min_comps": int((~has).sum()),
        "share_of_1s": _share(labeled["label"]),
        "dev_jan_jun": {"labeled": int(len(dev)), "share_of_1s": _share(dev["label"])},
        "holdout_jul_dec": {"labeled": int(len(hold)), "share_of_1s": _share(hold["label"])},
        "lots_with_repeat_labeled_sales": int((repeat > 1).sum()),
    }


def profile_numeric(df: pd.DataFrame, cols: list[str]) -> dict:
    out = {}
    for c in cols:
        if c not in df.columns:
            continue
        v = pd.to_numeric(df[c], errors="coerce")
        q = v.quantile([0.01, 0.5, 0.99])
        out[c] = {
            "nulls": int(v.isna().sum()), "zeros": int((v == 0).sum()),
            "min": _num(v.min()), "p01": _num(q[0.01]), "median": _num(q[0.5]),
            "p99": _num(q[0.99]), "max": _num(v.max()),
        }
    return out


def _num(x):
    return None if pd.isna(x) else round(float(x), 2)


# ---------- report ----------

def build_summary(raw_dir: Path = RAW_DIR) -> dict:
    missing = [f for f in [*SALES_FILES.values(), PLUTO_FILE] if not (raw_dir / f).exists()]
    if missing:
        raise FileNotFoundError(f"Missing in {raw_dir}: {missing}. Run: python -m checks.download_data")

    sales_by_year = {y: load_sales_xlsx(raw_dir / f) for y, f in SALES_FILES.items()}
    sales = pd.concat(sales_by_year.values(), ignore_index=True)
    sales_columns = [c for c in sales_by_year[TARGET_YEAR].columns if c.isupper()]

    pluto, pluto_cols = load_pluto(raw_dir / PLUTO_FILE, CANDIDATE_PLUTO_COLUMNS)
    present, absent = check_columns(pluto_cols, CANDIDATE_PLUTO_COLUMNS)

    eligible, elig_stats = filter_eligible(sales, pluto)
    labeled = label_sales(eligible)
    return {
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
        "definitions": {
            "eligible_categories": sorted(ELIGIBLE_CATEGORIES), "min_price": MIN_PRICE,
            "min_comps": MIN_COMPS, "window_months": WINDOW_MONTHS,
            "window": "[sale_date - 12 months, sale_date - 1 day], same ZIP, eligible 2024+2025 sales",
            "label": "1 if price > comparison median else 0",
        },
        "sales_rows_by_year": {str(y): int(len(d)) for y, d in sales_by_year.items()},
        "sales_workbook_columns": sales_columns,
        "pluto": {
            "queens_lots": int(len(pluto)), "total_columns": len(pluto_cols),
            "candidate_columns_present": present, "candidate_columns_missing": absent,
            "all_columns": pluto_cols,
        },
        "eligibility_funnel": elig_stats,
        "eligible_by_year": {str(k): int(v) for k, v in eligible["sale_date"].dt.year.value_counts().sort_index().items()},
        "labels": summarize_labels(labeled),
        "comp_count_quantiles": {k: _num(v) for k, v in labeled["comp_count"].quantile([0, 0.25, 0.5, 0.75, 1]).rename(lambda q: f"p{int(q*100)}").items()},
        "zips_with_labeled_sales": int(labeled.loc[labeled["label"].notna(), "zipcode"].nunique()),
        "eligible_sale_price": profile_numeric(eligible, ["sale_price"])["sale_price"],
        "eligible_pluto_profile": profile_numeric(eligible, NUMERIC_PROFILE_COLUMNS),
    }


def to_markdown(s: dict) -> str:
    L = s["labels"]
    f = s["eligibility_funnel"]
    lines = [
        "# A3 data-check evidence", "",
        f"Generated {s['generated_utc']} UTC by `python -m checks.data_checks`. Definitions: `../GLOSSARY.md`.", "",
        "## Eligibility funnel (2024 + 2025 Queens sales)",
        "| Step | Rows |", "|---|---|",
        *[f"| {k} | {v:,} |" for k, v in f.items()], "",
        f"Eligible by year: {s['eligible_by_year']}", "",
        "## Labels (2025 target sales)",
        f"- Target sales: {L['target_sales']:,} · labeled: {L['labeled']:,} · skipped (<{MIN_COMPS} comps): {L['skipped_lt_min_comps']:,}",
        f"- **Share of 1s: {L['share_of_1s']}**",
        f"- Dev Jan–Jun: {L['dev_jan_jun']} · Holdout Jul–Dec: {L['holdout_jul_dec']}",
        f"- Lots with >1 labeled sale: {L['lots_with_repeat_labeled_sales']:,} · ZIPs with labels: {s['zips_with_labeled_sales']}",
        f"- Comparison-count quantiles: {s['comp_count_quantiles']}", "",
        "## PLUTO 24v2 columns",
        f"- Queens lots: {s['pluto']['queens_lots']:,} · total columns: {s['pluto']['total_columns']}",
        f"- Candidate columns present: {', '.join(s['pluto']['candidate_columns_present'])}",
        f"- Candidate columns **missing**: {', '.join(s['pluto']['candidate_columns_missing']) or 'none'}", "",
        "## Outlier profile (eligible sales)",
        "| Column | nulls | zeros | min | p01 | median | p99 | max |", "|---|---|---|---|---|---|---|---|",
    ]
    prof = {"sale_price": s["eligible_sale_price"], **s["eligible_pluto_profile"]}
    for c, p in prof.items():
        lines.append(f"| {c} | {p['nulls']} | {p['zeros']} | {p['min']} | {p['p01']} | {p['median']} | {p['p99']} | {p['max']} |")
    lines += ["", "## Sales workbook columns (check for leakage in Part 4)", ", ".join(s["sales_workbook_columns"]), ""]
    return "\n".join(lines)


def main() -> int:
    try:
        summary = build_summary()
    except FileNotFoundError as e:
        print(e, file=sys.stderr)
        return 1
    EVIDENCE_DIR.mkdir(exist_ok=True)
    (EVIDENCE_DIR / "data_check_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (EVIDENCE_DIR / "data_check_summary.md").write_text(to_markdown(summary), encoding="utf-8")
    print(to_markdown(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main())
