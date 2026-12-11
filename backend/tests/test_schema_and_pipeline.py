"""database/schema.sql must match the ORM models; preprocessing unit checks."""
from pathlib import Path

import numpy as np
from sqlalchemy import text

from backend.app import database
from backend.app.services.preprocessing import preprocess

from .fixtures import soil_like_texture

SCHEMA = Path(__file__).resolve().parents[2] / "database" / "schema.sql"


def _columns(conn, schema):
    rows = conn.execute(text(
        "SELECT table_name, column_name, data_type, is_nullable FROM information_schema.columns "
        "WHERE table_schema = :s AND table_name IN ('farmers','farms','soil_tests','soil_images') ORDER BY 1, 2"), {"s": schema}).all()
    return [tuple(r) for r in rows]


def _constraints(conn, schema):
    rows = conn.execute(text(
        "SELECT c.conrelid::regclass::text, c.contype, pg_get_constraintdef(c.oid) FROM pg_constraint c "
        "JOIN pg_namespace n ON n.oid = c.connamespace WHERE n.nspname = :s ORDER BY 1, 2, 3"), {"s": schema}).all()
    return sorted((r[0].split(".")[-1], r[1], r[2].replace("public.", "")) for r in rows)


def test_schema_sql_matches_orm():
    engine = database.get_engine()
    with engine.begin() as conn:
        conn.execute(text("DROP SCHEMA IF EXISTS schema_sql_check CASCADE"))
        conn.execute(text("CREATE SCHEMA schema_sql_check"))
        conn.execute(text("SET LOCAL search_path TO schema_sql_check"))
        conn.exec_driver_sql(SCHEMA.read_text())
        from_sql = _columns(conn, "schema_sql_check")
        cons_sql = _constraints(conn, "schema_sql_check")
        from_orm = _columns(conn, "public")
        cons_orm = _constraints(conn, "public")
        conn.execute(text("DROP SCHEMA schema_sql_check CASCADE"))
    assert from_sql == from_orm
    # farmers 7, farms 12, soil_tests 15, soil_images 19
    assert len(from_sql) == 7 + 12 + 15 + 19
    assert cons_sql == cons_orm


def test_pipeline_output_and_colour_preserved():
    img = soil_like_texture(width=1024, height=768, seed=5)
    out = preprocess(img, 256)
    assert out["processed"].shape == (256, 256, 3) and out["processed"].dtype == np.uint8
    assert out["comparison"].shape[0] == 256 + 34
    # CLAHE is applied to lightness only, so mean hue stays close to the input
    import cv2
    hue_in = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)[:, :, 1:].reshape(-1, 2).mean(0)
    hue_out = cv2.cvtColor(out["processed"], cv2.COLOR_BGR2LAB)[:, :, 1:].reshape(-1, 2).mean(0)
    assert np.all(np.abs(hue_in - hue_out) < 4)


def test_pipeline_deterministic():
    img = soil_like_texture(seed=6)
    a, b = preprocess(img, 128), preprocess(img, 128)
    assert np.array_equal(a["processed"], b["processed"])
    assert a["color_features"] == b["color_features"]


def test_uniform_image_handled():
    flat = np.full((300, 300, 3), 120, np.uint8)
    out = preprocess(flat, 128)
    assert any("contrast" in w for w in out["quality"]["warnings"])
    assert out["color_features"]["mean_hex"] == "#787878"
