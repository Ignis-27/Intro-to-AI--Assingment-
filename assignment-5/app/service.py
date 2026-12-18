"""Prediction flow: address -> one lot -> A4 features -> probability. No FastAPI here (tested directly)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date

from .address import AddressParseError, hyphenated_variant, parse_address
from .features import build_features
from .lots import LotStore
from .model import Predictor

# PLUTO building classes for 1-3 family homes, the population the model was trained on
# (A1/A5/B*/C0 cover 98% of training rows; S0-S2 are 1-2 family homes with a store and appear in training).
IN_SCOPE_CLASS = re.compile(r"^(A\d|B\d|C0|S[012])$")
PLUTO_FROZEN_AFTER = date(2025, 12, 31)


class PredictError(Exception):
    status = 400
    code = "bad_request"

    def __init__(self, message: str, details: dict | None = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}


class InvalidAddress(PredictError):
    status, code = 422, "invalid_address"


class AddressNotFound(PredictError):
    status, code = 404, "address_not_found"


class AddressAmbiguous(PredictError):
    status, code = 409, "address_ambiguous"


class OutsideModelScope(PredictError):
    status, code = 422, "outside_model_scope"


@dataclass
class Prediction:
    bbl: int
    matched_address: str
    zipcode: int
    building_class: str | None
    sale_date: date
    features: dict
    prob: float
    above_median: bool
    threshold: float
    model_version: str
    pluto_version: str
    warnings: list[str] = field(default_factory=list)


def _candidate(r: dict) -> dict:
    return {"bbl": int(r["bbl"]), "address": r["address"], "zip": int(r["zipcode"]),
            "building_class": r["bldgclass"]}


class PredictService:
    def __init__(self, lots: LotStore, predictor: Predictor):
        self.lots = lots
        self.predictor = predictor

    def find_lot(self, address: str) -> dict:
        try:
            parsed = parse_address(address)
        except AddressParseError as e:
            raise InvalidAddress(str(e)) from None
        matches = self.lots.find(parsed)
        if not matches and (alt := hyphenated_variant(parsed)) is not None:
            matches = self.lots.find(alt)      # "11638 Lincoln St" written without the Queens hyphen
        where = f" in ZIP {parsed.zipcode}" if parsed.zipcode else ""
        if not matches:
            raise AddressNotFound(
                f"No Queens tax lot matches '{parsed.key}'{where}. Check the house number (Queens style, "
                "e.g. 63-15) and street name, or try without the ZIP. Only Queens addresses are supported.",
                {"normalized_address": parsed.key, "zip": parsed.zipcode})
        if len(matches) > 1:
            hint = ("Add the 5-digit ZIP code to choose one." if parsed.zipcode is None else
                    "More than one tax lot has this address and ZIP; the service needs exactly one lot.")
            raise AddressAmbiguous(
                f"{len(matches)} Queens tax lots match '{parsed.key}'{where}. {hint}",
                {"candidates": [_candidate(r) for r in matches]})
        return matches[0]

    def predict(self, address: str, sale_date: date) -> Prediction:
        lot = self.find_lot(address)
        bldgclass = lot.get("bldgclass")
        if not bldgclass or not IN_SCOPE_CLASS.match(bldgclass):
            raise OutsideModelScope(
                f"Lot {int(lot['bbl'])} ({lot['address']}) has building class {bldgclass or 'unknown'}; "
                "the model only covers 1-3 family homes (classes A, B, C0, S0-S2).",
                {"bbl": int(lot["bbl"]), "building_class": bldgclass})
        feats = build_features(lot, sale_date)            # the same function A4 trained with
        prob = self.predictor.predict_proba(feats)
        warnings = []
        if sale_date > PLUTO_FROZEN_AFTER:
            warnings.append(f"Sale date is after 2025; lot data is PLUTO {lot['pluto_version']} (May 2024) "
                            "and the model was trained on 2025 sales, so treat the result with more caution.")
        return Prediction(
            bbl=int(lot["bbl"]), matched_address=lot["address"], zipcode=int(lot["zipcode"]),
            building_class=bldgclass, sale_date=sale_date, features=feats, prob=prob,
            above_median=prob >= self.predictor.threshold, threshold=self.predictor.threshold,
            model_version=self.predictor.version, pluto_version=lot["pluto_version"], warnings=warnings)
