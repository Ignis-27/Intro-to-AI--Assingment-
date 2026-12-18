"""Load the A4 model + metadata and turn one feature dict into a probability."""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import pandas as pd

from .features import FEATURES


class ModelIntegrityError(RuntimeError):
    """model.joblib is not the file metadata.json describes."""


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


@dataclass
class Predictor:
    pipeline: Any
    metadata: dict

    @classmethod
    def load(cls, model_path: Path, metadata_path: Path) -> "Predictor":
        metadata = json.loads(Path(metadata_path).read_text(encoding="utf-8"))
        actual = sha256_of(model_path)
        if actual != metadata["model_sha256"]:
            raise ModelIntegrityError(
                f"{model_path} sha256 {actual[:12]}… does not match metadata {metadata['model_sha256'][:12]}…")
        pipeline = joblib.load(model_path)
        pipeline.set_params(model__n_jobs=1)   # A4: single thread keeps predictions bit-for-bit repeatable
        return cls(pipeline=pipeline, metadata=metadata)

    @property
    def threshold(self) -> float:
        return float(self.metadata["threshold"])

    @property
    def version(self) -> str:
        return str(self.metadata["model_version"])

    @staticmethod
    def frame(features: dict) -> pd.DataFrame:
        """A4 model input: all FEATURES columns in order, None -> NaN (the pipeline imputes)."""
        row = {k: (math.nan if features.get(k) is None else float(features[k])) for k in FEATURES}
        return pd.DataFrame([row], columns=FEATURES).astype(float)

    def predict_proba(self, features: dict) -> float:
        return float(self.pipeline.predict_proba(self.frame(features))[:, 1][0])
