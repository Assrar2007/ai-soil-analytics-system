"""Train the gradient-boosted nutrient-deficiency classifier.

HONESTY NOTE, PLEASE READ
-------------------------
No labelled laboratory dataset was available for this project. This script
generates its training data from published low/medium/high soil-test bands,
adds overlap and label noise, and trains on that.

A model trained this way has learned the thresholds it was generated from. It
is a working demonstration of the pipeline - data split, training, early
stopping, evaluation, explainability - and NOT evidence that the model can
diagnose real soil. Every accuracy figure it prints describes synthetic data
only. Replace generate_dataset() with real laboratory records before quoting
any number as a real result.

Run:  python ml/tools/train_deficiency_model.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from sklearn.ensemble import HistGradientBoostingClassifier  # noqa: E402
from sklearn.metrics import (accuracy_score, classification_report,  # noqa: E402
                             confusion_matrix, f1_score)
from sklearn.model_selection import train_test_split  # noqa: E402

from backend.app.services.deficiency import (CLASSES, FEATURES, MODEL_PATH,  # noqa: E402
                                             METADATA_PATH, BANDS)

RANDOM_SEED = 42


def generate_dataset(n: int = 6000, noise: float = 0.04, seed: int = RANDOM_SEED):
    """Synthesise soil records around the published bands, with deliberate overlap."""
    rng = np.random.default_rng(seed)
    rows, labels = [], []
    per_class = n // len(CLASSES)

    for label, name in enumerate(CLASSES):
        for _ in range(per_class):
            # start from a healthy sample, then push the deficient nutrients down
            n_val = rng.uniform(300, 700)
            p_val = rng.uniform(12, 60)
            k_val = rng.uniform(130, 400)
            ph = rng.normal(6.8, 0.5)
            om = rng.uniform(0.8, 4.5)
            moisture = rng.uniform(12, 40)

            if name == "nitrogen_deficient":
                n_val = rng.uniform(40, BANDS["nitrogen"][0] * 1.05)
            elif name == "phosphorus_deficient":
                p_val = rng.uniform(1, BANDS["phosphorus"][0] * 1.05)
            elif name == "potassium_deficient":
                k_val = rng.uniform(20, BANDS["potassium"][0] * 1.05)
            elif name == "ph_imbalance":
                ph = rng.choice([rng.uniform(3.8, 5.4), rng.uniform(8.1, 9.6)])
            elif name == "multiple_deficiency":
                picks = rng.choice(3, size=rng.integers(2, 4), replace=False)
                if 0 in picks:
                    n_val = rng.uniform(40, BANDS["nitrogen"][0])
                if 1 in picks:
                    p_val = rng.uniform(1, BANDS["phosphorus"][0])
                if 2 in picks:
                    k_val = rng.uniform(20, BANDS["potassium"][0])

            rows.append([n_val, p_val, k_val, ph, om, moisture])
            labels.append(label)

    x = np.array(rows, dtype=np.float64)
    y = np.array(labels, dtype=np.int64)

    # Label noise, so the task is not perfectly separable and the metrics are not fake-perfect.
    flip = rng.random(len(y)) < noise
    y[flip] = rng.integers(0, len(CLASSES), size=flip.sum())
    return x, y


def main() -> int:
    print(__doc__.split("Run:")[0].strip())
    print("\n" + "=" * 70)

    x, y = generate_dataset()
    x_train, x_tmp, y_train, y_tmp = train_test_split(x, y, test_size=0.36, stratify=y,
                                                      random_state=RANDOM_SEED)
    x_val, x_test, y_val, y_test = train_test_split(x_tmp, y_tmp, test_size=0.556, stratify=y_tmp,
                                                    random_state=RANDOM_SEED)
    print(f"Split: {len(x_train)} train, {len(x_val)} validation, {len(x_test)} test")

    model = HistGradientBoostingClassifier(
        max_iter=300, learning_rate=0.08, max_depth=4,
        early_stopping=True, validation_fraction=None, n_iter_no_change=20,
        random_state=RANDOM_SEED,
    )
    model.fit(np.vstack([x_train, x_val]), np.concatenate([y_train, y_val]))

    pred = model.predict(x_test)
    accuracy = accuracy_score(y_test, pred)
    macro_f1 = f1_score(y_test, pred, average="macro")
    report = classification_report(y_test, pred, target_names=CLASSES, output_dict=True, zero_division=0)

    print(f"\nTest accuracy : {accuracy:.4f}")
    print(f"Macro F1      : {macro_f1:.4f}")
    print("\n" + classification_report(y_test, pred, target_names=CLASSES, zero_division=0))
    print("Confusion matrix (rows = true, columns = predicted):")
    print(confusion_matrix(y_test, pred))

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    import pickle
    with open(MODEL_PATH, "wb") as fh:
        pickle.dump(model, fh)

    metadata = {
        "trained_on": "SYNTHETIC data generated from published soil-test bands",
        "is_real_data": False,
        "warning": "These metrics describe synthetic data only. They say nothing about "
                   "performance on real soil and must not be presented as a real result.",
        "classes": CLASSES,
        "features": FEATURES,
        "samples": {"train": len(x_train), "validation": len(x_val), "test": len(x_test)},
        "label_noise": 0.04,
        "algorithm": "sklearn HistGradientBoostingClassifier",
        "hyperparameters": {"max_iter": 300, "learning_rate": 0.08, "max_depth": 4},
        "metrics_on_synthetic_test_set": {
            "accuracy": round(float(accuracy), 4),
            "macro_f1": round(float(macro_f1), 4),
            "per_class_f1": {c: round(report[c]["f1-score"], 4) for c in CLASSES},
        },
        "confusion_matrix": confusion_matrix(y_test, pred).tolist(),
        "seed": RANDOM_SEED,
    }
    METADATA_PATH.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(f"\nSaved model to    {MODEL_PATH}")
    print(f"Saved metadata to {METADATA_PATH}")
    print("\nREMINDER: synthetic training data. Do not quote these numbers as real accuracy.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
