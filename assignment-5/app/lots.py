"""Read-only lookup over the imported lots (data/clean/pluto_lots.parquet), never the raw files."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

import pandas as pd

from .address import ParsedAddress
from .contract import CLEAN_SCHEMA


class LotStore:
    def __init__(self, table: pd.DataFrame):
        self._by_key: dict[str, list[dict]] = defaultdict(list)
        for rec in table.to_dict("records"):
            rec = {k: (None if pd.isna(v) else v) for k, v in rec.items()}
            self._by_key[rec["address_key"]].append(rec)
        self.n_lots = len(table)
        versions = sorted(table["pluto_version"].dropna().unique().tolist())
        self.pluto_versions = versions

    @classmethod
    def load(cls, path: Path) -> "LotStore":
        if not Path(path).exists():
            raise FileNotFoundError(f"{path} not found. Run the import first: python -m app.etl")
        return cls(pd.read_parquet(path).astype(CLEAN_SCHEMA))

    def find(self, parsed: ParsedAddress) -> list[dict]:
        """All lots whose address matches; narrowed to the ZIP when one was given."""
        lots = self._by_key.get(parsed.key, [])
        if parsed.zipcode is not None:
            lots = [r for r in lots if int(r["zipcode"]) == parsed.zipcode]
        return sorted(lots, key=lambda r: int(r["bbl"]))
