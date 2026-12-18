import pytest

from app.address import AddressParseError, address_key, parse_address


@pytest.mark.parametrize("text", [
    "63-15 Everton Street, Queens, NY 11374",
    "63-15 EVERTON ST 11374",
    "63-15 everton st., Forest Hills, NY 11374",
    "63-15 Everton St Queens NY 11374",
    "  63 - 15  Everton  Street ,Queens, New York 11374-1234",
])
def test_supported_formats_normalize_to_one_key(text):
    p = parse_address(text)
    assert p.key == "63-15 EVERTON STREET" and p.zipcode == 11374


def test_zip_is_optional():
    assert parse_address("63-15 Everton St").zipcode is None


@pytest.mark.parametrize("raw,key", [
    ("253-19 139TH AVENUE", "253-19 139 AVENUE"),       # PLUTO itself has ordinals sometimes
    ("85-35 EDGERTON BLVD", "85-35 EDGERTON BOULEVARD"),
    ("11 ST JOHNS ROAD", "11 ST JOHNS ROAD"),           # mid-name ST is Saint, not Street
    ("1 ASTORIA BLVD N", "1 ASTORIA BOULEVARD NORTH"),
    ("41-12 Main St.", "41-12 MAIN STREET"),
])
def test_address_key(raw, key):
    assert address_key(raw) == key


@pytest.mark.parametrize("text", ["Everton Street, Queens", "11374", "!!!", "63-15"])
def test_unparseable_addresses_raise(text):
    with pytest.raises(AddressParseError):
        parse_address(text)
