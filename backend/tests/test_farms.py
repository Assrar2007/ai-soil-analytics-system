"""Farm management: CRUD, ownership, linking soil tests, farm-specific history."""
import pytest

from .conftest import VALID_TEST, register
from .fixtures import encode, soil_like_texture

FARM = {"name": "North field", "village": "Ozar", "district": "Nashik", "state": "Maharashtra",
        "area_acres": 4.5, "soil_type": "black", "irrigation_source": "drip",
        "notes": "Bordered by the canal on the east."}

_seed = {"n": 2000}


def unique_jpg():
    _seed["n"] += 1
    return encode(soil_like_texture(seed=_seed["n"]), ".jpg")


def make_farm(client, auth, **over):
    body = {**FARM, **over}
    r = client.post("/api/farms", headers=auth, json=body)
    assert r.status_code == 201, r.text
    return r.json()


# ---------------- create ----------------
def test_create_farm(client, auth):
    farm = make_farm(client, auth)
    assert farm["name"] == "North field" and farm["district"] == "Nashik"
    assert farm["area_acres"] == 4.5 and farm["irrigation_source"] == "drip"
    assert farm["soil_test_count"] == 0 and farm["image_count"] == 0
    assert farm["latest_sample_date"] is None


def test_minimal_farm(client, auth):
    r = client.post("/api/farms", headers=auth, json={"name": "Just a name"})
    assert r.status_code == 201
    body = r.json()
    assert body["village"] is None and body["area_acres"] is None


def test_name_is_trimmed_and_required(client, auth):
    assert client.post("/api/farms", headers=auth, json={"name": "  A   B  "}).json()["name"] == "A B"
    assert client.post("/api/farms", headers=auth, json={"name": "   "}).status_code == 422
    assert client.post("/api/farms", headers=auth, json={}).status_code == 422


def test_duplicate_name_per_farmer(client):
    a, _ = register(client)
    b, _ = register(client)
    make_farm(client, a)
    r = client.post("/api/farms", headers=a, json=FARM)
    assert r.status_code == 409 and "already have a farm" in r.json()["detail"]
    # a different farmer may use the same name
    assert client.post("/api/farms", headers=b, json=FARM).status_code == 201


@pytest.mark.parametrize("field,value", [
    ("area_acres", 0), ("area_acres", -3), ("area_acres", 100001),
    ("irrigation_source", "magic"), ("name", "x" * 81), ("village", "y" * 121),
    ("unknown_field", "x"),
])
def test_invalid_farm_values(client, auth, field, value):
    r = client.post("/api/farms", headers=auth, json={**FARM, field: value})
    assert r.status_code == 422


def test_irrigation_source_is_normalised(client, auth):
    assert make_farm(client, auth, name="F1", irrigation_source="DRIP")["irrigation_source"] == "drip"
    assert make_farm(client, auth, name="F2", irrigation_source=" Borewell ")["irrigation_source"] == "borewell"


def test_area_rounded(client, auth):
    assert make_farm(client, auth, name="Rounded", area_acres=3.14159)["area_acres"] == 3.14


# ---------------- list / search / sort ----------------
def test_list_search_and_sort(client):
    headers, _ = register(client)
    for name, village in [("Alpha plot", "Ozar"), ("Beta plot", "Pimpalgaon"), ("Gamma plot", "Ozar")]:
        make_farm(client, headers, name=name, village=village)
    page = client.get("/api/farms", headers=headers).json()
    assert page["total"] == 3
    assert [f["name"] for f in page["items"]] == ["Alpha plot", "Beta plot", "Gamma plot"]

    assert client.get("/api/farms?search=ozar", headers=headers).json()["total"] == 2
    assert client.get("/api/farms?search=beta", headers=headers).json()["total"] == 1
    assert client.get("/api/farms?search=%25", headers=headers).json()["total"] == 0

    newest = client.get("/api/farms?sort=newest", headers=headers).json()["items"]
    assert newest[0]["name"] == "Gamma plot"
    assert len(client.get("/api/farms?limit=2", headers=headers).json()["items"]) == 2
    assert client.get("/api/farms?limit=0", headers=headers).status_code == 422


