"""Week 7 degradation regression.

The tests that matter most here are the ones asserting that the model REFUSES.
A predictor that always produces a number is easy to write and worthless; the
value is in it declining to speak when the data cannot support a claim.
"""
from __future__ import annotations

import datetime

import pytest

from backend.app.services import regression, trends


class FakeTest:
    """Minimal stand-in for the SoilTest ORM row that trends.analyse reads."""

    def __init__(self, i, day, nitrogen=300.0, phosphorus=15.0, potassium=180.0,
                 ph=6.5, organic_matter=1.8, moisture=22.0):
        self.id = i
        self.sample_date = day
        self.sample_label = f"Test {i}"
        self.nitrogen = nitrogen
        self.phosphorus = phosphorus
        self.potassium = potassium
        self.ph = ph
        self.organic_matter = organic_matter
        self.moisture = moisture
        self.farm = None


def series(values, spacing_days=150, start=datetime.date(2024, 1, 1), **fixed):
    return [FakeTest(i, start + datetime.timedelta(days=i * spacing_days),
                     organic_matter=v, **fixed)
            for i, v in enumerate(values)]


# ---------------------------------------------------------------- refusals

def test_two_readings_cannot_be_fitted():
    assert regression.fit([0.0, 365.0], [1.8, 1.2]) is None


def test_readings_over_a_short_span_are_not_a_long_term_trend():
    """Four readings 18 days apart sit on a perfect line, and must still refuse.

    Soil nutrients move seasonally. A line fitted across under two months
    measures the weather, and reporting it as degradation would be wrong even
    though the arithmetic is impeccable.
    """
    days = [0.0, 6.0, 12.0, 18.0]
    model = regression.fit(days, [1.80, 1.75, 1.70, 1.65])
    assert model is not None
    assert model["r_squared"] == pytest.approx(1.0)
    assert model["p_value"] < 0.001
    assert model["significant"] is False, "a perfect fit over 18 days is not a long-term trend"


def test_noisy_readings_produce_no_trend():
    model = regression.fit([0.0, 150.0, 300.0, 450.0, 600.0], [1.8, 1.4, 1.9, 1.3, 1.85])
    assert model is not None
    assert model["significant"] is False
    assert model["p_value"] > 0.05


def test_no_forecast_without_a_significant_fit():
    days = [0.0, 150.0, 300.0, 450.0, 600.0]
    model = regression.fit(days, [1.8, 1.4, 1.9, 1.3, 1.85])
    assert regression.forecast(model, days, 365.0) is None
    assert regression.project_to_threshold("organic_matter", model, 1.85) is None


def test_identical_readings_are_flat_not_an_error():
    model = regression.fit([0.0, 150.0, 300.0], [1.8, 1.8, 1.8])
    assert model is not None
    assert model["slope_per_year"] == 0.0
    assert model["significant"] is False


# ------------------------------------------------------------- real trends

def test_a_steady_decline_is_detected_with_its_uncertainty():
    days = [0.0, 180.0, 365.0, 545.0, 730.0]
    values = [1.90, 1.72, 1.55, 1.38, 1.20]
    model = regression.fit(days, values)

    assert model["significant"] is True
    assert model["slope_per_year"] < 0
    low, high = model["slope_ci_per_year"]
    assert low < model["slope_per_year"] < high, "the slope must lie inside its own interval"
    assert model["r_squared"] > 0.99


def test_forecast_interval_widens_with_distance():
    days = [0.0, 180.0, 365.0, 545.0, 730.0]
    model = regression.fit(days, [1.90, 1.72, 1.55, 1.38, 1.20])
    near = regression.forecast(model, days, 365.0)
    far = regression.forecast(model, days, 730.0)

    assert near["predicted"] > far["predicted"], "a falling measure keeps falling"
    assert (far["high"] - far["low"]) > (near["high"] - near["low"]), \
        "a prediction further out must be less certain, not equally certain"


