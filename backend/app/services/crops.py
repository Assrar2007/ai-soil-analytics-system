"""Crop suitability ranking against a soil profile.

The crop table below uses pH ranges, nutrient demand and season/irrigation needs
that are commonly published for Indian conditions. They are reference values
gathered for a demonstration, NOT figures validated by an agronomist for any
particular district, and the scoring weights are a judgement, not a standard.
Treat the ranking as a starting point for a conversation with an extension
officer, never as a planting decision.

Nutrient doses are in kg/ha of N : P2O5 : K2O, the form fertiliser
recommendations are normally written in.
"""
from __future__ import annotations

RULES_VERSION = "crops-1.0"

SEASONS = ["kharif", "rabi", "summer", "perennial"]

# key (stable identifier for translation), name, pH ideal range, pH tolerable range, N:P2O5:K2O kg/ha, seasons, water need
CROPS: list[dict] = [
    {"key": "rice", "name": "Rice", "ph_ideal": (5.5, 6.5), "ph_ok": (5.0, 7.5), "npk": (120, 60, 40),
     "seasons": ["kharif"], "water": "high", "family": "cereal",
     "note": "Tolerates standing water; suited to heavy soils that hold moisture."},
    {"key": "wheat", "name": "Wheat", "ph_ideal": (6.0, 7.5), "ph_ok": (5.5, 8.0), "npk": (120, 60, 40),
     "seasons": ["rabi"], "water": "medium", "family": "cereal",
     "note": "Needs a cool growing period and assured irrigation at crown root stage."},
    {"key": "maize", "name": "Maize", "ph_ideal": (5.5, 7.0), "ph_ok": (5.0, 8.0), "npk": (150, 75, 50),
     "seasons": ["kharif", "rabi"], "water": "medium", "family": "cereal",
     "note": "Heavy nitrogen feeder; responds strongly to split top dressing."},
    {"key": "sorghum", "name": "Sorghum (jowar)", "ph_ideal": (6.0, 7.5), "ph_ok": (5.5, 8.5), "npk": (80, 40, 40),
     "seasons": ["kharif", "rabi"], "water": "low", "family": "cereal",
     "note": "Drought hardy; a dependable choice on light soils with uncertain rain."},
    {"key": "pearl_millet", "name": "Pearl millet (bajra)", "ph_ideal": (6.0, 7.5), "ph_ok": (5.5, 8.5), "npk": (80, 40, 40),
     "seasons": ["kharif", "summer"], "water": "low", "family": "cereal",
     "note": "Very drought tolerant; grows where other cereals fail."},
    {"key": "chickpea", "name": "Chickpea (gram)", "ph_ideal": (6.0, 7.5), "ph_ok": (5.5, 8.5), "npk": (20, 50, 20),
     "seasons": ["rabi"], "water": "low", "family": "pulse",
     "note": "Fixes its own nitrogen, so needs little N but responds to phosphorus."},
    {"key": "pigeonpea", "name": "Pigeon pea (tur)", "ph_ideal": (6.0, 7.5), "ph_ok": (5.0, 8.0), "npk": (25, 50, 25),
     "seasons": ["kharif"], "water": "low", "family": "pulse",
     "note": "Deep rooted and long duration; improves soil structure."},
    {"key": "soybean", "name": "Soybean", "ph_ideal": (6.0, 7.0), "ph_ok": (5.5, 7.5), "npk": (30, 60, 40),
     "seasons": ["kharif"], "water": "medium", "family": "oilseed",
     "note": "Nitrogen fixing; phosphorus is usually the limiting nutrient."},
    {"key": "groundnut", "name": "Groundnut", "ph_ideal": (6.0, 6.5), "ph_ok": (5.5, 7.5), "npk": (25, 50, 40),
     "seasons": ["kharif", "summer"], "water": "medium", "family": "oilseed",
     "note": "Needs calcium at pegging; prefers light, well-drained soil."},
    {"key": "mustard", "name": "Mustard", "ph_ideal": (6.0, 7.5), "ph_ok": (5.5, 8.5), "npk": (80, 40, 40),
     "seasons": ["rabi"], "water": "low", "family": "oilseed",
     "note": "Suits cooler, drier conditions and tolerates mild salinity."},
    {"key": "cotton", "name": "Cotton", "ph_ideal": (6.0, 8.0), "ph_ok": (5.5, 8.5), "npk": (100, 50, 50),
     "seasons": ["kharif"], "water": "medium", "family": "fibre",
     "note": "Tolerates slightly alkaline soil; needs a long frost-free season."},
    {"key": "sugarcane", "name": "Sugarcane", "ph_ideal": (6.0, 7.5), "ph_ok": (5.0, 8.0), "npk": (250, 100, 120),
     "seasons": ["perennial"], "water": "high", "family": "cash",
     "note": "Very heavy feeder and heavy water user; only with assured irrigation."},
    {"key": "potato", "name": "Potato", "ph_ideal": (5.0, 6.5), "ph_ok": (4.8, 7.0), "npk": (150, 80, 100),
     "seasons": ["rabi"], "water": "medium", "family": "vegetable",
     "note": "Prefers acidic soil, which also suppresses common scab."},
    {"key": "tomato", "name": "Tomato", "ph_ideal": (6.0, 7.0), "ph_ok": (5.5, 7.5), "npk": (120, 80, 60),
     "seasons": ["kharif", "rabi"], "water": "medium", "family": "vegetable",
     "note": "Needs steady moisture; swings in watering cause fruit cracking."},
    {"key": "onion", "name": "Onion", "ph_ideal": (6.0, 7.0), "ph_ok": (5.5, 7.5), "npk": (100, 50, 80),
     "seasons": ["rabi"], "water": "medium", "family": "vegetable",
     "note": "Shallow rooted, so needs frequent light irrigation."},
    {"key": "finger_millet", "name": "Finger millet (ragi)", "ph_ideal": (5.0, 7.0), "ph_ok": (4.5, 8.0), "npk": (60, 30, 30),
     "seasons": ["kharif"], "water": "low", "family": "cereal",
     "note": "Tolerates acidic soil and low fertility better than most cereals."},
]

