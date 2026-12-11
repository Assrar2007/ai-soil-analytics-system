"""Soil history, trend analysis and degradation alerts (Week 7).

Works on the farmer's own saved soil tests — no model and no outside data. The
direction of "better" differs per measure, which is the part worth getting
right:

    N, P, K, organic matter   higher is better, up to the published adequate band
    pH                        closer to neutral (6.75) is better in both directions
    moisture                  closer to 25% is better in both directions

So a pH falling from 8.5 to 7.5 is an improvement, while a pH falling from 7.0
to 6.0 is a decline. Treating every downward line as bad would be wrong.
"""
from __future__ import annotations

from datetime import date

from . import regression

# Horizons the degradation predictor reports, in days.
FORECAST_HORIZONS = [365.0, 730.0]

MEASURES = ["nitrogen", "phosphorus", "potassium", "ph", "organic_matter", "moisture"]
MEASURE_LABELS = {
    "nitrogen": "Nitrogen (N)", "phosphorus": "Phosphorus (P)", "potassium": "Potassium (K)",
    "ph": "pH", "organic_matter": "Organic matter", "moisture": "Moisture",
}
# Labels for running text, where "phosphorus (p)" and "ph" read badly.
PLAIN_NAMES = {
    "nitrogen": "nitrogen", "phosphorus": "phosphorus", "potassium": "potassium",
    "ph": "pH", "organic_matter": "organic matter", "moisture": "moisture",
}
UNITS = {"nitrogen": "kg/ha", "phosphorus": "kg/ha", "potassium": "kg/ha",
         "ph": "", "organic_matter": "%", "moisture": "%"}

# Measures where moving towards a target is the improvement, not simply rising.
TARGETS = {"ph": 6.75, "moisture": 25.0}
BANDS = {"nitrogen": (280, 560), "phosphorus": (10, 25), "potassium": (110, 280)}

# A change smaller than this is treated as noise rather than a trend.
NOISE_FLOOR = {"nitrogen": 15.0, "phosphorus": 1.5, "potassium": 12.0,
               "ph": 0.15, "organic_matter": 0.15, "moisture": 2.0}


def _slope(xs: list[float], ys: list[float]) -> float:
    """Least-squares slope, in units per day."""
    n = len(xs)
    if n < 2:
        return 0.0
    mean_x = sum(xs) / n
    mean_y = sum(ys) / n
    denominator = sum((x - mean_x) ** 2 for x in xs)
    if denominator == 0:
        return 0.0
    return sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys)) / denominator


def _direction(measure: str, first: float, last: float) -> str:
    """improving, declining or stable, taking the measure's own ideal into account."""
    change = last - first
    if abs(change) < NOISE_FLOOR[measure]:
        return "stable"
    if measure in TARGETS:
        target = TARGETS[measure]
        return "improving" if abs(last - target) < abs(first - target) else "declining"
    return "improving" if change > 0 else "declining"


def _status(measure: str, value: float) -> str:
    if measure in BANDS:
        low, high = BANDS[measure]
        return "low" if value < low else "high" if value > high else "medium"
    if measure == "ph":
        return "acidic" if value < 5.5 else "alkaline" if value > 8.5 else "near neutral"
    if measure == "organic_matter":
        return "low" if value < 1.0 else "medium" if value < 3.0 else "good"
    return "dry" if value < 12 else "wet" if value > 40 else "adequate"


