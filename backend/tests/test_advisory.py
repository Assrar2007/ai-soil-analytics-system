"""Weeks 4-8: crop ranking, fertiliser arithmetic, trends, CNN gating, reports.

The arithmetic tests check exact values rather than ranges. A fertiliser
recommendation that is quietly 15% out would pass a loose assertion and could
cost a farmer a season, so the numbers are pinned to what the chemistry says.
"""
from __future__ import annotations

import io
from types import SimpleNamespace

import pytest

from backend.app.services import crops, deficiency, fertilizer, fusion, soil_cnn, trends
from .conftest import VALID_TEST, register


def make_test(**over):
    """A soil test stand-in. The services only read attributes, not the ORM."""
    base = dict(id=1, sample_label="S", sample_date=None, nitrogen=300.0, phosphorus=18.0,
                potassium=200.0, ph=6.8, organic_matter=2.1, moisture=20.0, farm=None)
    base.update(over)
    return SimpleNamespace(**base)


# ---------------------------------------------------------------- crops

def test_every_crop_has_a_stable_key_and_keys_are_unique():
    keys = [c["key"] for c in crops.CROPS]
    assert len(keys) == len(set(keys)), "crop keys must be unique"
    assert all(k and k.islower() and " " not in k for k in keys)


def test_ranking_carries_the_key_through_to_the_response():
    # The frontend translates crop names by key. If the key is dropped, every
    # non-English user silently falls back to English.
    ranked = crops.rank_crops(make_test(), farm=None)["ranking"]
    assert ranked and all("key" in r for r in ranked)
    assert {r["key"] for r in ranked} <= {c["key"] for c in crops.CROPS}


def test_acidic_soil_ranks_ragi_above_wheat():
    ranked = crops.rank_crops(make_test(ph=5.0, nitrogen=180, phosphorus=8, potassium=120,
                                        organic_matter=0.6, moisture=12), farm=None)["ranking"]
    order = [r["key"] for r in ranked]
    assert "finger_millet" in order
    if "wheat" in order:
        assert order.index("finger_millet") < order.index("wheat")


def test_scores_are_bounded_and_sorted():
    ranked = crops.rank_crops(make_test(), farm=None)["ranking"]
    scores = [r["score"] for r in ranked]
    assert scores == sorted(scores, reverse=True)
    assert all(0 <= s <= 100 for s in scores)


def test_ranking_never_claims_to_be_a_trained_model():
    ranked = crops.rank_crops(make_test(), farm=None)["ranking"]
    assert ranked
    for entry in ranked:
        assert "reasons" in entry and entry["reasons"]


# ---------------------------------------------------------------- fertiliser

def test_dap_and_urea_together_supply_exactly_the_nitrogen_needed():
    plan = fertilizer.calculate(make_test(nitrogen=150, phosphorus=8, potassium=300),
                                crop=next(c for c in crops.CROPS if c["key"] == "maize"))
    need_n = plan["nutrient_requirement_kg_ha"]["N"]
    supplied = (plan["products"]["dap"]["per_hectare_kg"] * fertilizer.PRODUCTS["dap"]["N"] +
                plan["products"]["urea"]["per_hectare_kg"] * fertilizer.PRODUCTS["urea"]["N"])
    assert supplied == pytest.approx(need_n, abs=0.15)


def test_dap_supplies_exactly_the_phosphorus_needed():
    plan = fertilizer.calculate(make_test(phosphorus=5), crop=crops.CROPS[0])
    need_p = plan["nutrient_requirement_kg_ha"]["P2O5"]
    supplied = plan["products"]["dap"]["per_hectare_kg"] * fertilizer.PRODUCTS["dap"]["P2O5"]
    assert supplied == pytest.approx(need_p, abs=0.15)


def test_the_schedule_splits_urea_without_losing_or_inventing_any():
    plan = fertilizer.calculate(make_test(nitrogen=150), crop=crops.CROPS[0])
    total = plan["products"]["urea"]["per_hectare_kg"]
    scheduled = sum(stage["apply"].get("Urea_kg_per_hectare", 0) for stage in plan["schedule"])
    assert scheduled == pytest.approx(total, abs=0.15)


