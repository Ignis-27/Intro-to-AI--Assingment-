"""/predict acceptance examples from A5.md Part 1: exact status codes and exact bodies."""

import pytest

GOOD = {"address": "63-15 Everton Street, Queens, NY 11374", "sale_date": "2025-12-08"}

GOOD_RESPONSE = {
    "prob_above_median": 0.6695,
    "above_median": True,
    "threshold": 0.485019,
    "bbl": 4031130053,
    "matched_address": "63-15 EVERTON STREET",
    "zip": 11374,
    "sale_date": "2025-12-08",
    "model_version": "c3_rf_no_month@2026-12-08",
    "pluto_version": "24v2",
    "warnings": [],
}


def test_good_request_returns_acceptance_response(client):
    r = client.post("/predict", json=GOOD)
    assert r.status_code == 200
    assert r.json() == GOOD_RESPONSE


def test_address_not_found(client):
    r = client.post("/predict", json={"address": "1-01 Nowhere Street, Queens, NY 11374",
                                      "sale_date": "2025-12-08"})
    assert r.status_code == 404
    assert r.json() == {"error": {
        "code": "address_not_found",
        "message": "No Queens tax lot matches '1-01 NOWHERE STREET' in ZIP 11374. Check the house number "
                   "(Queens style, e.g. 63-15) and street name, or try without the ZIP. "
                   "Only Queens addresses are supported.",
        "details": {"normalized_address": "1-01 NOWHERE STREET", "zip": 11374}}}


def test_ambiguous_address_without_zip(client):
    r = client.post("/predict", json={"address": "101-18 102 Street, Queens, NY", "sale_date": "2025-12-08"})
    assert r.status_code == 409
    assert r.json() == {"error": {
        "code": "address_ambiguous",
        "message": "2 Queens tax lots match '101-18 102 STREET'. Add the 5-digit ZIP code to choose one.",
        "details": {"candidates": [
            {"bbl": 4019390126, "address": "101-18 102 STREET", "zip": 11368, "building_class": "C0"},
            {"bbl": 4094190011, "address": "101-18 102 STREET", "zip": 11416, "building_class": "B2"}]}}}


def test_house_number_without_hyphen_falls_back(client):
    r = client.post("/predict", json={"address": "6315 Everton St 11374", "sale_date": "2025-12-08"})
    assert r.status_code == 200 and r.json()["bbl"] == 4031130053


def test_ambiguous_resolved_by_zip(client):
    r = client.post("/predict", json={"address": "101-18 102 Street, Queens, NY 11416",
                                      "sale_date": "2025-12-08"})
    assert r.status_code == 200 and r.json()["bbl"] == 4094190011


def test_ambiguous_address_even_with_zip(client):
    r = client.post("/predict", json={"address": "108-20 68 Rd, Queens, NY 11375", "sale_date": "2025-12-08"})
    assert r.status_code == 409
    body = r.json()["error"]
    assert body["code"] == "address_ambiguous"
    assert [c["bbl"] for c in body["details"]["candidates"]] == [4022170014, 4022170016]
    assert "More than one tax lot has this address and ZIP" in body["message"]


@pytest.mark.parametrize("sale_date,message", [
    ("2025-13-45", "sale_date '2025-13-45' is not a real calendar date"),
    ("12/08/2025", "sale_date must be a date in YYYY-MM-DD format, e.g. 2025-12-08"),
    ("2024-06-01", "sale_date must be between 2025-01-01 and 2026-12-31 (the model was trained on 2025 sales)"),
])
def test_invalid_date(client, sale_date, message):
    r = client.post("/predict", json={**GOOD, "sale_date": sale_date})
    assert r.status_code == 422
    assert r.json() == {"error": {"code": "invalid_sale_date", "message": message,
                                  "details": {"fields": [{"field": "sale_date", "message": message}]}}}


def test_outside_model_scope(client):
    r = client.post("/predict", json={"address": "128-13 Merrick Blvd, Queens, NY 11434",
                                      "sale_date": "2025-12-08"})
    assert r.status_code == 422
    body = r.json()["error"]
    assert body["code"] == "outside_model_scope"
    assert body["details"] == {"bbl": 4124890001, "building_class": "K5"}


def test_unparseable_address(client):
    r = client.post("/predict", json={"address": "Everton Street, Queens", "sale_date": "2025-12-08"})
    assert r.status_code == 422 and r.json()["error"]["code"] == "invalid_address"


@pytest.mark.parametrize("body,code", [
    ({"sale_date": "2025-12-08"}, "invalid_address"),                       # missing field
    ({"address": "63-15 Everton St", "sale_date": "2025-12-08", "x": 1}, "invalid_request"),  # extra field
    ({"address": "63-15 Everton St"}, "invalid_sale_date"),
])
def test_malformed_body(client, body, code):
    r = client.post("/predict", json=body)
    assert r.status_code == 422 and r.json()["error"]["code"] == code


def test_missing_feature_inputs_still_get_an_answer(client):
    """yearbuilt 0 -> age_at_sale missing -> imputed in the pipeline (A3 Part 3.4)."""
    r = client.post("/predict", json={"address": "68-07 54 Avenue, Queens, NY 11378", "sale_date": "2025-06-01"})
    assert r.status_code == 200 and 0.0 <= r.json()["prob_above_median"] <= 1.0


def test_2026_date_adds_warning(client):
    r = client.post("/predict", json={**GOOD, "sale_date": "2026-03-01"})
    assert r.status_code == 200 and len(r.json()["warnings"]) == 1


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "model_version": "c3_rf_no_month@2026-12-08",
                        "pluto_versions": ["24v2"], "lots": 7}


def test_unexpected_error_is_a_clean_500(service, monkeypatch):
    from fastapi.testclient import TestClient

    from app.main import create_app

    def boom(*a, **k):
        raise RuntimeError("secret internal detail")

    monkeypatch.setattr(service, "predict", boom)
    with TestClient(create_app(service), raise_server_exceptions=False) as c:
        r = c.post("/predict", json=GOOD)
    assert r.status_code == 500
    assert "secret" not in r.text and r.json()["error"]["code"] == "internal_error"