def test_projection_to_threshold_is_bracketed():
    days = [0.0, 180.0, 365.0, 545.0, 730.0]
    model = regression.fit(days, [1.90, 1.72, 1.55, 1.38, 1.20])
    p = regression.project_to_threshold("organic_matter", model, 1.20)

    assert p is not None and p["already_crossed"] is False
    assert p["threshold"] == 1.0
    assert p["earliest_years"] <= p["years"]
    if p["latest_years"] is not None:
        assert p["years"] <= p["latest_years"]


def test_a_measure_already_past_its_threshold_is_not_projected():
    days = [0.0, 180.0, 365.0, 545.0, 730.0]
    model = regression.fit(days, [1.40, 1.25, 1.10, 0.95, 0.80])
    p = regression.project_to_threshold("organic_matter", model, 0.80)
    assert p["already_crossed"] is True
    assert p["years"] is None


def test_rising_measure_is_not_projected_at_a_falling_threshold():
    """An improving field must not be told it is about to degrade."""
    days = [0.0, 180.0, 365.0, 545.0, 730.0]
    model = regression.fit(days, [1.20, 1.38, 1.55, 1.72, 1.90])
    assert model["slope_per_year"] > 0
    assert regression.project_to_threshold("organic_matter", model, 1.90) is None


# ------------------------------------------------------- robustness check

def test_one_outlier_is_caught_by_the_robust_slope():
    """Four flat readings and one collapse must not be reported as a trend.

    Least squares alone reads this as a steep decline. Theil-Sen reads it as
    nearly flat, and the disagreement between them is the signal that one
    reading is doing all the work.
    """
    days = [0.0, 150.0, 300.0, 450.0, 600.0]
    model = regression.fit(days, [1.80, 1.78, 1.76, 1.74, 0.40])

    assert model["robust_disagreement"] is True
    assert abs(model["theil_sen_per_year"]) < abs(model["slope_per_year"]) / 2
    assert model["significant"] is False, "one bad reading must not become a degradation alert"


# ---------------------------------------------------- integration + honesty

def test_analyse_reports_the_method_and_claims_no_training():
    result = trends.analyse(series([1.90, 1.72, 1.55, 1.38, 1.20]))
    assert result["method"] == "ols_regression_fitted_per_field"
    assert result["is_trained_model"] is False
    assert "no training corpus" in result["model_description"]


def test_every_measure_carries_an_explanation_even_without_a_trend():
    result = trends.analyse(series([1.8, 1.4, 1.9, 1.3, 1.85]))
    for key, measure in result["measures"].items():
        assert measure["explanation"], f"{key} has no explanation"
        assert measure["projection"] is None


def test_alerts_declare_whether_they_came_from_a_rule_or_the_model():
    result = trends.analyse(series([1.90, 1.72, 1.55, 1.38, 1.20]))
    assert result["alerts"], "a steadily declining field should raise something"
    for alert in result["alerts"]:
        assert alert["source"] in {"rule", "regression"}


def test_regression_alerts_quote_their_own_fit_statistics():
    result = trends.analyse(series([1.90, 1.72, 1.55, 1.38, 1.20]))
    model_alerts = [a for a in result["alerts"] if a["source"] == "regression"]
    assert model_alerts
    for alert in model_alerts:
        assert "p =" in alert["detail"] and "R²" in alert["detail"]


def test_trend_output_is_json_serialisable():
    """numpy scalars serialise fine in Python but break FastAPI's encoder."""
    import json
    json.dumps(trends.analyse(series([1.90, 1.72, 1.55, 1.38, 1.20])))


def test_two_readings_still_return_a_usable_payload():
    result = trends.analyse(series([1.8, 1.4]))
    assert result["sufficient_data"] is True
    assert result["measures"]["organic_matter"]["regression"] is None
    assert "At least 3" in result["measures"]["organic_matter"]["explanation"]