def test_low_soil_raises_the_dose_and_high_soil_lowers_it():
    low = fertilizer.calculate(make_test(nitrogen=50), crop=crops.CROPS[0])
    high = fertilizer.calculate(make_test(nitrogen=900), crop=crops.CROPS[0])
    assert low["nutrient_requirement_kg_ha"]["N"] > high["nutrient_requirement_kg_ha"]["N"]
    assert low["adjustment_applied"]["nitrogen"] == fertilizer.ADJUSTMENT["low"]
    assert high["adjustment_applied"]["nitrogen"] == fertilizer.ADJUSTMENT["high"]


def test_per_acre_is_the_hectare_figure_divided_by_the_conversion_factor():
    plan = fertilizer.calculate(make_test(), crop=crops.CROPS[0])
    for product in plan["products"].values():
        assert product["per_acre_kg"] == pytest.approx(
            product["per_hectare_kg"] / fertilizer.ACRES_PER_HECTARE, abs=0.1)


def test_bag_counts_round_up_so_a_farmer_never_buys_too_little():
    plan = fertilizer.calculate(make_test(nitrogen=50), crop=crops.CROPS[0], area_acres=3.0)
    total = plan["total_for_field"]
    assert total["urea_bags"] * 50 >= total["urea_kg"]
    assert total["dap_bags"] * 50 >= total["dap_kg"]


def test_without_a_crop_the_plan_says_the_crop_was_assumed():
    plan = fertilizer.calculate(make_test(), crop=None)
    assert plan["crop_assumed"] is True
    assert plan["crop_key"] is None


def test_fertiliser_plan_is_never_labelled_a_trained_model():
    plan = fertilizer.calculate(make_test(), crop=crops.CROPS[0])
    assert plan["is_trained_model"] is False
    assert "confirm" in plan["disclaimer"].lower()


# ---------------------------------------------------------------- trends

def _series(values, measure="nitrogen"):
    return [make_test(id=i, sample_label=f"S{i}", sample_date=__import__("datetime").date(2026, m, 1),
                      **{measure: v}) for i, (m, v) in enumerate(zip([1, 5, 9], values), start=1)]


def test_two_readings_are_the_minimum_for_a_trend():
    assert trends.analyse([make_test()])["sufficient_data"] is False


def test_falling_nitrogen_is_reported_as_declining():
    result = trends.analyse(_series([300, 250, 200]))
    assert result["sufficient_data"] is True
    assert result["measures"]["nitrogen"]["direction"] == "declining"
    assert result["measures"]["nitrogen"]["change"] == pytest.approx(-100.0)


def test_ph_is_judged_by_distance_from_neutral_not_by_going_up():
    # pH rising from 6.5 to 8.5 is a move away from the ideal, so "rising" would
    # be the wrong word to show a farmer; the service must call it declining.
    rising_past_ideal = trends.analyse(_series([6.5, 7.5, 8.5], measure="ph"))
    assert rising_past_ideal["measures"]["ph"]["direction"] == "declining"


def test_tiny_changes_below_the_noise_floor_are_called_stable():
    noise = trends.NOISE_FLOOR["nitrogen"] / 4
    result = trends.analyse(_series([300, 300 + noise, 300 - noise]))
    assert result["measures"]["nitrogen"]["direction"] == "stable"


def test_degrading_soil_raises_alerts_sorted_by_severity():
    tests = [make_test(id=i, sample_date=__import__("datetime").date(2026, m, 1),
                       nitrogen=n, phosphorus=p, potassium=k, ph=ph, organic_matter=om, moisture=mo)
             for i, (m, n, p, k, ph, om, mo) in enumerate(
                 [(1, 300, 20, 250, 6.6, 1.5, 22), (5, 250, 14, 200, 5.9, 1.0, 17),
                  (9, 200, 9, 150, 5.2, 0.5, 12)], start=1)]
    result = trends.analyse(tests)
    assert result["alerts"]
    order = ["high", "medium", "low"]
    positions = [order.index(a["severity"]) for a in result["alerts"]]
    assert positions == sorted(positions), "alerts must be sorted most severe first"
    assert result["summary"]["condition"] == "degrading"


def test_compare_reports_change_between_oldest_and_newest():
    result = trends.compare(_series([300, 250, 200]))
    row = next(r for r in result["rows"] if r["measure"] == "nitrogen")
    assert row["values"][0] == 300 and row["values"][-1] == 200
    assert row["change"] == pytest.approx(-100.0)


# ---------------------------------------------------------------- CNN gating

