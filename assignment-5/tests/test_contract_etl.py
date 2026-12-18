"""Data contract + import: bad records are rejected with a reason; reruns never duplicate rows."""

import pandas as pd
import pytest

from app import etl
from app.contract import validate

from .conftest import FIXTURES


@pytest.fixture
def paths(tmp_path):
    return tmp_path / "pluto_lots.parquet", tmp_path / "rejects.csv"


def test_bad_records_are_rejected_with_reasons(paths):
    lots, rejects = paths
    summary = etl.run([FIXTURES / "bad_records.csv"], lots, rejects)
    rej = pd.read_csv(rejects, dtype=str).set_index("address", drop=False)
    clean = pd.read_parquet(lots)

    expected = {
        "1-01 BAD BBL STREET": "bbl_invalid",
        "63-99 SHORT ZIP STREET": "zipcode_invalid",
        "63-98 NEGATIVE LOT STREET": "lotarea_negative",
        "63-97 TEXT YEAR STREET": "yearbuilt_not_numeric",
        "63-96 FAR AWAY STREET": "latitude_outside_nyc",
    }
    for address, reason in expected.items():
        assert reason in rej.loc[address, "reason"], address
    assert rej["reason"].str.contains("address_missing").sum() == 1
    assert rej["reason"].str.contains("bbl_duplicate").sum() == 1         # 2nd Everton copy in same file

    # Rejected rows never reach clean data; only the one valid lot does.
    assert clean["bbl"].tolist() == [4031130053]
    assert summary["rows_read"] == 8 and summary["rows_valid"] == 1 and summary["rows_rejected"] == 7
    assert {"run_at", "source", "reason"} <= set(rej.columns)


def test_rerun_does_not_duplicate_rows(paths):
    lots, rejects = paths
    first = etl.run([FIXTURES / "pluto_small.csv"], lots, rejects)
    second = etl.run([FIXTURES / "pluto_small.csv"], lots, rejects)
    table = pd.read_parquet(lots)
    assert first["table_rows_after"] == second["table_rows_after"] == len(table) == 7
    assert second["table_rows_before"] == 7
    assert table["bbl"].is_unique


def test_upsert_replaces_by_bbl(paths, tmp_path):
    lots, rejects = paths
    etl.run([FIXTURES / "pluto_small.csv"], lots, rejects)
    newer = pd.read_csv(FIXTURES / "pluto_small.csv", dtype=str)
    newer.loc[newer["bbl"] == "4031130053", "assesstot"] = "99999"     # e.g. a newer PLUTO release
    src = tmp_path / "newer.csv"
    newer.to_csv(src, index=False)
    etl.run([src], lots, rejects, pluto_version="25v1")
    table = pd.read_parquet(lots).set_index("bbl")
    assert len(table) == 7
    assert table.loc[4031130053, "assesstot"] == 99999
    assert table.loc[4031130053, "pluto_version"] == "25v1"


def test_clean_schema_types(paths):
    lots, rejects = paths
    etl.run([FIXTURES / "pluto_small.csv"], lots, rejects)
    t = pd.read_parquet(lots)
    assert str(t["bbl"].dtype) == "int64" and str(t["zipcode"].dtype) == "int64"
    assert t["address_key"].tolist() == t["address"].str.upper().tolist()  # fixture addresses already canonical
    for c in ["yearbuilt", "lotarea", "assesstot", "bldgarea", "latitude", "longitude"]:
        assert str(t[c].dtype) == "float64"


def test_blank_feature_inputs_are_kept_not_rejected():
    """Missing yearbuilt / bldgarea is allowed (the model imputes); only wrong values are rejected."""
    raw = pd.DataFrame([{"borough": "QN", "bbl": "4031130053", "address": "63-15 EVERTON STREET",
                         "zipcode": "11374", "bldgclass": "A1", "yearbuilt": pd.NA, "lotarea": "4000",
                         "assesstot": "77280", "bldgarea": pd.NA, "latitude": "40.72", "longitude": "-73.86"}])
    clean, rej = validate(raw, "24v2")
    assert len(clean) == 1 and rej.empty


def test_missing_source_column_fails_loudly(paths, tmp_path):
    lots, rejects = paths
    src = tmp_path / "broken.csv"
    pd.read_csv(FIXTURES / "pluto_small.csv").drop(columns=["zipcode"]).to_csv(src, index=False)
    with pytest.raises(ValueError, match="zipcode"):
        etl.run([src], lots, rejects)
    assert not lots.exists()                    # nothing half-written