def analyse(tests: list) -> dict:
    """Trend analysis over soil tests, oldest first."""
    ordered = sorted(tests, key=lambda t: (t.sample_date, t.id))
    if len(ordered) < 2:
        return {
            "sufficient_data": False,
            "test_count": len(ordered),
            "message": "At least two soil tests are needed before a trend can be shown. "
                       "Record another sample from the same field to start tracking change.",
            "series": {}, "measures": {}, "alerts": [], "summary": None,
        }

    first_date: date = ordered[0].sample_date
    days = [float((t.sample_date - first_date).days) for t in ordered]
    span_days = days[-1] - days[0]

    series: dict[str, list[dict]] = {}
    measures: dict[str, dict] = {}
    alerts: list[dict] = []

    for measure in MEASURES:
        values = [float(getattr(t, measure)) for t in ordered]
        series[measure] = [
            {"soil_test_id": t.id, "label": t.sample_label,
             "date": t.sample_date.isoformat(), "value": v}
            for t, v in zip(ordered, values)
        ]
        first, last = values[0], values[-1]
        change = last - first
        percent = (change / first * 100.0) if first else None
        slope_per_day = _slope(days, values)
        direction = _direction(measure, first, last)

        # Week 7 regression predictor: fitted to this field's own readings.
        model = regression.fit(days, values)
        forecasts = []
        projection = None
        if model is not None:
            forecasts = [f for f in (regression.forecast(model, days, h)
                                     for h in FORECAST_HORIZONS) if f]
            projection = regression.project_to_threshold(measure, model, last)
            if projection is not None and not projection.get("already_crossed"):
                alerts.append(_projection_alert(measure, projection, model))

        measures[measure] = {
            "label": MEASURE_LABELS[measure],
            "unit": UNITS[measure],
            "first": round(first, 2),
            "latest": round(last, 2),
            "change": round(change, 2),
            "percent_change": round(percent, 1) if percent is not None else None,
            "direction": direction,
            "slope_per_year": round(slope_per_day * 365.0, 3),
            "minimum": round(min(values), 2),
            "maximum": round(max(values), 2),
            "current_status": _status(measure, last),
            "regression": _public_model(model),
            "forecasts": forecasts,
            "projection": projection,
            "explanation": regression.explain(model, MEASURE_LABELS[measure]),
        }
        alerts.extend(_alerts_for(measure, first, last, change, percent, span_days))

    declining = [m for m, d in measures.items() if d["direction"] == "declining"]
    improving = [m for m, d in measures.items() if d["direction"] == "improving"]

    if len(declining) >= 4:
        condition, headline = "degrading", "Most measures are declining across this period."
    elif len(declining) >= 2:
        condition, headline = "watch", "Several measures are declining; worth acting on now."
    elif improving and not declining:
        condition, headline = "improving", "Every measure that moved has moved in the right direction."
    else:
        condition, headline = "stable", "No strong trend either way over this period."

    return {
        "sufficient_data": True,
        "test_count": len(ordered),
        "from_date": ordered[0].sample_date.isoformat(),
        "to_date": ordered[-1].sample_date.isoformat(),
        "span_days": int(span_days),
        "series": series,
        "measures": measures,
        "alerts": sorted(alerts, key=lambda a: {"high": 0, "medium": 1, "low": 2}[a["severity"]]),
        "summary": {
            "condition": condition,
            "headline": headline,
            "improving": [MEASURE_LABELS[m] for m in improving],
            "declining": [MEASURE_LABELS[m] for m in declining],
            "stable": [MEASURE_LABELS[m] for m, d in measures.items() if d["direction"] == "stable"],
        },
        "method": "ols_regression_fitted_per_field",
        "is_trained_model": False,
        "model_description": (
            "Ordinary least squares fitted to this field's own readings at request time, "
            "with a Theil-Sen robust slope as a cross-check. Trends are reported only where "
            f"p < {regression.ALPHA}, at least {regression.MIN_POINTS} readings exist and they "
            f"span at least {int(regression.MIN_SPAN_DAYS)} days. Nothing here was trained on "
            "other farms: there is no training corpus and no accuracy figure, because the model "
            "is fitted to your data rather than learned in advance."
        ),
        "note": "Short gaps between samples and seasonal variation can both look like a trend, "
                "so read these alongside how the field was managed. Where a measure shows no "
                "trend, the reason is given rather than a slope with no support behind it.",
    }


def _public_model(model: dict | None) -> dict | None:
    """The fit statistics worth exposing, rounded for display."""
    if model is None:
        return None
    return {
        "readings": model["n"],
        "span_days": int(model["span_days"]),
        "slope_per_year": round(model["slope_per_year"], 3),
        "slope_ci_per_year": [round(v, 3) for v in model["slope_ci_per_year"]],
        "robust_slope_per_year": round(model["theil_sen_per_year"], 3),
        "robust_disagreement": model["robust_disagreement"],
        "p_value": round(model["p_value"], 4),
        "r_squared": round(model["r_squared"], 3),
        "significant": model["significant"],
    }


