from datetime import date, timedelta

import pytest

from .conftest import VALID_TEST, register
from .fixtures import encode, soil_like_texture


def test_create_and_get(client, auth):
    r = client.post("/api/soil-tests", headers=auth, json={**VALID_TEST, "field_location": "  Field 7 ", "notes": ""})
    assert r.status_code == 201, r.text
    t = r.json()
    assert t["sample_date"] == date.today().isoformat()
    assert t["field_location"] == "Field 7" and t["notes"] is None
    assert t["nitrogen"] == 300 and t["ph"] == 6.8 and t["image_count"] == 0
    assert client.get(f"/api/soil-tests/{t['id']}", headers=auth).json()["sample_label"] == "Plot A"


def test_values_rounded_to_two_decimals(client, auth):
    r = client.post("/api/soil-tests", headers=auth, json={**VALID_TEST, "ph": 6.789, "moisture": 12.3456})
    assert r.json()["ph"] == 6.79 and r.json()["moisture"] == 12.35


@pytest.mark.parametrize("field,value", [
    ("nitrogen", -1), ("nitrogen", 2000.01), ("phosphorus", 501), ("potassium", 3001),
    ("ph", -0.1), ("ph", 14.5), ("organic_matter", 101), ("moisture", -3), ("moisture", "abc"),
    ("nitrogen", None), ("sample_label", "   "), ("sample_label", "x" * 81),
])
def test_invalid_values_rejected(client, auth, field, value):
    r = client.post("/api/soil-tests", headers=auth, json={**VALID_TEST, field: value})
    assert r.status_code == 422
    assert r.json()["errors"][0]["field"] == field


def test_boundaries_accepted(client, auth):
    for field, value in [("nitrogen", 0), ("nitrogen", 2000), ("ph", 0), ("ph", 14), ("moisture", 100)]:
        assert client.post("/api/soil-tests", headers=auth, json={**VALID_TEST, field: value}).status_code == 201


def test_missing_field_and_unknown_field(client, auth):
    body = dict(VALID_TEST)
    body.pop("potassium")
    r = client.post("/api/soil-tests", headers=auth, json=body)
    assert r.status_code == 422 and r.json()["errors"][0] == {"field": "potassium", "message": "This field is required"}
    r = client.post("/api/soil-tests", headers=auth, json={**VALID_TEST, "nitrgen": 5})
    assert r.status_code == 422 and r.json()["errors"][0]["field"] == "nitrgen"


def test_nan_and_infinity_rejected(client, auth):
    raw = '{"sample_label":"x","nitrogen":NaN,"phosphorus":1,"potassium":1,"ph":7,"organic_matter":1,"moisture":1}'
    r = client.post("/api/soil-tests", headers={**auth, "Content-Type": "application/json"}, content=raw)
    assert r.status_code == 422
    raw = raw.replace("NaN", "Infinity")
    r = client.post("/api/soil-tests", headers={**auth, "Content-Type": "application/json"}, content=raw)
    assert r.status_code == 422


def test_malformed_json(client, auth):
    r = client.post("/api/soil-tests", headers={**auth, "Content-Type": "application/json"}, content="{bad json")
    assert r.status_code == 422


def test_sample_date_rules(client, auth):
    future = (date.today() + timedelta(days=1)).isoformat()
    assert client.post("/api/soil-tests", headers=auth, json={**VALID_TEST, "sample_date": future}).status_code == 422
    assert client.post("/api/soil-tests", headers=auth, json={**VALID_TEST, "sample_date": "1985-01-01"}).status_code == 422
    assert client.post("/api/soil-tests", headers=auth, json={**VALID_TEST, "sample_date": "2026-02-30"}).status_code == 422
    r = client.post("/api/soil-tests", headers=auth, json={**VALID_TEST, "sample_date": "2025-06-01"})
    assert r.status_code == 201 and r.json()["sample_date"] == "2025-06-01"


def test_list_pagination_search_sort(client):
    headers, _ = register(client)
    for i, d in enumerate(["2025-01-05", "2025-03-01", "2025-02-10"]):
        client.post("/api/soil-tests", headers=headers, json={**VALID_TEST, "sample_label": f"Sample {i}",
                                                               "sample_date": d, "field_location": "North" if i else "South"})
    page = client.get("/api/soil-tests?limit=2&offset=0", headers=headers).json()
    assert page["total"] == 3 and len(page["items"]) == 2 and page["items"][0]["sample_label"] == "Sample 2"
    assert len(client.get("/api/soil-tests?limit=2&offset=2", headers=headers).json()["items"]) == 1
    assert client.get("/api/soil-tests?search=south", headers=headers).json()["total"] == 1
    assert client.get("/api/soil-tests?search=%25", headers=headers).json()["total"] == 0  # literal % only in no label
    by_date = client.get("/api/soil-tests?sort=sample_date_asc", headers=headers).json()["items"]
    assert [t["sample_date"] for t in by_date] == ["2025-01-05", "2025-02-10", "2025-03-01"]
    assert client.get("/api/soil-tests?limit=0", headers=headers).status_code == 422
    assert client.get("/api/soil-tests?sort=bogus", headers=headers).status_code == 422


