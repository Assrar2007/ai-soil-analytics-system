"""Nutrient-deficiency prediction (gradient boosting) with SHAP explainability.

What this is
------------
A gradient-boosted classifier over the six soil test values, predicting one of
six deficiency categories, plus SHAP contributions showing which readings drove
each prediction.

What it is NOT
--------------
The shipped model was trained on SYNTHETIC data generated from published
soil-test bands, because no labelled laboratory dataset was available. Its
metrics describe synthetic data only. Every response from this module carries
`trained_on_real_data: false` so the limitation travels with the result instead
of living in a README nobody reads.

If no model file is present the service falls back to the threshold rules in
advisory.py and says so, rather than failing or inventing a prediction.
"""
from __future__ import annotations

import json
import logging
import pickle
import threading
from pathlib import Path

import numpy as np

log = logging.getLogger("soil")

ROOT = Path(__file__).resolve().parents[3]
MODEL_PATH = ROOT / "ml" / "models" / "deficiency_gb.pkl"
METADATA_PATH = ROOT / "ml" / "models" / "deficiency_gb.json"

FEATURES = ["nitrogen", "phosphorus", "potassium", "ph", "organic_matter", "moisture"]
FEATURE_LABELS = {
    "nitrogen": "Nitrogen (N)", "phosphorus": "Phosphorus (P)", "potassium": "Potassium (K)",
    "ph": "pH", "organic_matter": "Organic matter", "moisture": "Moisture",
}
CLASSES = [
    "healthy",
    "nitrogen_deficient",
    "phosphorus_deficient",
    "potassium_deficient",
    "ph_imbalance",
    "multiple_deficiency",
]
CLASS_LABELS = {
    "healthy": "No major deficiency",
    "nitrogen_deficient": "Nitrogen deficient",
    "phosphorus_deficient": "Phosphorus deficient",
    "potassium_deficient": "Potassium deficient",
    "ph_imbalance": "pH imbalance",
    "multiple_deficiency": "Multiple deficiencies",
}

# Low/high thresholds in kg/ha, shared with advisory.py and the training script.
BANDS = {"nitrogen": (280, 560), "phosphorus": (10, 25), "potassium": (110, 280)}

_lock = threading.Lock()
_model = None
_metadata: dict | None = None
_explainer = None
_load_attempted = False


def _load() -> None:
    """Load the model once. A missing file is normal, not an error."""
    global _model, _metadata, _explainer, _load_attempted
    with _lock:
        if _load_attempted:
            return
        _load_attempted = True
        if not MODEL_PATH.is_file():
            log.info("No deficiency model at %s; threshold rules will be used instead.", MODEL_PATH)
            return
        try:
            with open(MODEL_PATH, "rb") as fh:
                _model = pickle.load(fh)
            if METADATA_PATH.is_file():
                _metadata = json.loads(METADATA_PATH.read_text(encoding="utf-8"))
            log.info("Loaded deficiency model from %s", MODEL_PATH)
        except Exception:
            log.exception("Could not load the deficiency model; falling back to rules.")
            _model = None


def model_available() -> bool:
    _load()
    return _model is not None


def model_info() -> dict:
    _load()
    if _model is None:
        return {"available": False, "reason": "No trained model file is present.",
                "expected_path": str(MODEL_PATH.relative_to(ROOT))}
    info = {"available": True, "trained_on_real_data": False}
    if _metadata:
        info.update({k: _metadata[k] for k in
                     ("trained_on", "warning", "algorithm", "samples",
                      "metrics_on_synthetic_test_set", "classes") if k in _metadata})
    return info


def _features_from(test) -> np.ndarray:
    return np.array([[float(getattr(test, f)) for f in FEATURES]], dtype=np.float64)


def _shap_contributions(x: np.ndarray, predicted_index: int) -> dict[str, float] | None:
    """SHAP values for the predicted class. Returns None if SHAP is unavailable."""
    global _explainer
    try:
        import shap
    except ImportError:
        return None
    try:
        with _lock:
            if _explainer is None:
                _explainer = shap.TreeExplainer(_model)
        values = _explainer.shap_values(x)
        arr = np.asarray(values)
        # shape is (1, n_features, n_classes) or (n_classes, 1, n_features) by version
        if arr.ndim == 3 and arr.shape[0] == 1:
            per_feature = arr[0, :, predicted_index]
        elif arr.ndim == 3:
            per_feature = arr[predicted_index, 0, :]
        else:
            per_feature = arr[0]
        return {f: round(float(v), 4) for f, v in zip(FEATURES, per_feature)}
    except Exception:
        log.exception("SHAP explanation failed; returning the prediction without it.")
        return None