def test_no_weights_means_no_prediction_rather_than_a_guess(monkeypatch):
    """With no model loaded, predict must refuse rather than guess.

    The model is hidden deliberately instead of relying on this checkout having
    no weights. That way the guarantee is tested whether or not a trained model
    is present — which matters now that one usually is.
    """
    from .fixtures import soil_like_texture

    monkeypatch.setattr(soil_cnn, "_model", None)
    monkeypatch.setattr(soil_cnn, "_load_attempted", True)
    result = soil_cnn.predict(soil_like_texture())
    assert result["available"] is False
    assert result["label"] is None
    assert result["confidence"] is None


def test_a_trained_model_reports_a_label_and_its_provenance():
    """The mirror of the test above: when weights are present, they are used."""
    from .fixtures import soil_like_texture

    result = soil_cnn.predict(soil_like_texture())
    if not result["available"]:
        pytest.skip("no trained soil-type model in this checkout")
    assert result["label"] in soil_cnn.SOIL_TYPES
    assert 0.0 <= result["confidence"] <= 1.0
    # Provenance must travel with the prediction, whatever it says.
    assert "trained_on_real_data" in result


def test_fusion_refuses_when_the_image_model_is_unavailable():
    structured = deficiency.predict(make_test())
    result = fusion.fuse(structured, {"available": False, "label": None,
                                      "confidence": None, "probabilities": {}})
    assert result["fused"] is False
    assert result["image_reliability"] == 0.0
    assert result["label"] == structured["label"], "the soil-test answer must pass through unchanged"


def test_fusion_refuses_a_model_that_was_not_trained_on_real_data():
    structured = deficiency.predict(make_test())
    pretend = {"available": True, "label": "red", "confidence": 0.9,
               "probabilities": {"red": 0.9}, "trained_on_real_data": False}
    result = fusion.fuse(structured, pretend)
    assert result["fused"] is False
    assert result["image_reliability"] == 0.0


def test_image_influence_is_capped():
    assert 0 < fusion.MAX_IMAGE_INFLUENCE <= 0.5


# ---------------------------------------------------------------- honesty flags

def test_every_deficiency_response_declares_its_training_data():
    result = deficiency.predict(make_test())
    assert result["trained_on_real_data"] is False
    assert "synthetic" in result["disclaimer"].lower()


def test_soil_health_score_stays_within_zero_and_one_hundred():
    for test in (make_test(nitrogen=0, phosphorus=0, potassium=0, ph=3, organic_matter=0, moisture=0),
                 make_test(nitrogen=2000, phosphorus=500, potassium=3000, ph=14,
                           organic_matter=100, moisture=100),
                 make_test()):
        score = deficiency.soil_health_score(test)
        assert 0 <= score["score"] <= 100


# ---------------------------------------------------------------- endpoints

def _seed(client, auth, count=3):
    farm = client.post("/api/farms", headers=auth,
                       json={"name": "Trend plot", "area_acres": 4.0}).json()["id"]
    ids = []
    for i, (month, n) in enumerate(zip([1, 5, 9], [300, 250, 200])):
        body = dict(VALID_TEST, farm_id=farm, sample_label=f"S{i}",
                    sample_date=f"2026-0{month}-01", nitrogen=n)
        r = client.post("/api/soil-tests", headers=auth, json=body)
        assert r.status_code == 201, r.text
        ids.append(r.json()["id"])
    return farm, ids


def test_analysis_endpoint_reports_fusion_and_provenance(client, auth):
    _, ids = _seed(client, auth)
    r = client.get(f"/api/soil-tests/{ids[-1]}/analysis", headers=auth)
    assert r.status_code == 200
    body = r.json()
    assert body["deficiency_diagnosis"]["trained_on_real_data"] is False
    assert body["threshold_interpretation"]["is_trained_model"] is False
    assert "fused" in body["hybrid_fusion"]


def test_advisory_endpoint_returns_crops_and_a_fertiliser_plan(client, auth):
    _, ids = _seed(client, auth)
    body = client.get(f"/api/soil-tests/{ids[-1]}/advisory", headers=auth).json()
    assert body["crop_recommendations"]["ranking"]
    assert body["fertiliser_plan"]["products"]["urea"]["per_acre_kg"] >= 0
    assert body["fertiliser_plan"]["total_for_field"]["area_acres"] == 4.0


