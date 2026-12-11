# Model evaluation report

Two models exist in this project. Their evaluation status is very different, and
the difference matters more than any individual number below.

| Model | Purpose | Trained? | Evaluated on |
|---|---|---|---|
| Deficiency classifier | Nutrient deficiency class from soil test values | Yes, on **synthetic** data | A synthetic held-out test set |
| Soil-type CNN | Soil type from a photograph | **No** — ships with no weights | Nothing; it has never been trained |

---

## 1. Deficiency classifier

### 1.1 The number you must not quote without its caveat

**Accuracy 96.75%, macro F1 0.9675** on a held-out test set of 1,201 samples.

That figure describes **synthetic data only**. The training data was generated
from published soil-test bands, and the model scores highly *because it learned
the thresholds it was generated from*. It says nothing about performance on real
soil, and it must never be presented as a real-world result.

This is not a disclaimer bolted on afterwards. It is enforced in three places:

- `ml/models/deficiency_gb.json` carries a `warning` field with this text
- every API response carries `trained_on_real_data: false`
- `backend/tests/test_advisory.py` fails if that flag is ever removed

### 1.2 Setup

| | |
|---|---|
| Algorithm | `sklearn.ensemble.HistGradientBoostingClassifier` |
| Hyperparameters | `max_iter=300`, `learning_rate=0.08`, `max_depth=4` |
| Features (6) | nitrogen, phosphorus, potassium, pH, organic matter, moisture |
| Classes (6) | healthy, nitrogen_deficient, phosphorus_deficient, potassium_deficient, ph_imbalance, multiple_deficiency |
| Samples | 3,840 train / 959 validation / 1,201 test |
| Label noise | 4% injected deliberately |
| Random seed | 42 |

The 4% label noise is deliberate. Without it the problem is perfectly separable
and the model scores ~100%, which would be an even more misleading number. The
noise makes the task slightly realistic; it does not make the data real.

### 1.3 Per-class F1 on the synthetic test set

| Class | F1 |
|---|---|
| potassium_deficient | 0.980 |
| nitrogen_deficient | 0.970 |
| phosphorus_deficient | 0.967 |
| ph_imbalance | 0.965 |
| multiple_deficiency | 0.965 |
| healthy | 0.958 |

Performance is even across classes, which is expected from balanced generated
data and is not evidence of robustness.

### 1.4 Confusion matrix

Rows are the true class, columns the predicted class.

| true \ predicted | healthy | N | P | K | pH | multi |
|---|---|---|---|---|---|---|
| **healthy** | 192 | 2 | 1 | 0 | 3 | 1 |
| **nitrogen_deficient** | 2 | 196 | 0 | 1 | 0 | 1 |
| **phosphorus_deficient** | 1 | 3 | 192 | 0 | 1 | 3 |
| **potassium_deficient** | 1 | 2 | 1 | 196 | 2 | 1 |
| **ph_imbalance** | 3 | 0 | 2 | 0 | 193 | 3 |
| **multiple_deficiency** | 3 | 1 | 1 | 0 | 0 | 193 |

Errors are spread thinly rather than concentrated in one confusable pair, which
is what injected label noise produces. The most common single error is `healthy`
read as `ph_imbalance` and the reverse (3 each) — soil near a band boundary.

### 1.5 What would need to happen before these numbers meant anything

1. Soil test records from real fields, with laboratory-confirmed deficiency labels
2. A test set held out by **field and season**, not by random row — adjacent
   samples from one field are not independent
3. Re-measurement against that set, reported separately from these figures
4. Agronomist review of whether the six classes are the right ones

Until then the model is a demonstration that the pipeline works end to end:
training, serving, explanation, and honest labelling.

### 1.6 Explainability

Every prediction returns SHAP contributions per feature via
`shap.TreeExplainer`. The explainer is built once and cached, costing about 2 ms
per request (see `docs/LOAD_TESTING.md`).

SHAP shows which input pushed the model toward its answer. It does not show
whether the answer is correct, and on a synthetically trained model it mostly
recovers the thresholds the data was generated from.

---

## 2. Soil-type CNN

**Trained 10 December 2026.** Unlike the deficiency classifier, this model is
trained on *real photographs* — but read section 2.4 before quoting the number.

### 2.1 Headline result