# ---------------- update / delete ----------------
def test_update_farm(client, auth):
    farm = make_farm(client, auth)
    r = client.put(f"/api/farms/{farm['id']}", headers=auth,
                   json={**FARM, "name": "Renamed field", "area_acres": 7.25, "irrigation_source": "canal"})
    assert r.status_code == 200
    assert r.json()["name"] == "Renamed field" and r.json()["area_acres"] == 7.25
    assert r.json()["irrigation_source"] == "canal"


def test_update_to_duplicate_name_rejected(client, auth):
    make_farm(client, auth, name="First")
    second = make_farm(client, auth, name="Second")
    r = client.put(f"/api/farms/{second['id']}", headers=auth, json={"name": "First"})
    assert r.status_code == 409


def test_delete_farm_keeps_soil_tests(client, auth):
    farm = make_farm(client, auth)
    tid = client.post("/api/soil-tests", headers=auth,
                      json={**VALID_TEST, "farm_id": farm["id"]}).json()["id"]
    assert client.delete(f"/api/farms/{farm['id']}", headers=auth).status_code == 204
    assert client.get(f"/api/farms/{farm['id']}", headers=auth).status_code == 404
    kept = client.get(f"/api/soil-tests/{tid}", headers=auth)
    assert kept.status_code == 200 and kept.json()["farm_id"] is None


def test_deleting_farmer_cascades_to_farms(client):
    """A farm belongs to its farmer: ON DELETE CASCADE removes it with the account."""
    from sqlalchemy import text

    from backend.app import database

    headers, farmer = register(client)
    farm = make_farm(client, headers)
    with database.get_engine().begin() as conn:
        conn.execute(text("DELETE FROM farmers WHERE id = :i"), {"i": farmer["id"]})
        left = conn.execute(text("SELECT count(*) FROM farms WHERE id = :i"), {"i": farm["id"]}).scalar()
    assert left == 0


# ---------------- ownership ----------------
def test_ownership_isolation(client):
    a, _ = register(client)
    b, _ = register(client)
    farm = make_farm(client, a)
    assert client.get(f"/api/farms/{farm['id']}", headers=b).status_code == 404
    assert client.put(f"/api/farms/{farm['id']}", headers=b, json=FARM).status_code == 404
    assert client.delete(f"/api/farms/{farm['id']}", headers=b).status_code == 404
    assert client.get(f"/api/farms/{farm['id']}/soil-tests", headers=b).status_code == 404
    assert client.get("/api/farms", headers=b).json()["total"] == 0


def test_requires_login(client):
    client.cookies.clear()
    assert client.get("/api/farms").status_code == 401
    assert client.post("/api/farms", json=FARM).status_code == 401


def test_not_found(client, auth):
    assert client.get("/api/farms/999999", headers=auth).status_code == 404
    assert client.get("/api/farms/abc", headers=auth).status_code == 422


# ---------------- linking soil tests ----------------
def test_link_soil_test_to_farm(client, auth):
    farm = make_farm(client, auth)
    r = client.post("/api/soil-tests", headers=auth, json={**VALID_TEST, "farm_id": farm["id"]})
    assert r.status_code == 201
    assert r.json()["farm_id"] == farm["id"] and r.json()["farm_name"] == "North field"


def test_soil_test_without_farm(client, auth):
    r = client.post("/api/soil-tests", headers=auth, json=VALID_TEST)
    assert r.status_code == 201 and r.json()["farm_id"] is None and r.json()["farm_name"] is None


def test_cannot_link_to_another_farmers_farm(client):
    a, _ = register(client)
    b, _ = register(client)
    foreign = make_farm(client, b)
    r = client.post("/api/soil-tests", headers=a, json={**VALID_TEST, "farm_id": foreign["id"]})
    assert r.status_code == 404
    assert client.post("/api/soil-tests", headers=a,
                       json={**VALID_TEST, "farm_id": 999999}).status_code == 404


