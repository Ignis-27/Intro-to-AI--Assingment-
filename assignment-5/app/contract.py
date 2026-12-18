"""Data contract for PLUTO lots. Pure: a DataFrame of raw strings in -> (clean typed rows, rejected rows).

Every rule exists because a feature or the lookup depends on it (A5.md Part 2):
  bbl          10 digits, Queens (borough 4), block 1-99999, lot 1-9999   -> the key; traceability
  bbl          unique within one import                                  -> one lot per key
  address      non-empty                                                  -> lookup
  zipcode      five digits                                                -> lookup / disambiguation
  numbers      parse as numbers when present                              -> every feature
  lotarea, bldgarea, assesstot >= 0                                       -> log_lotarea, assess_per_sqft
  yearbuilt    0 (= unknown, A3 rule) or 1600..2025                       -> age_at_sale
  latitude/longitude inside the NYC box                                   -> latitude, longitude
Missing (blank) feature inputs are allowed: the model imputes them (A3 Part 3.4), so they are not rejects.
"""

from __future__ import annotations

import pandas as pd

from .address import address_key

RAW_COLUMNS = ["borough", "bbl", "address", "zipcode", "bldgclass",
               "yearbuilt", "lotarea", "assesstot", "bldgarea", "latitude", "longitude"]
NUMERIC = ["yearbuilt", "lotarea", "assesstot", "bldgarea", "latitude", "longitude"]
NON_NEGATIVE = ["lotarea", "assesstot", "bldgarea"]
CLEAN_SCHEMA = {
    "bbl": "int64", "address": "string", "address_key": "string", "zipcode": "int64",
    "bldgclass": "string", "yearbuilt": "float64", "lotarea": "float64", "assesstot": "float64",
    "bldgarea": "float64", "latitude": "float64", "longitude": "float64", "pluto_version": "string",
}
LAT_RANGE = (40.4, 41.0)
LON_RANGE = (-74.3, -73.6)


def _blank(s: pd.Series) -> pd.Series:
    return s.isna() | (s.astype("string").str.strip() == "")


def _int_like(s: pd.Series) -> pd.Series:
    """'4031130053', '4031130053.0' and 4031130053 -> Int64; anything else -> <NA>."""
    num = pd.to_numeric(s, errors="coerce")
    whole = num.notna() & (num == num.round())
    return num.where(whole).astype("Int64")


def validate(raw: pd.DataFrame, pluto_version: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (clean, rejects). `rejects` keeps the raw values plus a `reason` column (rules joined by '; ')."""
    missing = set(RAW_COLUMNS) - set(raw.columns)
    if missing:
        raise ValueError(f"source is missing columns {sorted(missing)}")
    df = raw[RAW_COLUMNS].reset_index(drop=True).copy()
    reasons = pd.Series([[] for _ in range(len(df))], index=df.index, dtype=object)

    def flag(mask: pd.Series, reason: str) -> None:
        for i in mask[mask.fillna(False).astype(bool)].index:
            reasons[i].append(reason)

    bbl = _int_like(df["bbl"])
    block = (bbl // 10_000) % 100_000
    lot = bbl % 10_000
    ok_bbl = bbl.between(4_000_000_000, 4_999_999_999) & block.between(1, 99_999) & lot.between(1, 9_999)
    flag(~ok_bbl.fillna(False), "bbl_invalid: must be a 10-digit Queens BBL (4 + block + lot)")
    flag(ok_bbl.fillna(False) & bbl.duplicated(keep="first"), "bbl_duplicate: BBL already seen in this import")

    flag(_blank(df["address"]), "address_missing")
    zipcode = _int_like(df["zipcode"])
    flag(~zipcode.between(10_000, 99_999).fillna(False), "zipcode_invalid: must be five digits")

    nums = {}
    for c in NUMERIC:
        nums[c] = pd.to_numeric(df[c], errors="coerce").astype(float)
        flag(~_blank(df[c]) & nums[c].isna(), f"{c}_not_numeric")
    for c in NON_NEGATIVE:
        flag(nums[c] < 0, f"{c}_negative")
    yb = nums["yearbuilt"]
    flag(yb.notna() & (yb != 0) & ~yb.between(1600, 2025), "yearbuilt_out_of_range: 0 or 1600-2025")
    flag(nums["latitude"].notna() & ~nums["latitude"].between(*LAT_RANGE), "latitude_outside_nyc")
    flag(nums["longitude"].notna() & ~nums["longitude"].between(*LON_RANGE), "longitude_outside_nyc")

    bad = reasons.map(bool)
    rejects = df[bad].copy()
    rejects.insert(0, "reason", reasons[bad].map("; ".join))

    good = ~bad
    clean = pd.DataFrame({
        "bbl": bbl[good].astype("int64"),
        "address": df.loc[good, "address"].astype("string").str.strip(),
        "address_key": df.loc[good, "address"].map(address_key).astype("string"),
        "zipcode": zipcode[good].astype("int64"),
        "bldgclass": df.loc[good, "bldgclass"].astype("string").str.strip(),
        **{c: nums[c][good] for c in NUMERIC},
        "pluto_version": pluto_version,
    })
    return clean.astype(CLEAN_SCHEMA).reset_index(drop=True), rejects.reset_index(drop=True)