def test_update(client, auth):
    tid = client.post("/api/soil-tests", headers=auth, json={**VALID_TEST, "sample_date": "2025-05-05"}).json()["id"]
    r = client.put(f"/api/soil-tests/{tid}", headers=auth, json={**VALID_TEST, "nitrogen": 450, "sample_label": "Renamed"})
    assert r.status_code == 200
    assert r.json()["nitrogen"] == 450 and r.json()["sample_label"] == "Renamed"
    assert r.json()["sample_date"] == "2025-05-05"  # kept when omitted
    assert client.put(f"/api/soil-tests/{tid}", headers=auth, json={**VALID_TEST, "ph": 20}).status_code == 422


def test_ownership_isolation(client):
    a, _ = register(client)
    b, _ = register(client)
    tid = client.post("/api/soil-tests", headers=a, json=VALID_TEST).json()["id"]
    assert client.get(f"/api/soil-tests/{tid}", headers=b).status_code == 404
    assert client.put(f"/api/soil-tests/{tid}", headers=b, json=VALID_TEST).status_code == 404
    assert client.delete(f"/api/soil-tests/{tid}", headers=b).status_code == 404
    assert client.get("/api/soil-tests", headers=b).json()["total"] == 0


def test_not_found_and_bad_id(client, auth):
    assert client.get("/api/soil-tests/999999", headers=auth).status_code == 404
    assert client.get("/api/soil-tests/abc", headers=auth).status_code == 422


def test_delete_keeps_images_but_unlinks(client, auth):
    tid = client.post("/api/soil-tests", headers=auth, json=VALID_TEST).json()["id"]
    img = client.post("/api/images", headers=auth, data={"soil_test_id": str(tid)},
                      files={"file": ("s.jpg", encode(soil_like_texture(seed=50)), "image/jpeg")}).json()
    assert img["soil_test_id"] == tid
    assert client.get(f"/api/soil-tests/{tid}", headers=auth).json()["image_count"] == 1
    assert client.delete(f"/api/soil-tests/{tid}", headers=auth).status_code == 204
    assert client.get(f"/api/soil-tests/{tid}", headers=auth).status_code == 404
    kept = client.get(f"/api/images/{img['id']}", headers=auth)
    assert kept.status_code == 200 and kept.json()["soil_test_id"] is None


def test_stats(client):
    headers, _ = register(client)
    empty = client.get("/api/soil-tests/stats", headers=headers).json()
    assert empty["count"] == 0 and empty["nitrogen"]["average"] is None
    for n in (100, 200, 600):
        client.post("/api/soil-tests", headers=headers, json={**VALID_TEST, "nitrogen": n})
    s = client.get("/api/soil-tests/stats", headers=headers).json()
    assert s["count"] == 3 and s["nitrogen"] == {"average": 300.0, "minimum": 100.0, "maximum": 600.0}


def test_interpretation_is_rule_based(client, auth):
    tid = client.post("/api/soil-tests", headers=auth, json={**VALID_TEST, "nitrogen": 200, "phosphorus": 18,
                                                              "potassium": 300, "ph": 4.0, "organic_matter": 0.5}).json()["id"]
    r = client.get(f"/api/soil-tests/{tid}/interpretation", headers=auth).json()
    assert r["method"] == "rule_based" and r["is_trained_model"] is False
    assert [r["nutrients"][k]["status"] for k in ("nitrogen", "phosphorus", "potassium")] == ["low", "medium", "high"]
    assert r["ph"]["class"] == "Extremely acidic"
    assert any("Organic matter" in o for o in r["observations"])
    assert "Not validated" in r["disclaimer"]


def test_ph_band_edges(client, auth):
    for ph, cls in [(5.5, "Slightly acidic"), (6.5, "Neutral"), (7.5, "Moderately alkaline"), (14, "Strongly alkaline")]:
        tid = client.post("/api/soil-tests", headers=auth, json={**VALID_TEST, "ph": ph}).json()["id"]
        assert client.get(f"/api/soil-tests/{tid}/interpretation", headers=auth).json()["ph"]["class"] == cls