def _projection_alert(measure: str, projection: dict, model: dict) -> dict:
    """An alert built from a threshold projection, with its uncertainty attached."""
    years = projection["years"]
    earliest = projection["earliest_years"]
    latest = projection["latest_years"]
    if latest is None:
        span = f"earliest about {earliest:g} years; the slower end of the range is beyond 20 years"
    else:
        span = f"range {earliest:g} to {latest:g} years"

    severity = "high" if years <= 5 else "medium"
    return {
        "source": "regression",
        "severity": severity,
        "measure": measure,
        "title": f"{MEASURE_LABELS[measure]} is projected to reach a critical level",
        "detail": (f"At the fitted rate, {PLAIN_NAMES[measure]} "
                   f"{projection['description']} in about {years:g} years ({span}). "
                   f"Fitted on {model['n']} readings, p = {model['p_value']:.3f}, "
                   f"R² = {model['r_squared']:.2f}."),
        "action": "Projection assumes management continues unchanged — it is a reason to change "
                  "it, not a forecast of what must happen. Re-test after the next harvest to "
                  "check whether the trend holds.",
    }


def _alerts_for(measure: str, first: float, last: float, change: float,
                percent: float | None, span_days: float) -> list[dict]:
    out: list[dict] = []

    if measure == "organic_matter":
        if change < -0.2 and last < 1.0:
            out.append({
                "source": "rule",
                "severity": "high", "measure": measure,
                "title": "Organic matter is falling and is already low",
                "detail": f"Down from {first:g}% to {last:g}%. Below 1% the soil holds little "
                          f"water or nutrient.",
                "action": "Add farmyard manure or compost every season, grow a green manure crop, "
                          "and stop burning residue.",
            })
        elif change < -0.3:
            out.append({
                "source": "rule",
                "severity": "medium", "measure": measure,
                "title": "Organic matter is falling",
                "detail": f"Down from {first:g}% to {last:g}% over this period.",
                "action": "Return crop residue and add organic manure before the next sowing.",
            })

    if measure in BANDS:
        low, _ = BANDS[measure]
        if percent is not None and percent < -25 and last < low:
            out.append({
                "source": "rule",
                "severity": "high", "measure": measure,
                "title": f"{MEASURE_LABELS[measure]} has dropped sharply and now reads low",
                "detail": f"Down {abs(percent):.0f}% from {first:g} to {last:g} kg/ha.",
                "action": "Raise the dose of this nutrient for the coming crop and re-test after harvest.",
            })
        elif percent is not None and percent < -20:
            out.append({
                "source": "rule",
                "severity": "medium", "measure": measure,
                "title": f"{MEASURE_LABELS[measure]} is being drawn down",
                "detail": f"Down {abs(percent):.0f}% from {first:g} to {last:g} kg/ha.",
                "action": "Removal is outpacing replacement. Review the fertiliser plan.",
            })

    if measure == "ph":
        drift = abs(last - TARGETS["ph"]) - abs(first - TARGETS["ph"])
        if drift > 0.3 and (last < 5.5 or last > 8.5):
            out.append({
                "source": "rule",
                "severity": "high", "measure": measure,
                "title": "pH is drifting away from neutral",
                "detail": f"Moved from {first:g} to {last:g}, which is outside the workable range.",
                "action": "Acidic soil needs lime; alkaline soil needs gypsum. Get a lime or gypsum "
                          "requirement test before applying either.",
            })
        elif drift > 0.4:
            out.append({
                "source": "rule",
                "severity": "medium", "measure": measure,
                "title": "pH is moving away from neutral",
                "detail": f"Moved from {first:g} to {last:g}.",
                "action": "Keep watching. Continued drift will start to lock up nutrients.",
            })

    if measure == "moisture" and last < 10 and change < 0:
        out.append({
            "source": "rule",
                "severity": "medium", "measure": measure,
            "title": "Soil is drying out between samples",
            "detail": f"Moisture fell from {first:g}% to {last:g}%.",
            "action": "Mulch the surface and review irrigation scheduling.",
        })
    return out


def compare(tests: list) -> dict:
    """Side-by-side comparison of two or more specific soil tests."""
    ordered = sorted(tests, key=lambda t: (t.sample_date, t.id))
    rows = []
    for measure in MEASURES:
        values = [float(getattr(t, measure)) for t in ordered]
        first, last = values[0], values[-1]
        rows.append({
            "measure": measure,
            "label": MEASURE_LABELS[measure],
            "unit": UNITS[measure],
            "values": [round(v, 2) for v in values],
            "change": round(last - first, 2),
            "percent_change": round((last - first) / first * 100.0, 1) if first else None,
            "direction": _direction(measure, first, last),
        })
    return {
        "tests": [{"id": t.id, "label": t.sample_label, "date": t.sample_date.isoformat(),
                   "farm": t.farm.name if t.farm else None} for t in ordered],
        "rows": rows,
        "note": "Change and direction compare the oldest and newest of the selected tests.",
    }