**Test accuracy 86.11%, macro F1 0.8042** on 180 held-out images the model never
saw during training.

The two figures differ for a reason worth stating: accuracy is dominated by the
common classes, macro F1 treats all seven equally. The gap between them *is* the
class-imbalance problem.

### 2.2 Setup

| | |
|---|---|
| Architecture | EfficientNet-B0, ImageNet-pretrained backbone |
| Why not ResNet-50 | 5.3M parameters against 25.6M — on 1,189 images the smaller model overfits less and trains far faster on CPU |
| Dataset | 1,189 images, 7 classes — see `dataset/DATASET.md` for source and licence |
| Split | Stratified within each class: 831 train / 178 validation / 180 test |
| Training | Two stage — 4 epochs head-only (backbone frozen), then 8 epochs full fine-tune |
| Loss | Cross-entropy, weighted inversely to class frequency |
| Seed | 42 (the split is deterministic; the run reproduced identically) |

### 2.3 Per-class F1 — where it is weak

| Class | F1 | Test images | Training images |
|---|---|---|---|
| Black | 0.99 | 39 | 255 |
| Mountain | 0.91 | 30 | 201 |
| Arid | 0.91 | 42 | 284 |
| Red | 0.88 | 17 | 109 |
| Yellow | 0.76 | 11 | 69 |
| Laterite | 0.76 | 33 | 219 |
| **Alluvial** | **0.42** | 8 | 36 |

The ordering follows training-set size almost exactly. Alluvial has 36 training
images and scores 0.42 — barely better than chance for a seven-class problem.
**The model should not be trusted on alluvial soil**, and the application
surfaces per-class confidence so a low-confidence prediction is visible.

With 8 test images, the alluvial figure also carries a wide confidence interval.
It is weak *and* imprecisely measured.

### 2.4 What this accuracy does and does not mean

It means: given a photograph drawn from **this dataset's distribution**, the
model identifies the soil type about 86% of the time.

It does **not** mean 86% on a photograph a farmer takes in their field. The
dataset has no field or geography metadata, so the test split could not be held
out by location — images from the same source may appear in both training and
test, which inflates the result relative to genuinely new ground. Capture
conditions are undocumented and almost certainly narrower than real use.

For context, the source paper reports **89.32%** on this same original data with
a larger ensemble. Its 99.6% and 100% figures are on CycleGAN-augmented data,
where synthetic images appear in testing; that augmented set is deliberately not
used here.

### 2.5 A train/serve mismatch found by measurement

Worth recording, because measuring caught something reading would not have.

After training, the same held-out set was run through the *serving* path rather
than the training script's evaluation. The results did not match:

| Path | Accuracy |
|---|---|
| Training script's evaluation transform | **86.11%** |
| Inference, raw image, `cv2.resize(INTER_AREA)` | 80.56% |
| Inference on the `processed` variant (what the API actually classified) | **76.67%** |
| Inference on the `segmented` variant (GrabCut applied) | 75.00% |

Two separate faults, nearly ten points between them:

1. **A different resize filter.** Training evaluates with torchvision's
   `Resize` on a PIL image (antialiased bilinear); inference used
   `cv2.resize(..., INTER_AREA)`. Different resampling, different pixels, 5.5
   points.
2. **The API classified the wrong image.** It passed the OpenCV-*processed*
   variant — bilateral denoise, GrabCut background removal, CLAHE — to a model
   trained on raw photographs. A further 4 points.

Both are fixed: inference now builds its tensor with the training transform, and
the routers classify the **original** image. Re-measured afterwards: **86.11%**,
matching the training script exactly.

A spot check of 60 random held-out images through the live HTTP API gave 48/60
(80.0%), consistent with 86% at that sample size.

The general lesson is in the code comments: any difference between how a model
is trained and how it is served shows up as accuracy nobody can account for.

### 2.6 Explainability

Grad-CAM on the final convolutional block is implemented and returns a heat map
overlay for any classified image. It shows where the network looked, not whether
it was right.

### 2.7 Guard against a meaningless model

`train_soil_cnn.py` refuses to write weights when any class has fewer than 30
images unless `--allow-smoke-test` is passed. All seven classes clear that bar
here — alluvial, the smallest, has 36 training images.

### 2.8 What would improve it most

