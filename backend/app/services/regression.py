"""Long-term degradation regression (Week 7).

What this is, precisely, because the distinction matters when presenting it:

    This fits a regression model to one field's own readings, at request time.
    It is NOT a model trained on a corpus of other farms' histories. There is
    no training set, no accuracy figure, and nothing was learned in advance.

That is the honest description, and it is also the statistically defensible
one. With four to ten readings from a single field, a model trained elsewhere
would carry assumptions from soils and climates that may have nothing to do
with this field. Fitting the field's own data and reporting how uncertain the
fit is says less, but everything it says is about this field.

Three things are computed per measure:

    1. Ordinary least squares with inference — slope, standard error, t, p,
       R-squared, and a 95% confidence interval on the slope. The p-value is
       what lets the system refuse: with three scattered readings the slope is
       not distinguishable from zero and no trend is reported at all.

    2. Theil-Sen slope — the median of all pairwise slopes. One mis-recorded
       reading moves the least-squares line a long way and the Theil-Sen line
       barely at all, so a large gap between the two is itself a warning that
       one reading is doing most of the work.

    3. A projection to the measure's critical threshold, with an interval
       derived from the confidence interval on the slope. "Organic matter
       reaches 1% in about 3 years, somewhere between 2 and 9" is a degradation
       prediction a farmer can act on; "the slope is -0.0004 per day" is not.

Forecasts use a prediction interval, not a confidence interval: a confidence
interval covers where the regression line lies, which is narrower and would
overstate how well the next single reading can be known.
"""
from __future__ import annotations

import numpy as np
from scipy import stats

# Minimum readings before a regression is attempted at all. Two points define a
# line exactly and leave no residual degrees of freedom, so no uncertainty can
# be estimated from them; three is the lowest number that permits inference.
MIN_POINTS = 3

# Minimum days the readings must span. Soil nutrients move seasonally, so a
# "trend" fitted across three weeks is measuring weather, not degradation.
MIN_SPAN_DAYS = 60.0

# A slope is reported as a trend only below this p-value.
ALPHA = 0.05

# The level at which each measure becomes a practical problem, and the
# direction of travel that reaches it. Sources are the same published bands
# used elsewhere in the project; see docs/MODEL_EVALUATION.md.
CRITICAL = {
    "nitrogen": [(280.0, "falling", "drops into the low band")],
    "phosphorus": [(10.0, "falling", "drops into the low band")],
    "potassium": [(110.0, "falling", "drops into the low band")],
    "organic_matter": [(1.0, "falling", "falls below 1%, where soil holds little water or nutrient")],
    "ph": [(5.5, "falling", "turns strongly acidic"),
           (8.5, "rising", "turns strongly alkaline")],
    "moisture": [(12.0, "falling", "reaches the dry threshold")],
}

# Projections are not extrapolated beyond this, whatever the arithmetic says.
# A straight line fitted to five readings says nothing credible about year 20.
MAX_PROJECTION_YEARS = 20.0


def fit(days: list[float], values: list[float]) -> dict | None:
    """Fit OLS with inference to one measure. None when the data cannot support it.

    `days` are days since the first reading; `values` are in the measure's own
    units. Returns slope in units per day alongside the per-year figure, since
    per-year is what gets displayed and per-day is what gets used.
    """
    n = len(days)
    if n < MIN_POINTS:
        return None

    x = np.asarray(days, dtype=float)
    y = np.asarray(values, dtype=float)

    span = float(x.max() - x.min())
    if span <= 0:
        return None

    # All readings identical: a real and perfectly flat result, but linregress
    # returns a NaN p-value for it, so it is handled here rather than below.
    if float(np.ptp(y)) == 0.0:
        return {
            "n": n, "span_days": span,
            "slope_per_day": 0.0, "slope_per_year": 0.0, "intercept": float(y[0]),
            "stderr_per_year": 0.0, "t_statistic": 0.0, "p_value": 1.0,
            "r_squared": 1.0, "residual_std": 0.0,
            "slope_ci_per_year": [0.0, 0.0],
            "theil_sen_per_year": 0.0, "robust_disagreement": False,
            "significant": False, "degrees_of_freedom": n - 2,
        }

    result = stats.linregress(x, y)
    slope = float(result.slope)
    intercept = float(result.intercept)
    stderr = float(result.stderr)
    p_value = float(result.pvalue)
    r_squared = float(result.rvalue) ** 2

    df = n - 2
    t_critical = float(stats.t.ppf(1 - ALPHA / 2, df))
    ci_low = (slope - t_critical * stderr) * 365.0
    ci_high = (slope + t_critical * stderr) * 365.0

    # Residual standard error, needed for prediction intervals.
    predicted = intercept + slope * x
    residuals = y - predicted
    residual_std = float(np.sqrt(np.sum(residuals ** 2) / df)) if df > 0 else 0.0

    # Theil-Sen: median of pairwise slopes, resistant to one bad reading.
    theil_sen = float(stats.theilslopes(y, x, alpha=1 - ALPHA)[0])

    # Flag when the robust slope disagrees with least squares about either the
    # size or the direction of the trend. Either way, one reading is dominating.
    disagreement = False
    if abs(slope) > 1e-12:
        ratio = theil_sen / slope
        disagreement = ratio < 0.5 or ratio > 2.0
    elif abs(theil_sen) > 1e-12:
        disagreement = True

    significant = bool(p_value < ALPHA and span >= MIN_SPAN_DAYS)

    return {
        "n": n,
        "span_days": span,
        "slope_per_day": slope,
        "slope_per_year": slope * 365.0,
        "intercept": intercept,
        "stderr_per_year": stderr * 365.0,
        "t_statistic": slope / stderr if stderr else 0.0,
        "p_value": p_value,
        "r_squared": r_squared,
        "residual_std": residual_std,
        "slope_ci_per_year": [ci_low, ci_high],
        "theil_sen_per_year": theil_sen * 365.0,
        "robust_disagreement": disagreement,
        "significant": significant,
        "degrees_of_freedom": df,
    }


