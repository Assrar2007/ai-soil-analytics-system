"""Test configuration. Uses TEST_DATABASE_URL (a separate database that is WIPED)."""
import os
import shutil
import tempfile
from pathlib import Path

import pytest
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")
TEST_URL = os.getenv("TEST_DATABASE_URL")
TMP_STORAGE = tempfile.mkdtemp(prefix="soil_test_storage_")
os.environ["STORAGE_DIR"] = TMP_STORAGE
if TEST_URL:
    os.environ["DATABASE_URL"] = TEST_URL

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from backend.app import database  # noqa: E402
from backend.app.database import Base  # noqa: E402
from backend.app.main import app  # noqa: E402


def pytest_configure(config):
    if not TEST_URL:
        pytest.exit("TEST_DATABASE_URL is not set in .env - see README 'Running the automated tests'.", returncode=2)
    if "test" not in TEST_URL.rsplit("/", 1)[-1]:
        pytest.exit("Refusing to run: TEST_DATABASE_URL database name must contain 'test' (it gets wiped).", returncode=2)


@pytest.fixture(scope="session", autouse=True)
def fresh_database():
    database.configure(TEST_URL)
    try:
        with database.get_engine().begin() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:
        pytest.exit(f"Cannot connect to TEST_DATABASE_URL ({exc.__class__.__name__}). Is PostgreSQL running?", returncode=2)
    from backend.app import models  # noqa: F401
    Base.metadata.drop_all(database.get_engine())
    Base.metadata.create_all(database.get_engine())
    yield
    database.get_engine().dispose()
    shutil.rmtree(TMP_STORAGE, ignore_errors=True)


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


_counter = {"n": 0}


def register(client, name="Test Farmer"):
    _counter["n"] += 1
    email = f"farmer{_counter['n']}_{os.getpid()}@example.com"
    r = client.post("/api/auth/register", json={"full_name": name, "email": email, "password": "Soil2026a"})
    assert r.status_code == 201, r.text
    client.cookies.clear()  # tests authenticate with the bearer token explicitly
    return {"Authorization": f"Bearer {r.json()['access_token']}"}, r.json()["farmer"]


@pytest.fixture()
def auth(client):
    headers, _ = register(client)
    return headers


VALID_TEST = {"sample_label": "Plot A", "nitrogen": 300, "phosphorus": 18, "potassium": 200,
              "ph": 6.8, "organic_matter": 2.1, "moisture": 20}
