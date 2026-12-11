"""Hybrid fusion of the image model and the soil-test model (Week 5).

The two models answer different questions. The CNN says what KIND of soil this
is from a photograph; the gradient-boosted model says which NUTRIENT is short
from laboratory readings. Fusion uses the first to adjust confidence in the
second, through a small set of domain priors:

    sandy / arid soils     leach nitrogen quickly, and hold little potassium
    black (vertisol)       holds potassium well; phosphorus is often fixed
    laterite / red         strongly weathered, typically acidic and low in P
    alluvial               generally fertile, no strong prior either way

Reliability weighting: each model's influence is scaled by its own confidence
AND by how much that model is worth trusting at all. The CNN currently has no
trained weights, so its reliability is zero and fusion returns the structured
prediction unchanged, saying so. That is the honest behaviour — a fusion that
invented an image contribution from a model that does not exist would be worse
than no fusion.
"""
from __future__ import annotations

# soil type -> {deficiency class: multiplier on its probability}
SOIL_TYPE_PRIORS: dict[str, dict[str, float]] = {
    "arid": {"nitrogen_deficient": 1.30, "potassium_deficient": 1.15, "healthy": 0.85},
    "red": {"nitrogen_deficient": 1.20, "phosphorus_deficient": 1.25, "ph_imbalance": 1.10, "healthy": 0.85},
    "laterite": {"phosphorus_deficient": 1.35, "ph_imbalance": 1.20, "healthy": 0.80},
    "black": {"phosphorus_deficient": 1.20, "potassium_deficient": 0.80},
    "alluvial": {"healthy": 1.10},
    "mountain": {"nitrogen_deficient": 1.10, "ph_imbalance": 1.10},
    "yellow": {"phosphorus_deficient": 1.15, "ph_imbalance": 1.10},
}

PRIOR_NOTES = {
    "arid": "Arid soils leach nitrogen quickly and hold little organic matter.",
    "red": "Red soils are weathered and commonly low in nitrogen and phosphorus.",
    "laterite": "Laterite soils fix phosphorus strongly and tend towards acidity.",
    "black": "Black soils hold potassium well but can fix phosphorus.",
    "alluvial": "Alluvial soils are generally the most fertile of the seven.",
    "mountain": "Mountain soils are variable, often acidic and shallow.",
    "yellow": "Yellow soils are weathered and often phosphorus deficient.",
}

# How much the image model is allowed to shift the structured prediction, at most.
MAX_IMAGE_INFLUENCE = 0.35


def fuse(structured: dict, image: dict | None) -> dict:
    """Combine the two predictions. Returns a result shaped like `structured`."""
    base_probabilities = structured.get("probabilities")

    if not image or not image.get("available") or not base_probabilities:
        return {
            "fused": False,
            "reason": ("The soil-type model has no trained weights, so there is nothing to fuse. "
                       "The soil-test prediction is returned unchanged."
                       if not (image and image.get("available"))
                       else "The soil-test model produced no probabilities to adjust."),
            "image_reliability": 0.0,
            "structured_reliability": round(float(structured.get("confidence") or 0.0), 4),
            "label": structured.get("label"),
            "label_text": structured.get("label_text"),
            "confidence": structured.get("confidence"),
            "probabilities": base_probabilities,
            "soil_type": None,
            "adjustments": None,
            "note": "Fusion is implemented and will engage automatically once the image model "
                    "is trained. Until then nothing is invented to fill the gap.",
        }

    soil_type = image.get("label")
    image_confidence = float(image.get("confidence") or 0.0)
    # A model trained on synthetic or placeholder data is not worth trusting.
    trustworthy = bool(image.get("trained_on_real_data"))
    image_reliability = round(image_confidence * (1.0 if trustworthy else 0.0), 4)

    if image_reliability <= 0:
        return {
            "fused": False,
            "reason": "The soil-type model is available but was not trained on real data, so its "
                      "reliability is zero and it is not allowed to influence the diagnosis.",
            "image_reliability": 0.0,
            "structured_reliability": round(float(structured.get("confidence") or 0.0), 4),
            "label": structured.get("label"),
            "label_text": structured.get("label_text"),
            "confidence": structured.get("confidence"),
            "probabilities": base_probabilities,
            "soil_type": soil_type,
            "adjustments": None,
            "note": "Reliability weighting deliberately excludes a model trained on data that "
                    "cannot support a real diagnosis.",
        }

    priors = SOIL_TYPE_PRIORS.get(soil_type, {})
    influence = MAX_IMAGE_INFLUENCE * image_reliability

    adjusted: dict[str, float] = {}
    adjustments: dict[str, float] = {}
    for label, probability in base_probabilities.items():
        multiplier = priors.get(label, 1.0)
        # Scale the prior's strength by how much the image is trusted.
        effective = 1.0 + (multiplier - 1.0) * influence
        adjusted[label] = probability * effective
        if abs(effective - 1.0) > 1e-9:
            adjustments[label] = round(effective, 4)

    total = sum(adjusted.values()) or 1.0
    normalised = {k: round(v / total, 4) for k, v in adjusted.items()}
    best = max(normalised, key=normalised.get)

    from .deficiency import CLASS_LABELS

    return {
        "fused": True,
        "reason": f"Adjusted by the predicted soil type ({soil_type}), weighted by that model's "
                  f"confidence.",
        "image_reliability": image_reliability,
        "structured_reliability": round(float(structured.get("confidence") or 0.0), 4),
        "image_influence": round(influence, 4),
        "label": best,
        "label_text": CLASS_LABELS.get(best, best),
        "confidence": normalised[best],
        "probabilities": normalised,
        "probabilities_before_fusion": base_probabilities,
        "soil_type": soil_type,
        "soil_type_note": PRIOR_NOTES.get(soil_type),
        "adjustments": adjustments or None,
        "changed_diagnosis": best != structured.get("label"),
        "note": "Domain priors, not a learned fusion layer. They encode well-known behaviour of "
                "each soil type and are capped so the photograph can never override the "
                "laboratory readings.",
    }