WATER_BY_IRRIGATION = {
    "rainfed": ["low"],
    "tank": ["low", "medium"],
    "well": ["low", "medium"],
    "borewell": ["low", "medium", "high"],
    "canal": ["low", "medium", "high"],
    "drip": ["low", "medium", "high"],
    "sprinkler": ["low", "medium", "high"],
    "other": ["low", "medium", "high"],
}

# Soil-test status -> how well the soil meets a crop's demand.
BANDS = {"nitrogen": (280, 560), "phosphorus": (10, 25), "potassium": (110, 280)}


def _status(value: float, low: float, high: float) -> str:
    if value < low:
        return "low"
    if value > high:
        return "high"
    return "medium"


def _ph_score(ph: float, crop: dict) -> tuple[float, str]:
    lo_i, hi_i = crop["ph_ideal"]
    lo_o, hi_o = crop["ph_ok"]
    if lo_i <= ph <= hi_i:
        return 100.0, f"pH {ph:g} is in this crop's ideal range ({lo_i:g}–{hi_i:g})."
    if lo_o <= ph <= hi_o:
        distance = (lo_i - ph) if ph < lo_i else (ph - hi_i)
        span = max((lo_i - lo_o) if ph < lo_i else (hi_o - hi_i), 1e-6)
        score = 100.0 - 45.0 * min(distance / span, 1.0)
        return score, f"pH {ph:g} is tolerable but outside the ideal {lo_i:g}–{hi_i:g}."
    distance = (lo_o - ph) if ph < lo_o else (ph - hi_o)
    return max(0.0, 45.0 - distance * 25.0), f"pH {ph:g} is outside this crop's workable range ({lo_o:g}–{hi_o:g})."


