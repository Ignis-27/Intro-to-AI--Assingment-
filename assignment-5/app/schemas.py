"""Request/response models for /predict."""

from __future__ import annotations

import re
from datetime import date

from pydantic import BaseModel, ConfigDict, Field, field_validator

MIN_SALE_DATE = date(2025, 1, 1)
MAX_SALE_DATE = date(2026, 12, 31)
_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class PredictRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    address: str = Field(min_length=5, max_length=200,
                         examples=["63-15 Everton Street, Queens, NY 11374"])
    sale_date: date = Field(examples=["2025-12-08"])

    @field_validator("sale_date", mode="before")
    @classmethod
    def _parse_date(cls, v):
        if not isinstance(v, str) or not _ISO.match(v.strip()):
            raise ValueError("sale_date must be a date in YYYY-MM-DD format, e.g. 2025-12-08")
        try:
            d = date.fromisoformat(v.strip())
        except ValueError:
            raise ValueError(f"sale_date '{v}' is not a real calendar date") from None
        if not MIN_SALE_DATE <= d <= MAX_SALE_DATE:
            raise ValueError(f"sale_date must be between {MIN_SALE_DATE} and {MAX_SALE_DATE} "
                             "(the model was trained on 2025 sales)")
        return d


class PredictResponse(BaseModel):
    prob_above_median: float = Field(description="Probability the sale price beats the ZIP's 12-month median")
    above_median: bool
    threshold: float
    bbl: int
    matched_address: str
    zip: int
    sale_date: date
    model_version: str
    pluto_version: str
    warnings: list[str]


class ErrorBody(BaseModel):
    code: str
    message: str
    details: dict = {}


class ErrorResponse(BaseModel):
    error: ErrorBody
