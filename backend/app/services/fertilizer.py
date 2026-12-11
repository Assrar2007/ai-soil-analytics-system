"""Fertiliser requirement calculator and application schedule.

The nutrient content of each product is fixed by its chemistry and is not in
dispute:

    Urea          46% N
    DAP           18% N and 46% P2O5
    MOP           60% K2O
    FYM           bulky organic manure, applied by the tonne

What IS a judgement, and is flagged as such in the output: the soil-test
adjustment factors (apply more when a nutrient reads low, less when it reads
high) and the three-stage split. Both follow common extension practice, but the
exact figures vary by state, crop and season. Confirm them locally.

All arithmetic is deterministic and unit-tested; a farmer acting on a wrong
number wastes money, so the conversions are exact rather than approximate.
"""
from __future__ import annotations

import math

RULES_VERSION = "fertiliser-1.0"

ACRES_PER_HECTARE = 2.4710538147
BAG_KG = 50.0

PRODUCTS = {
    "urea": {"name": "Urea", "N": 0.46, "P2O5": 0.0, "K2O": 0.0, "bag_kg": 50},
    "dap": {"name": "DAP (di-ammonium phosphate)", "N": 0.18, "P2O5": 0.46, "K2O": 0.0, "bag_kg": 50},
    "mop": {"name": "MOP (muriate of potash)", "N": 0.0, "P2O5": 0.0, "K2O": 0.60, "bag_kg": 50},
}

# Soil-test status -> multiplier on the crop's recommended dose.
ADJUSTMENT = {"low": 1.25, "medium": 1.0, "high": 0.60}

BANDS = {"nitrogen": (280, 560), "phosphorus": (10, 25), "potassium": (110, 280)}

# Organic matter % -> farmyard manure, tonnes per hectare.
FYM_BY_ORGANIC_MATTER = [(0.5, 12.5), (1.0, 10.0), (2.0, 7.5), (3.0, 5.0), (float("inf"), 2.5)]


def _status(value: float, low: float, high: float) -> str:
    if value < low:
        return "low"
    if value > high:
        return "high"
    return "medium"


def _bags(kg: float, bag_kg: float = BAG_KG) -> int:
    """Whole bags, rounded up: you cannot buy part of a bag."""
    return int(math.ceil(kg / bag_kg - 1e-9)) if kg > 0 else 0


def _fym_tonnes(organic_matter: float) -> float:
    for threshold, tonnes in FYM_BY_ORGANIC_MATTER:
        if organic_matter < threshold:
            return tonnes
    return 2.5


def calculate(test, crop: dict | None = None, area_acres: float | None = None) -> dict:
    """Work out fertiliser quantities for one soil test and one crop.

    `crop` is an entry from crops.CROPS. Without one, a general-purpose cereal
    dose is used and the output says so.
    """
    if crop is None:
        crop = {"key": None, "name": "General cereal (no crop chosen)", "npk": (100, 50, 50)}
        crop_assumed = True
    else:
        crop_assumed = False

    demand_n, demand_p, demand_k = crop["npk"]

    statuses = {
        "nitrogen": _status(float(test.nitrogen), *BANDS["nitrogen"]),
        "phosphorus": _status(float(test.phosphorus), *BANDS["phosphorus"]),
        "potassium": _status(float(test.potassium), *BANDS["potassium"]),
    }
    need_n = demand_n * ADJUSTMENT[statuses["nitrogen"]]
    need_p = demand_p * ADJUSTMENT[statuses["phosphorus"]]
    need_k = demand_k * ADJUSTMENT[statuses["potassium"]]

    # Phosphorus is supplied by DAP, which also brings nitrogen. Meet P first,
    # then make up the remaining N with urea, so N is not over-applied.
    dap_kg = need_p / PRODUCTS["dap"]["P2O5"] if need_p > 0 else 0.0
    n_from_dap = dap_kg * PRODUCTS["dap"]["N"]
    urea_kg = max(0.0, (need_n - n_from_dap) / PRODUCTS["urea"]["N"])
    mop_kg = need_k / PRODUCTS["mop"]["K2O"] if need_k > 0 else 0.0
    fym_t = _fym_tonnes(float(test.organic_matter))

    def per_area(per_ha: float) -> dict:
        per_acre = per_ha / ACRES_PER_HECTARE
        return {
            "per_hectare_kg": round(per_ha, 1),
            "per_acre_kg": round(per_acre, 1),
            "bags_per_hectare": _bags(per_ha),
            "bags_per_acre": _bags(per_acre),
        }

    products = {
        "urea": {**PRODUCTS["urea"], **per_area(urea_kg),
                 "supplies": f"{round(urea_kg * 0.46, 1)} kg N per hectare"},
        "dap": {**PRODUCTS["dap"], **per_area(dap_kg),
                "supplies": f"{round(dap_kg * 0.46, 1)} kg P2O5 and {round(n_from_dap, 1)} kg N per hectare"},
        "mop": {**PRODUCTS["mop"], **per_area(mop_kg),
                "supplies": f"{round(mop_kg * 0.60, 1)} kg K2O per hectare"},
    }

    total_for_field = None
    if area_acres:
        total_for_field = {
            "area_acres": round(float(area_acres), 2),
            "urea_kg": round(urea_kg / ACRES_PER_HECTARE * float(area_acres), 1),
            "dap_kg": round(dap_kg / ACRES_PER_HECTARE * float(area_acres), 1),
            "mop_kg": round(mop_kg / ACRES_PER_HECTARE * float(area_acres), 1),
            "fym_tonnes": round(fym_t / ACRES_PER_HECTARE * float(area_acres), 2),
            "urea_bags": _bags(urea_kg / ACRES_PER_HECTARE * float(area_acres)),
            "dap_bags": _bags(dap_kg / ACRES_PER_HECTARE * float(area_acres)),
            "mop_bags": _bags(mop_kg / ACRES_PER_HECTARE * float(area_acres)),
        }

    return {
        "method": "knowledge_based_calculation",
        "rules_version": RULES_VERSION,
        "is_trained_model": False,
        "crop_key": crop.get("key"),
        "crop": crop["name"],
        "crop_assumed": crop_assumed,
        "soil_status": statuses,
        "adjustment_applied": {k: ADJUSTMENT[v] for k, v in statuses.items()},
        "nutrient_requirement_kg_ha": {
            "N": round(need_n, 1), "P2O5": round(need_p, 1), "K2O": round(need_k, 1),
        },
        "products": products,
        "organic_manure": {
            "name": "Farmyard manure (FYM)",
            "tonnes_per_hectare": fym_t,
            "tonnes_per_acre": round(fym_t / ACRES_PER_HECTARE, 2),
            "why": f"Organic matter is {float(test.organic_matter):g}%; FYM is the usual way to raise it.",
        },
        "total_for_field": total_for_field,
        "schedule": _schedule(urea_kg, dap_kg, mop_kg, fym_t),
        "disclaimer": "Product nutrient percentages are fixed by chemistry. The adjustment factors "
                      "and the split between stages follow common extension practice but vary by "
                      "state, crop and season — confirm them with your local agriculture office "
                      "before buying or applying.",
    }