def _nutrient_score(test, crop: dict) -> tuple[float, list[str]]:
    """How far the soil's supply meets the crop's demand, per nutrient."""
    notes: list[str] = []
    demand_n, demand_p, demand_k = crop["npk"]
    total, weight_sum = 0.0, 0.0
    pairs = [
        ("nitrogen", float(test.nitrogen), demand_n, 150.0, "Nitrogen"),
        ("phosphorus", float(test.phosphorus), demand_p, 80.0, "Phosphorus"),
        ("potassium", float(test.potassium), demand_k, 120.0, "Potassium"),
    ]
    for key, supply, demand, demand_scale, label in pairs:
        low, high = BANDS[key]
        status = _status(supply, low, high)
        # A hungrier crop is penalised more when the soil reads low.
        hunger = min(demand / demand_scale, 1.6)
        base = {"low": 45.0, "medium": 80.0, "high": 100.0}[status]
        score = base - (hunger - 1.0) * 18.0 if status == "low" else base
        weight = 1.0 + (hunger - 1.0) * 0.5
        total += max(0.0, min(100.0, score)) * weight
        weight_sum += weight
        if status == "low":
            notes.append(f"{label} reads low for a crop needing {demand} kg/ha.")
    return (total / weight_sum if weight_sum else 0.0), notes


def rank_crops(test, farm=None, season: str | None = None, limit: int = 8) -> dict:
    """Score every crop against this soil test and return the best matches."""
    irrigation = (getattr(farm, "irrigation_source", None) or "other").lower()
    allowed_water = WATER_BY_IRRIGATION.get(irrigation, WATER_BY_IRRIGATION["other"])
    ph = float(test.ph)
    moisture = float(test.moisture)
    organic = float(test.organic_matter)

    results = []
    for crop in CROPS:
        ph_score, ph_note = _ph_score(ph, crop)
        nutrient_score, nutrient_notes = _nutrient_score(test, crop)

        water_ok = crop["water"] in allowed_water
        water_score = 100.0 if water_ok else 40.0
        water_note = (f"{crop['water'].capitalize()} water need suits {irrigation} irrigation."
                      if water_ok else
                      f"Needs {crop['water']} water, which {irrigation} irrigation may not supply.")

        season_ok = season is None or season in crop["seasons"] or "perennial" in crop["seasons"]
        season_score = 100.0 if season_ok else 0.0

        organic_score = min(100.0, 55.0 + organic * 15.0)
        moisture_score = max(0.0, 100.0 - abs(moisture - 25.0) * 2.5)

        score = (ph_score * 0.30 + nutrient_score * 0.32 + water_score * 0.15
                 + organic_score * 0.10 + moisture_score * 0.08 + season_score * 0.05)

        reasons = [ph_note, water_note] + nutrient_notes
        if not season_ok:
            reasons.append(f"Not normally grown in the {season} season.")
        if organic < 1:
            reasons.append("Organic matter below 1% limits yield for most crops.")

        results.append({
            # The stable key, not the display name: the frontend translates by
            # key, and renaming a crop's English label must not break that.
            "key": crop["key"],
            "crop": crop["name"],
            "family": crop["family"],
            "score": round(score, 1),
            "suitability": ("Highly suitable" if score >= 80 else
                            "Suitable" if score >= 65 else
                            "Marginal" if score >= 50 else "Not recommended"),
            "ph_ideal": list(crop["ph_ideal"]),
            "recommended_npk_kg_ha": {"N": crop["npk"][0], "P2O5": crop["npk"][1], "K2O": crop["npk"][2]},
            "seasons": crop["seasons"],
            "water_need": crop["water"],
            "note": crop["note"],
            "reasons": reasons,
        })

    results.sort(key=lambda r: (-r["score"], r["crop"]))
    return {
        "method": "knowledge_based_ranking",
        "rules_version": RULES_VERSION,
        "is_trained_model": False,
        "considered": {
            "ph": ph, "moisture": moisture, "organic_matter": organic,
            "nitrogen": float(test.nitrogen), "phosphorus": float(test.phosphorus),
            "potassium": float(test.potassium),
            "season": season, "irrigation_source": irrigation,
            "farm": getattr(farm, "name", None),
        },
        "ranking": results[:limit],
        "disclaimer": "Ranked against commonly published pH ranges and nutrient demands. These are "
                      "reference values for a demonstration, not advice validated for your district, "
                      "and the weighting is a judgement rather than a standard. Confirm with a local "
                      "agricultural extension officer before planting.",
    }