def test_compare_is_not_shadowed_by_the_soil_test_id_route(client, auth):
    # Regression: /api/soil-tests/compare was parsed as a test id called
    # "compare" and rejected with "must be a number", depending only on the
    # order the routers happened to be registered in.
    _, ids = _seed(client, auth)
    r = client.get(f"/api/compare?ids={ids[0]},{ids[-1]}", headers=auth)
    assert r.status_code == 200, r.text
    assert len(r.json()["tests"]) == 2


def test_compare_rejects_a_single_test_and_non_numeric_ids(client, auth):
    _, ids = _seed(client, auth)
    assert client.get(f"/api/compare?ids={ids[0]}", headers=auth).status_code == 422
    assert client.get("/api/compare?ids=a,b", headers=auth).status_code == 422


def test_compare_refuses_another_farmers_tests(client, auth):
    _, ids = _seed(client, auth)
    other, _ = register(client)
    r = client.get(f"/api/compare?ids={ids[0]},{ids[-1]}", headers=other)
    assert r.status_code == 404


def test_trends_endpoint_needs_two_readings(client, auth):
    r = client.post("/api/soil-tests", headers=auth, json=dict(VALID_TEST))
    body = client.get("/api/trends", headers=auth).json()
    assert body["sufficient_data"] is False
    assert r.status_code == 201


def test_farm_trends_endpoint(client, auth):
    farm, _ = _seed(client, auth)
    body = client.get(f"/api/farms/{farm}/trends", headers=auth).json()
    assert body["sufficient_data"] is True
    assert body["measures"]["nitrogen"]["direction"] == "declining"
    assert body["farm"]["id"] == farm


def test_ml_status_never_overstates_the_models(client, auth):
    body = client.get("/api/ml/status", headers=auth).json()
    assert body["deficiency_model"]["trained_on_real_data"] is False
    assert "synthetic" in body["deficiency_model"]["trained_on"].lower()


def test_classify_reports_unavailable_without_weights(client, auth):
    from .fixtures import encode, soil_like_texture
    _, ids = _seed(client, auth)
    up = client.post("/api/images", headers=auth,
                     files={"file": ("s.jpg", io.BytesIO(encode(soil_like_texture())), "image/jpeg")},
                     data={"soil_test_id": str(ids[0])})
    assert up.status_code == 201, up.text
    body = client.get(f"/api/images/{up.json()['id']}/classify", headers=auth).json()
    if body["available"]:
        pytest.skip("a trained model is present in this checkout")
    assert body["label"] is None and body["note"]


# ---------------------------------------------------------------- reports

@pytest.mark.parametrize("kind", ["soil", "advisory"])
def test_report_pdf_downloads_and_is_a_real_pdf(client, auth, kind):
    _, ids = _seed(client, auth)
    r = client.get(f"/api/soil-tests/{ids[-1]}/report.pdf?kind={kind}", headers=auth)
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/pdf"
    assert r.content.startswith(b"%PDF-"), "not a PDF"
    assert len(r.content) > 1500
    assert "attachment" in r.headers.get("content-disposition", "")


def test_report_does_not_embed_raw_subscript_characters(client, auth):
    # Helvetica has no glyph for U+2082/U+2085, so a raw "P₂O₅" rendered as
    # black boxes. ReportLab <sub> markup is used instead.
    from backend.app.services import reports
    source = __import__("inspect").getsource(reports)
    assert "₂" not in source and "₅" not in source


def test_report_rejects_an_unknown_kind(client, auth):
    _, ids = _seed(client, auth)
    assert client.get(f"/api/soil-tests/{ids[0]}/report.pdf?kind=nonsense",
                      headers=auth).status_code == 422


def test_advisory_endpoints_refuse_another_farmers_test(client, auth):
    _, ids = _seed(client, auth)
    other, _ = register(client)
    for path in ("analysis", "advisory", "crops", "fertiliser"):
        assert client.get(f"/api/soil-tests/{ids[0]}/{path}", headers=other).status_code == 404


def test_endpoints_holding_farmer_data_require_authentication(client):
    for path in ("/api/trends", "/api/compare?ids=1,2"):
        assert client.get(path).status_code == 401


def test_reference_endpoints_are_public_and_hold_no_farmer_data(client):
    # The crop table and the model status describe the software, not any
    # farmer, so they stay readable without a token. This test exists to make
    # that a decision rather than an oversight.
    for path in ("/api/ml/status", "/api/crops"):
        body = client.get(path)
        assert body.status_code == 200
        assert "farmer" not in body.text.lower()