def _schedule(urea_kg: float, dap_kg: float, mop_kg: float, fym_t: float) -> list[dict]:
    """Three-stage application. Phosphorus and potassium go in at sowing;
    nitrogen is split so it arrives when the crop is actually growing."""
    return [
        {
            "stage": 1,
            "name": "Basal (at sowing or transplanting)",
            "timing": "At land preparation, mixed into the soil",
            "apply": {
                "FYM_tonnes_per_hectare": fym_t,
                "DAP_kg_per_hectare": round(dap_kg, 1),
                "MOP_kg_per_hectare": round(mop_kg, 1),
                "Urea_kg_per_hectare": round(urea_kg / 3, 1),
            },
            "why": "Phosphorus moves very little in soil, so it must be placed in the root zone "
                   "at sowing. Potassium and manure go in at the same time.",
        },
        {
            "stage": 2,
            "name": "First top dressing",
            "timing": "About 25–30 days after sowing, at active tillering or branching",
            "apply": {"Urea_kg_per_hectare": round(urea_kg / 3, 1)},
            "why": "Nitrogen leaches easily, so splitting it keeps supply matched to demand "
                   "instead of losing it to the first heavy rain.",
        },
        {
            "stage": 3,
            "name": "Second top dressing",
            "timing": "About 50–60 days after sowing, before flowering",
            "apply": {"Urea_kg_per_hectare": round(urea_kg - 2 * round(urea_kg / 3, 1), 1)},
            "why": "Carries the crop through flowering and grain or fruit filling.",
        },
    ]


def soil_improvement(test) -> list[dict]:
    """Longer-term suggestions that fertiliser alone will not fix."""
    out: list[dict] = []
    ph = float(test.ph)
    organic = float(test.organic_matter)
    moisture = float(test.moisture)

    if ph < 5.5:
        severity = "high" if ph < 5.0 else "medium"
        out.append({
            "issue": "Acidic soil", "severity": severity,
            "suggestion": "Apply agricultural lime based on a lime requirement test, usually "
                          "2–4 tonnes per hectare, several weeks before sowing.",
            "why": "Below pH 5.5 phosphorus gets locked up and aluminium becomes toxic to roots.",
        })
    elif ph > 8.5:
        out.append({
            "issue": "Alkaline soil", "severity": "high" if ph > 9.0 else "medium",
            "suggestion": "Apply gypsum on the advice of a soil testing lab, and add organic "
                          "matter. Avoid alkaline irrigation water where possible.",
            "why": "Above pH 8.5 iron and zinc become unavailable and soil structure degrades.",
        })

    if organic < 1.0:
        out.append({
            "issue": "Low organic matter", "severity": "high" if organic < 0.5 else "medium",
            "suggestion": "Add farmyard manure or compost every season, grow a green manure crop "
                          "such as dhaincha or sunhemp, and return crop residue instead of burning it.",
            "why": "Organic matter holds water and nutrients. Below 1% the soil struggles to "
                   "retain anything you apply.",
        })

    if moisture < 12:
        out.append({
            "issue": "Low moisture at sampling", "severity": "medium",
            "suggestion": "Mulch the surface, and consider drip irrigation or contour bunding to "
                          "hold water in the field.",
            "why": "Nutrients move to roots in soil water. Dry soil limits uptake whatever you apply.",
        })

    if not out:
        out.append({
            "issue": "No structural problems detected", "severity": "none",
            "suggestion": "Keep adding organic matter each season and re-test after harvest.",
            "why": "pH, organic matter and moisture are all within workable ranges.",
        })
    return out
