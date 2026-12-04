"""Database-failure behaviour: clear 503 responses, no orphan files, automatic recovery."""
import pytest
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from backend.app import database
from backend.app.config import settings

from .conftest import TEST_URL, VALID_TEST, register
from .fixtures import encode, soil_like_texture

BAD_URL = "postgresql+psycopg2://nobody:wrong@127.0.0.1:1/does_not_exist"


@pytest.fixture()
def db_down():
    database.configure(BAD_URL)
    yield
    database.configure(TEST_URL)


def test_health_reports_database_down(client, db_down):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["api"] == "ok" and r.json()["database"] == "unavailable"


def test_requests_return_503_when_database_down(client, db_down):
    r = client.post("/api/auth/login", json={"email": "a@example.com", "password": "x"})
    assert r.status_code == 503 and "PostgreSQL" in r.json()["detail"]
    assert client.get("/api/soil-tests", headers={"Authorization": "Bearer x.y"}).status_code == 503


def test_frontend_still_served_when_database_down(client, db_down):
    r = client.get("/")
    assert r.status_code == 200 and "Soil Analytics" in r.text


def test_recovers_when_database_returns(client):
    headers, _ = register(client)
    database.configure(BAD_URL)
    assert client.get("/api/soil-tests", headers=headers).status_code == 503
    database.configure(TEST_URL)
    assert client.get("/api/soil-tests", headers=headers).status_code == 200


def _file_count():
    return len([p for p in settings.storage_dir.rglob("*") if p.is_file()])


def test_failed_insert_leaves_no_orphan_files(client, monkeypatch):
    headers, _ = register(client)
    before = _file_count()
    original_commit = Session.commit

    def failing_commit(self):
        raise OperationalError("INSERT", {}, Exception("connection lost"))

    monkeypatch.setattr(Session, "commit", failing_commit)
    r = client.post("/api/images", headers=headers,
                    files={"file": ("x.jpg", encode(soil_like_texture(seed=777)), "image/jpeg")})
    monkeypatch.setattr(Session, "commit", original_commit)
    assert r.status_code == 503
    assert _file_count() == before


def test_database_check_constraints_enforced(client):
    """Even if API validation were bypassed, PostgreSQL rejects out-of-range values."""
    from sqlalchemy import text
    headers, farmer = register(client)
    with database.get_engine().connect() as conn:
        with pytest.raises(Exception) as exc:
            conn.execute(text("INSERT INTO soil_tests (farmer_id, sample_label, sample_date, nitrogen, phosphorus, "
                              "potassium, ph, organic_matter, moisture) VALUES (:f, 'x', CURRENT_DATE, 1, 1, 1, 15, 1, 1)"),
                         {"f": farmer["id"]})
        assert "ck_soil_tests_ph" in str(exc.value)


def test_unknown_api_path_returns_json_404(client):
    r = client.get("/api/does-not-exist")
    assert r.status_code == 404 and "No API endpoint" in r.json()["detail"]