def test_relink_and_unlink_via_update(client, auth):
    first = make_farm(client, auth, name="First")
    second = make_farm(client, auth, name="Second")
    tid = client.post("/api/soil-tests", headers=auth,
                      json={**VALID_TEST, "farm_id": first["id"]}).json()["id"]
    r = client.put(f"/api/soil-tests/{tid}", headers=auth, json={**VALID_TEST, "farm_id": second["id"]})
    assert r.json()["farm_id"] == second["id"] and r.json()["farm_name"] == "Second"
    r = client.put(f"/api/soil-tests/{tid}", headers=auth, json={**VALID_TEST, "farm_id": None})
    assert r.json()["farm_id"] is None


def test_filter_soil_tests_by_farm(client):
    headers, _ = register(client)
    farm = make_farm(client, headers)
    client.post("/api/soil-tests", headers=headers, json={**VALID_TEST, "farm_id": farm["id"]})
    client.post("/api/soil-tests", headers=headers, json=VALID_TEST)
    assert client.get("/api/soil-tests", headers=headers).json()["total"] == 2
    assert client.get(f"/api/soil-tests?farm_id={farm['id']}", headers=headers).json()["total"] == 1


# ---------------- farm detail and history ----------------
def test_farm_detail_statistics(client):
    headers, _ = register(client)
    farm = make_farm(client, headers)
    other = make_farm(client, headers, name="Other field")
    for n, d in [(100, "2025-01-10"), (300, "2025-06-10")]:
        client.post("/api/soil-tests", headers=headers,
                    json={**VALID_TEST, "farm_id": farm["id"], "nitrogen": n, "sample_date": d})
    # a test on the other farm must not affect this farm's statistics
    client.post("/api/soil-tests", headers=headers,
                json={**VALID_TEST, "farm_id": other["id"], "nitrogen": 2000})

    detail = client.get(f"/api/farms/{farm['id']}", headers=headers).json()
    assert detail["farm"]["soil_test_count"] == 2
    assert detail["farm"]["latest_sample_date"] == "2025-06-10"
    assert detail["statistics"]["count"] == 2
    assert detail["statistics"]["nitrogen"] == {"average": 200.0, "minimum": 100.0, "maximum": 300.0}
    assert [t["sample_date"] for t in detail["recent_tests"]] == ["2025-06-10", "2025-01-10"]


def test_farm_detail_with_no_tests(client, auth):
    farm = make_farm(client, auth)
    detail = client.get(f"/api/farms/{farm['id']}", headers=auth).json()
    assert detail["statistics"]["count"] == 0
    assert detail["statistics"]["ph"]["average"] is None
    assert detail["recent_tests"] == []


def test_farm_soil_test_history(client, auth):
    farm = make_farm(client, auth)
    for d in ["2025-02-01", "2025-05-01"]:
        client.post("/api/soil-tests", headers=auth,
                    json={**VALID_TEST, "farm_id": farm["id"], "sample_date": d})
    history = client.get(f"/api/farms/{farm['id']}/soil-tests", headers=auth).json()
    assert [t["sample_date"] for t in history] == ["2025-05-01", "2025-02-01"]


def test_farm_image_count(client, auth):
    farm = make_farm(client, auth)
    tid = client.post("/api/soil-tests", headers=auth,
                      json={**VALID_TEST, "farm_id": farm["id"]}).json()["id"]
    client.post("/api/images", headers=auth, data={"soil_test_id": str(tid)},
                files={"file": ("f.jpg", unique_jpg(), "image/jpeg")})
    assert client.get(f"/api/farms/{farm['id']}", headers=auth).json()["farm"]["image_count"] == 1


def test_dashboard_reports_farm_count(client):
    headers, _ = register(client)
    make_farm(client, headers, name="One")
    make_farm(client, headers, name="Two")
    assert client.get("/api/dashboard/summary", headers=headers).json()["farm_count"] == 2
