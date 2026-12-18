"""File locations. Each can be overridden with an environment variable (used by tests and Docker)."""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _path(env: str, default: Path) -> Path:
    return Path(os.environ.get(env, default))


def model_path() -> Path:
    return _path("A5_MODEL_PATH", ROOT / "models" / "model.joblib")


def metadata_path() -> Path:
    return _path("A5_METADATA_PATH", ROOT / "artifacts" / "metadata.json")


def lots_path() -> Path:
    return _path("A5_LOTS_PATH", ROOT / "data" / "clean" / "pluto_lots.parquet")


def rejects_path() -> Path:
    return _path("A5_REJECTS_PATH", ROOT / "data" / "rejects" / "pluto_rejects.csv")


def raw_pluto_path() -> Path:
    return _path("A5_RAW_PLUTO", ROOT / "data" / "raw" / "nyc_pluto_24v2_csv.zip")