def forecast(model: dict, days: list[float], horizon_days: float) -> dict | None:
    """Predict the value `horizon_days` past the last reading, with an interval.

    The interval is a prediction interval for a single future reading, which
    widens with distance from the centre of the data. Returns None when the fit
    was not significant: projecting an insignificant slope forward produces a
    confident-looking number built on nothing.
    """
    if not model or not model["significant"]:
        return None

    x = np.asarray(days, dtype=float)
    n = model["n"]
    df = model["degrees_of_freedom"]
    if df <= 0:
        return None

    x0 = float(x.max()) + horizon_days
    centre = float(x.mean())
    sxx = float(np.sum((x - centre) ** 2))
    if sxx <= 0:
        return None

    point = model["intercept"] + model["slope_per_day"] * x0
    t_critical = float(stats.t.ppf(1 - ALPHA / 2, df))
    margin = t_critical * model["residual_std"] * np.sqrt(1 + 1 / n + (x0 - centre) ** 2 / sxx)

    return {
        "horizon_days": int(horizon_days),
        "horizon_label": _horizon_label(horizon_days),
        "predicted": round(float(point), 2),
        "low": round(float(point - margin), 2),
        "high": round(float(point + margin), 2),
    }


def project_to_threshold(measure: str, model: dict, latest: float) -> dict | None:
    """When this measure reaches its critical level, if it is heading there.

    The interval comes from the confidence interval on the slope: the fastest
    credible decline gives the earliest crossing, the slowest the latest. When
    the slow end of the interval would take longer than MAX_PROJECTION_YEARS,
    the upper bound is reported as open-ended rather than invented.
    """
    if not model or not model["significant"]:
        return None

    thresholds = CRITICAL.get(measure)
    if not thresholds:
        return None

    slope_year = model["slope_per_year"]
    if abs(slope_year) < 1e-9:
        return None

    heading = "falling" if slope_year < 0 else "rising"

    for level, direction, description in thresholds:
        if direction != heading:
            continue
        # Already past it: that is a current problem, not a projection.
        if (heading == "falling" and latest <= level) or (heading == "rising" and latest >= level):
            return {
                "measure": measure, "threshold": level, "description": description,
                "already_crossed": True, "years": None, "earliest_years": None,
                "latest_years": None,
            }

        gap = level - latest  # negative when falling, positive when rising
        years = gap / slope_year
        if years <= 0 or years > MAX_PROJECTION_YEARS:
            continue

        # Faster and slower credible slopes, from the confidence interval.
        ci_low, ci_high = model["slope_ci_per_year"]
        candidates = []
        for candidate_slope in (ci_low, ci_high):
            if abs(candidate_slope) < 1e-9:
                continue
            candidate_years = gap / candidate_slope
            if candidate_years > 0:
                candidates.append(candidate_years)

        earliest = min(candidates) if candidates else years
        latest_years = max(candidates) if candidates else years
        open_ended = latest_years > MAX_PROJECTION_YEARS

        return {
            "measure": measure,
            "threshold": level,
            "description": description,
            "already_crossed": False,
            "years": round(years, 1),
            "earliest_years": round(earliest, 1),
            "latest_years": None if open_ended else round(latest_years, 1),
            "open_ended": open_ended,
        }
    return None


def explain(model: dict | None, measure_label: str) -> str:
    """One sentence a farmer can read, including the reason when there is no trend."""
    if model is None:
        return (f"Not enough readings to fit a trend for {measure_label}. "
                f"At least {MIN_POINTS} are needed.")
    if model["span_days"] < MIN_SPAN_DAYS:
        return (f"The readings for {measure_label} span only {int(model['span_days'])} days. "
                f"Seasonal change over so short a period cannot be told apart from a long-term "
                f"trend, so none is reported.")
    if not model["significant"]:
        return (f"No statistically significant trend in {measure_label} "
                f"(p = {model['p_value']:.2f}). The readings vary too much around the line "
                f"for the slope to be told apart from no change at all.")

    direction = "falling" if model["slope_per_year"] < 0 else "rising"
    sentence = (f"{measure_label} is {direction} by about "
                f"{abs(model['slope_per_year']):.2f} per year "
                f"(p = {model['p_value']:.3f}, R² = {model['r_squared']:.2f}).")
    if model["robust_disagreement"]:
        sentence += (" A robust re-fit disagrees with this slope, which usually means one "
                     "reading is driving most of it — worth checking that reading before acting.")
    return sentence


def _horizon_label(days: float) -> str:
    if days >= 365:
        years = days / 365.0
        return f"{years:.0f} year" + ("s" if years >= 2 else "")
    months = round(days / 30.0)
    return f"{months} months"
