"""RULE-BASED soil test interpretation (demonstration only).

There is NO trained model here. Rules are simple threshold look-ups. The NPK
bands below follow the low/medium/high soil-test rating bands widely used in
Indian soil-health-card style reports (kg/ha). They have NOT been validated by
this project for any specific crop, region or lab method and must be reviewed
by the mentor or an agronomist before real use.
"""
RULES_VERSION = "demo-1.0"

NUTRIENT_BANDS = {  # (low_below, high_above) in kg/ha
    "nitrogen": (280, 560),
    "phosphorus": (10, 25),
    "potassium": (110, 280),
}

PH_BANDS = [
    (0, 4.5, "Extremely acidic"),
    (4.5, 5.5, "Strongly acidic"),
    (5.5, 6.5, "Slightly acidic"),
    (6.5, 7.5, "Neutral"),
    (7.5, 8.5, "Moderately alkaline"),
    (8.5, 14.01, "Strongly alkaline"),
]

# Illustrative, generic examples only — not a recommendation for any farm.
PH_EXAMPLE_CROPS = {
    "Extremely acidic": [],
    "Strongly acidic": ["tea", "potato", "pineapple"],
    "Slightly acidic": ["maize", "rice", "groundnut", "most vegetables"],
    "Neutral": ["wheat", "soybean", "most vegetables", "pulses"],
    "Moderately alkaline": ["barley", "cotton", "sugar beet"],
    "Strongly alkaline": [],
}

NUTRIENT_NOTES = {
    "low": "Below the low threshold; a soil lab may recommend adding this nutrient.",
    "medium": "Within the medium band.",
    "high": "Above the high threshold; extra application is usually unnecessary.",
}


def _band(value: float, low: float, high: float) -> str:
    if value < low:
        return "low"
    if value > high:
        return "high"
    return "medium"


def interpret(test) -> dict:
    nutrients = {}
    for name, (low, high) in NUTRIENT_BANDS.items():
        value = float(getattr(test, name))
        status = _band(value, low, high)
        nutrients[name] = {"value_kg_ha": value, "status": status,
                           "bands_kg_ha": {"low_below": low, "high_above": high}, "note": NUTRIENT_NOTES[status]}

    ph = float(test.ph)
    ph_class = next(label for lo, hi, label in PH_BANDS if lo <= ph < hi)
    observations = []
    if ph < 3.5 or ph > 10:
        observations.append("pH is outside the range normally seen in agricultural soils; re-check the measurement.")
    if ph_class in ("Extremely acidic", "Strongly alkaline"):
        observations.append("pH is extreme; most crops need soil amendment (e.g. liming or gypsum) on expert advice.")
    if float(test.organic_matter) < 1:
        observations.append("Organic matter below 1% is generally considered low.")
    if float(test.moisture) < 10:
        observations.append("Moisture below 10% suggests dry soil at sampling time.")

    return {
        "method": "rule_based",
        "rules_version": RULES_VERSION,
        "is_trained_model": False,
        "disclaimer": "Demonstration rules only. Not validated agronomic advice. Thresholds must be confirmed "
                      "with a soil-testing lab or agronomist for your region, crop and lab method.",
        "nutrients": nutrients,
        "ph": {"value": ph, "class": ph_class, "example_crops_often_grown": PH_EXAMPLE_CROPS[ph_class]},
        "observations": observations,
    }
