"""Address parsing and normalization. Pure functions, no I/O.

The same `address_key()` is applied to PLUTO's `address` column at import time and to the request at
serving time, so both sides are compared in one canonical form.

Supported request formats (A5.md Part 1):
  "63-15 Everton Street, Queens, NY 11374"     (commas; city/state optional)
  "63-15 Everton St 11374"                     (no commas: trailing QUEENS / NY / ZIP are stripped)
  "63-15 Everton St"                           (no ZIP: works only if the address is unique in Queens)
  "6315 Everton St 11374"                      (no hyphen: retried as "63-15" only if the exact form misses)
Not supported: neighborhood names without a comma ("... St Forest Hills NY"), unit/apartment numbers,
intersections, P.O. boxes, a missing street type ("59-45 Palmetto"), house numbers inside a lot's range
that PLUTO does not list (PLUTO keeps one address per lot).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# Street-type and direction abbreviations seen in requests and in PLUTO 24v2 itself (e.g. BLVD, AVE, EXPWY).
_SUFFIX = {
    "ST": "STREET", "STR": "STREET", "AVE": "AVENUE", "AV": "AVENUE", "RD": "ROAD", "DR": "DRIVE",
    "PL": "PLACE", "BLVD": "BOULEVARD", "PKWY": "PARKWAY", "LN": "LANE", "CT": "COURT",
    "TER": "TERRACE", "TERR": "TERRACE", "EXPWY": "EXPRESSWAY", "EXPY": "EXPRESSWAY", "EXPRE": "EXPRESSWAY",
    "TPKE": "TURNPIKE", "HWY": "HIGHWAY", "CRCL": "CIRCLE", "CIR": "CIRCLE", "CRES": "CRESCENT",
    "SQ": "SQUARE", "PLZ": "PLAZA", "FWY": "FREEWAY",
}
_DIRECTION = {"N": "NORTH", "S": "SOUTH", "E": "EAST", "W": "WEST"}
_TRAILING_PLACE = {"QUEENS", "NY", "NEW", "YORK", "USA", "US"}
_ZIP_RE = re.compile(r"\b(\d{5})(?:-\d{4})?\s*$")
_ORDINAL_RE = re.compile(r"\b(\d+)(ST|ND|RD|TH)\b")
_HOUSE_RE = re.compile(r"^\d+(-\d+)?[A-Z]?$")


@dataclass(frozen=True)
class ParsedAddress:
    key: str            # canonical "63-15 EVERTON STREET"
    zipcode: int | None


class AddressParseError(ValueError):
    """The text has no usable house number + street."""


def address_key(street: str) -> str:
    """'63-15 Everton St.' -> '63-15 EVERTON STREET'. Also used on PLUTO addresses."""
    s = str(street).upper()
    s = re.sub(r"[^A-Z0-9\- ]", " ", s)          # drop punctuation except the Queens hyphen
    s = re.sub(r"\s*-\s*", "-", s)                # "63 - 15" -> "63-15"
    s = _ORDINAL_RE.sub(r"\1", s)                 # "139TH" -> "139" (PLUTO mostly writes "139 AVENUE")
    tokens = s.split()
    if not tokens:
        return ""
    out = []
    last = len(tokens) - 1
    for i, t in enumerate(tokens):
        if t in _SUFFIX and (t != "ST" or i == last or tokens[i + 1] in _DIRECTION or tokens[i + 1] in _DIRECTION.values()):
            t = _SUFFIX[t]                        # "ST" mid-name is SAINT ("ST JOHNS ROAD"), so leave it
        elif t in _DIRECTION and i == last and i > 1:
            t = _DIRECTION[t]                     # "ASTORIA BLVD N" -> "... NORTH"
        out.append(t)
    return " ".join(out)


def hyphenated_variant(parsed: ParsedAddress) -> ParsedAddress | None:
    """'11638 LINCOLN STREET' -> '116-38 LINCOLN STREET' (Queens numbers end in a 2-digit part).

    Used only as a fallback when the exact form matches no lot.
    """
    house, _, rest = parsed.key.partition(" ")
    if not (house.isdigit() and 3 <= len(house) <= 6):
        return None
    return ParsedAddress(key=f"{house[:-2]}-{house[-2:]} {rest}", zipcode=parsed.zipcode)


def parse_address(text: str) -> ParsedAddress:
    """Split a request address into (street key, ZIP or None). Raises AddressParseError."""
    raw = " ".join(str(text).split())
    zipcode = None
    m = _ZIP_RE.search(raw)
    if m:
        zipcode = int(m.group(1))
        raw = raw[: m.start()].rstrip(" ,")
    street = raw.split(",")[0] if "," in raw else raw
    tokens = re.sub(r"[^A-Za-z0-9\- ]", " ", street).upper().split()
    while len(tokens) > 2 and tokens[-1] in _TRAILING_PLACE:
        tokens.pop()                               # "... ST QUEENS NY" -> "... ST"
    key = address_key(" ".join(tokens))
    parts = key.split()
    if len(parts) < 2 or not _HOUSE_RE.match(parts[0]):
        raise AddressParseError(
            "Address must start with a house number and street, e.g. '63-15 Everton Street, Queens, NY 11374'."
        )
    return ParsedAddress(key=key, zipcode=zipcode)