1. **More alluvial, yellow and red images** — the three weakest classes are the
   three smallest. This is worth more than any architecture change.
2. **Field metadata**, so the test set can be held out by location and the
   accuracy figure means something about new ground.
3. **Labels confirmed by a soil scientist.**
4. Only then: a larger backbone or an ensemble.

## 3. What is not a model

Three parts of the system are often assumed to be models and are not. Each is
labelled "Rules & arithmetic" in the interface and carries
`is_trained_model: false` in its API response.

| Component | What it actually is |
|---|---|
| Crop ranking | Weighted scoring against a 16-crop reference table |
| Fertiliser calculator | Stoichiometry — nutrient requirement converted to product quantities |

This was a deliberate choice. For a farmer acting on a fertiliser quantity,
reproducible arithmetic from published values is more defensible than an
unvalidated model, and it can be checked by hand. The fertiliser arithmetic is
pinned to exact values in the test suite for that reason.

---

## 4. Degradation regression (Week 7)

### 4.1 Fitted, not trained — and the difference is the point

The degradation predictor is **ordinary least squares fitted to one field's own
readings at request time**. There is no training corpus, no held-out set and no
accuracy figure, and the API says so: `is_trained_model: false`,
`method: "ols_regression_fitted_per_field"`.

That is not a shortfall against a trained model; for this problem it is the
better choice. A model trained on other farms' histories would carry the soils,
climates and management of those farms into a prediction about this field. With
four to ten readings from one field, fitting that field's own data and reporting
how uncertain the fit is claims less and is wrong less often.

### 4.2 What is computed per measure

| Quantity | Purpose |
|---|---|
| OLS slope, standard error, t, p | The trend and whether it is distinguishable from zero |
| 95% confidence interval on slope | The range of rates consistent with the readings |
| R² | How much of the variation the line explains |
| Theil–Sen slope | Median of pairwise slopes — a cross-check resistant to one bad reading |
| Prediction interval at 1 and 2 years | Where the *next reading* may fall, not where the line lies |
| Years to critical threshold | The actionable output, bracketed by the slope's confidence interval |

### 4.3 The three conditions for reporting a trend at all

A slope is reported only when **all** of these hold:

1. **At least 3 readings.** Two points define a line exactly, leaving zero
   residual degrees of freedom — no uncertainty can be estimated from them.
2. **At least 60 days of span.** Soil nutrients move seasonally. A line fitted
   across three weeks measures the weather.
3. **p < 0.05.** Otherwise the slope cannot be told apart from no change.

When any fails, the measure returns `significant: false` with a plain-language
reason, and **no forecast and no projection are produced**. This is the part
worth examining: a predictor that always emits a number is easy to write and
worthless.

### 4.4 Verified refusal behaviour

Each case below is asserted in `backend/tests/test_regression.py`:

| Case | Data | Result |
|---|---|---|
| Two readings | 2 points | No fit attempted |
| Short span | 4 points, perfect line, 18 days | R² = 1.00, p < 0.001, **refused** — span too short |
| Noisy | 5 points, scattered | p = 1.00, **refused** |
| **One outlier** | 4 flat readings then a collapse | OLS −0.69/yr, Theil–Sen −0.05/yr, `robust_disagreement: true`, p = 0.16, **refused** |
| Already past threshold | organic matter at 0.80% | `already_crossed: true`, no projection |
| Improving field | rising organic matter | No degradation projection |

The outlier row is the one to demonstrate. Least squares alone reads a single
mis-recorded sample as a steep decline and would raise a high-severity alert.
The robust slope disagrees by more than a factor of two, the disagreement is
surfaced, and the significance test refuses the trend.

### 4.5 Limits

- A straight line is assumed. Real soil change is not linear over long periods;
  projections are capped at 20 years and the cap is stated rather than hidden.
- Projections assume **management continues unchanged**. They are a reason to
  change management, not a forecast of what must happen. The alert text says so.
- With 4–6 readings the confidence intervals are wide. That width is displayed,
  not rounded away.
- Readings from different fields are never fitted together. Selecting "All soil
  tests" shows a warning that a line joining one field's reading to another's is
  not a trend.

---

*Figures in section 1 read from `ml/models/deficiency_gb.json`, written by
`ml/tools/train_deficiency_model.py`. Reproduce with that script; the seed is
fixed at 42.*