def _rule_based_fallback(test) -> dict:
    """Used when no model file exists. Mirrors the model's output shape."""
    from .advisory import interpret

    rules = interpret(test)
    low = [k for k in ("nitrogen", "phosphorus", "potassium")
           if rules["nutrients"][k]["status"] == "low"]
    ph = float(test.ph)
    if len(low) > 1:
        label = "multiple_deficiency"
    elif low:
        label = f"{low[0]}_deficient"
    elif ph < 5.5 or ph > 8.5:
        label = "ph_imbalance"
    else:
        label = "healthy"
    return {
        "method": "threshold_rules",
        "model_available": False,
        "trained_on_real_data": False,
        "label": label,
        "label_text": CLASS_LABELS[label],
        "confidence": None,
        "probabilities": None,
        "shap_contributions": None,
        "explanation": "No trained model is present, so the published low/medium/high bands were "
                       "applied directly. This is a threshold look-up, not a prediction.",
        "disclaimer": "Demonstration only. Not validated agronomic advice.",
    }


def predict(test) -> dict:
    """Predict the deficiency category for one soil test."""
    _load()
    if _model is None:
        return _rule_based_fallback(test)

    x = _features_from(test)
    probabilities = _model.predict_proba(x)[0]
    index = int(np.argmax(probabilities))
    label = CLASSES[index]
    shap_values = _shap_contributions(x, index)

    ordered = None
    if shap_values:
        ordered = dict(sorted(shap_values.items(), key=lambda kv: abs(kv[1]), reverse=True))

    return {
        "method": "gradient_boosting",
        "model_available": True,
        "trained_on_real_data": False,
        "label": label,
        "label_text": CLASS_LABELS[label],
        "confidence": round(float(probabilities[index]), 4),
        "probabilities": {c: round(float(p), 4) for c, p in zip(CLASSES, probabilities)},
        "shap_contributions": ordered,
        "shap_note": ("Positive values pushed the prediction towards this category, negative "
                      "values away from it." if ordered else
                      "SHAP values are unavailable in this environment."),
        "explanation": _describe(label, ordered),
        "disclaimer": "The model was trained on synthetic data generated from published soil-test "
                      "bands. Its output demonstrates the pipeline and must not be treated as a "
                      "validated diagnosis.",
    }


def _describe(label: str, shap_values: dict | None) -> str:
    base = {
        "healthy": "No single nutrient stands out as deficient.",
        "nitrogen_deficient": "Nitrogen is the limiting nutrient in this sample.",
        "phosphorus_deficient": "Phosphorus is the limiting nutrient in this sample.",
        "potassium_deficient": "Potassium is the limiting nutrient in this sample.",
        "ph_imbalance": "pH is far enough from neutral to restrict nutrient uptake.",
        "multiple_deficiency": "More than one nutrient reads low.",
    }[label]
    if not shap_values:
        return base
    top = list(shap_values.items())[:2]
    names = " and ".join(FEATURE_LABELS[f] for f, _ in top)
    return f"{base} {names} contributed most to this result."


def soil_health_score(test) -> dict:
    """A 0-100 summary of nutrient adequacy, pH, organic matter and moisture.

    A weighted heuristic, not a measured index: it combines how close each
    reading sits to its published adequate range.
    """
    def band_score(value: float, low: float, high: float) -> float:
        if value >= high:
            return 100.0
        if value <= 0:
            return 0.0
        if value >= low:
            return 70.0 + 30.0 * (value - low) / max(high - low, 1e-6)
        return 70.0 * (value / max(low, 1e-6))

    n = band_score(float(test.nitrogen), *BANDS["nitrogen"])
    p = band_score(float(test.phosphorus), *BANDS["phosphorus"])
    k = band_score(float(test.potassium), *BANDS["potassium"])

    ph = float(test.ph)
    ph_score = max(0.0, 100.0 - abs(ph - 6.75) * 28.0)
    om = min(100.0, float(test.organic_matter) / 3.0 * 100.0)
    moisture = max(0.0, 100.0 - abs(float(test.moisture) - 25.0) * 3.0)

    weights = {"nitrogen": 0.22, "phosphorus": 0.18, "potassium": 0.18,
               "ph": 0.20, "organic_matter": 0.12, "moisture": 0.10}
    parts = {"nitrogen": n, "phosphorus": p, "potassium": k,
             "ph": ph_score, "organic_matter": om, "moisture": moisture}
    total = sum(parts[k2] * w for k2, w in weights.items())

    if total >= 75:
        rating = "Good"
    elif total >= 55:
        rating = "Fair"
    elif total >= 35:
        rating = "Poor"
    else:
        rating = "Very poor"

    return {
        "score": round(total, 2),
        "rating": rating,
        "components": {k2: round(v, 1) for k2, v in parts.items()},
        "weights": weights,
        "note": "A weighted heuristic combining how close each reading is to its published "
                "adequate range. Not a measured or standardised soil index.",
    }
