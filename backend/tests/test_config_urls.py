"""DATABASE_URL normalisation.

These exist because of a deployment failure mode that reads as something else
entirely. Render, Heroku, Railway and Fly all supply

    postgres://user:pass@host/db

and SQLAlchemy 2 removed the `postgres` dialect name, so that exact string
fails at startup with "Can't load plugin: sqlalchemy.dialects:postgres" - which
looks like a missing package, not a URL needing one word changed.
"""
from __future__ import annotations

import pytest

from backend.app.config import normalise_database_url

PSYCOPG = "postgresql+psycopg2://"


@pytest.mark.parametrize("given", [
    "postgres://u:p@host:5432/db",
    "postgresql://u:p@host:5432/db",
    "postgresql+psycopg2://u:p@host:5432/db",
])
def test_every_shape_ends_up_with_the_pinned_driver(given):
    assert normalise_database_url(given).startswith(PSYCOPG)


def test_the_rest_of_the_url_is_untouched():
    """Only the scheme changes - a mangled password or host would be worse."""
    out = normalise_database_url("postgres://user:p%40ss@db.internal:5432/soil?sslmode=require")
    assert out == PSYCOPG + "user:p%40ss@db.internal:5432/soil?sslmode=require"


def test_a_password_containing_the_scheme_text_is_not_rewritten():
    given = "postgres://user:postgres://weird@host/db"
    assert normalise_database_url(given) == PSYCOPG + "user:postgres://weird@host/db"


def test_a_non_postgres_url_is_left_alone():
    assert normalise_database_url("sqlite:///./local.db") == "sqlite:///./local.db"


def test_the_configured_url_is_normalised(monkeypatch):
    """The whole point: what the app actually ends up using."""
    import importlib
    from backend.app import config as config_module

    monkeypatch.setenv("DATABASE_URL", "postgres://u:p@host:5432/db")
    reloaded = importlib.reload(config_module)
    try:
        assert reloaded.Settings().database_url.startswith(PSYCOPG)
    finally:
        monkeypatch.delenv("DATABASE_URL", raising=False)
        importlib.reload(config_module)
