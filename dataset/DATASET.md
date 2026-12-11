# Soil image dataset

## Current status

**A dataset has been obtained, and the soil-type CNN is trained on it.**

| | |
|---|---|
| Source | [Phantom-fs/Soil-Classification-Dataset](https://github.com/Phantom-fs/Soil-Classification-Dataset) (GitHub), "Orignal-Dataset" folder |
| Obtained | 10 December 2026 |
| Images | 1,189 JPEG, seven classes |
| Licence | **Creative Commons Attribution-NonCommercial 4.0 International (CC BY-NC 4.0)** |
| Location in this project | `ml/data/soil_types/<class>/` (git-ignored; not redistributed here) |

### Licence obligations — read before reusing

CC BY-NC 4.0 means **attribution is required** and **commercial use is not
permitted**. This project is coursework, which is a non-commercial use. If this
system is ever used commercially, this dataset and any model trained on it must
be removed and replaced.

Required citation:

> Sheth, F., Mathur, P., Gupta, A. K., & Chaurasia, S. *An advanced artificial
> intelligence framework integrating ensembled convolutional neural networks and
> Vision Transformers for precise soil classification with adaptive fuzzy
> logic-based crop recommendations.* Engineering Applications of Artificial
> Intelligence.

### Class distribution, and why it matters

| Class | Images | Share |
|---|---|---|
| Arid | 284 | 23.9% |
| Black | 255 | 21.4% |
| Laterite | 219 | 18.4% |
| Mountain | 201 | 16.9% |
| Red | 109 | 9.2% |
| Yellow | 69 | 5.8% |
| Alluvial | 52 | 4.4% |
| **Total** | **1,189** | |

The largest class has **5.5x** the images of the smallest. Two consequences, both
handled in `ml/tools/train_soil_cnn.py`:

- The split is **stratified within each class**, so every class appears in train,
  validation and test. A plain random split would leave alluvial with a handful of
  test images, or none, and its score would swing between runs.
- The loss is **weighted inversely to class frequency** (alluvial 3.30, arid 0.60),
  so the model is not rewarded for ignoring the rare classes.

Neither fixes the underlying problem: 52 alluvial images is too few. Alluvial F1 is
**0.42** against 0.99 for black. More alluvial images is the single highest-value
improvement available to this model.

### What is weak about this dataset

Stated plainly, because it bounds what the model's accuracy means:

- **Provenance is unclear.** The curators state the images were "collected from
  various online repositories". The original source, capture conditions and
  copyright of individual images are not documented.
- **Labels are not from soil scientists**, as far as the repository documents.
- **No field or geography metadata**, so the test split cannot be held out by field.
  Images from one location may appear in both train and test, which inflates
  accuracy relative to what a new field would give.
- **Capture conditions are unknown** — lighting, moisture and camera all vary in
  undocumented ways.

The CyAUG folder in the same repository contains 5,097 CycleGAN-generated images.
**It is deliberately not used here.** Training and testing on synthetic images
inflates accuracy — that is how the source paper reaches 99.6% and 100%, against
89.32% on this original data.

The `dataset/raw/` and `dataset/processed/` folders are therefore empty apart from
placeholder files. **Fill in section 4 of this document once you have actually
collected images.** Until then, leave it marked as not yet collected.

## 1. What the dataset is for

The images are *not* used to predict nutrient values. Nothing in this project predicts
N, P, K, pH, organic matter or moisture from a photograph, and no model is trained here.

The dataset exists so that:

- the preprocessing pipeline can be demonstrated and checked on more than one image,
- image quality rules (brightness, blur, clipping) can be tuned against real photos,
- a future, separate project has a consistent, documented starting point if someone
  later trains a model on soil appearance.

## 2. How to collect photos yourself

This is the recommended route, because it needs no third-party licence and the images
are genuinely yours.

Protocol used by this project:

1. Photograph bare soil from roughly 30 cm, camera pointing straight down.
2. Fill the frame with soil. Remove large stones, leaves and crop residue first.
3. Use daylight or open shade. No flash, no hard shadow across the frame.
4. If you have a grey card or colour chart, put it in one corner of the frame.
5. Take at least 3 photos per sample, moving the camera slightly between shots.
6. Note for each sample: date, place, depth, and the soil test ID if you have one.

Aim for at least 20–30 images for a meaningful demonstration. Record the real number
you collected; do not round it up.

## 3. Preparing the dataset

Put your photos into one folder per label. The folder name becomes the label:

```
dataset/raw/
    clay/        IMG_0001.jpg  IMG_0002.jpg  ...
    sandy/       IMG_0100.jpg  ...
    loam/        ...
```

If you have no labels, use a single folder named `unlabelled`.

Then run, from the project root with the virtual environment active:

```
python dataset/tools/build_dataset.py
```

Add `--dry-run` to validate without writing anything, or `--augment N` to also write
N feature-preserving augmented copies of each image for a future training pipeline.

The tool:

- validates every file with the **same server-side checks** the upload API uses
  (extension, magic bytes, extension/content match, truncation, decodability, size),
- rejects duplicates by SHA-256 checksum,
- corrects orientation from the EXIF tag, so photos taken in portrait are not
  processed sideways,
- runs the **same OpenCV pipeline** the API uses (resize + centre crop to 512×512,
  bilateral denoise, GrabCut background removal, CLAHE on the L channel),
- writes a `_segmented.png` beside each processed image,
- writes `dataset/processed/<label>/<label>__<name>.png`,
- writes `dataset/metadata.csv` — one row per image with size, checksum, quality
  metrics, colour statistics, the EXIF orientation found and the foreground ratio,
- writes `dataset/dataset_summary.json` — counts per label plus every rejection and
  its reason.

Rejected files are listed on screen and in the summary, with the reason, so nothing
fails silently.

**The labels are whatever you wrote on the folders.** The tool does not classify soil
and does not check that a label is correct.

### Verified behaviour

The tool was tested on synthetic generated images (not soil photos) covering: valid
JPEG and PNG files, a duplicate file, a text file renamed to `.jpg`, a `.txt` file, an
empty folder, a missing folder, `--dry-run`, `--augment`, and a JPEG carrying an
EXIF rotation tag. In each case it behaved as described
above. It has **not** been tested on real soil photographs, because none were available
in the build environment.

## 4. Record your source here

Fill this in once you have collected or downloaded images. Delete the row that does
not apply and keep the evidence (a screenshot of the licence page, for example).

| Field | Value |
|---|---|
| Source | *(e.g. "photographed by me" or the dataset name and URL)* |
| Collected / downloaded on | *(date)* |
| Number of images | *(real count from `dataset_summary.json`)* |
| Labels used | *(folder names)* |
| Licence / terms | *(e.g. CC BY 4.0, CC0, "own photographs")* |
| Licence URL | |
| Attribution required? | |
| Permitted for academic submission? | |
| Notes | *(camera, conditions, anything unusual)* |

If you use a third-party dataset, read its licence before adding files to this folder,
and check whether redistribution inside a submission is allowed. Some licences permit
use but not redistribution; in that case keep the files out of the submitted folder and
record the download link here instead.

## 5. Why the processed images look the way they do

Every image is reduced to a 512×512 square so that images from different cameras are
directly comparable, denoised gently so grain edges survive, and contrast-equalised on
lightness only so the soil's actual hue is not shifted. Automatic white balance is
deliberately **not** applied — grey-world balancing assumes a scene averages to grey,
which a close-up of brown soil does not, so it would distort the real colour.
`docs/API.md` and the upload screen both explain this.
