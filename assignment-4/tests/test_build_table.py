"""Integration: the real raw data rebuilds A3's table with the A4 reference counts."""
import pytest

from src import build_table as B
from src import data as D
from src import features as F

pytestmark = pytest.mark.skipif(not B.raw_files_present(), reason="raw data not in data/raw/")


@pytest.fixture(scope="module")
def built():
    return B.build()


def test_reference_counts_match(built):
    table, counts = built
    assert D.check_reference_counts(counts) == []


def test_table_has_features_and_no_leaky_columns(built):
    table, _ = built
    assert set(F.FEATURES) <= set(table.columns)
    assert not table.columns.duplicated().any()
    assert "BUILDING CLASS AT PRESENT" not in table.columns
    assert "TAX CLASS AT PRESENT" not in table.columns
    assert table["label"].notna().all()
    assert table["sale_date"].dt.year.eq(2025).all()
