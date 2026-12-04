# Soil image dataset

## Current status, stated plainly

**No external soil image dataset has been obtained for this project, and no dataset
files are included in this submission.**

The mentor's task asks for soil dataset collection. What this project provides is a
working, tested **collection and preparation process** (`dataset/tools/build_dataset.py`)
plus this document describing how to run it and how to record the source and licence.
It does not provide downloaded data, because:

- No dataset was supplied with the project brief.
- Public soil image datasets each carry their own licence and terms. Choosing one and
  recording its licence correctly is a decision for you and your mentor, not something
  that should be guessed.
- Inventing a source, a file count or an accuracy figure would be dishonest, so nothing
  of that kind appears anywhere in this project.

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

Add `--dry-run` to validate without writing anything.

The tool:

- validates every file with the **same server-side checks** the upload API uses
  (extension, magic bytes, extension/content match, truncation, decodability, size),
- rejects duplicates by SHA-256 checksum,
- runs the **same OpenCV pipeline** the API uses (resize + centre crop to 512×512,
  bilateral denoise, CLAHE on the L channel),
- writes `dataset/processed/<label>/<label>__<name>.png`,
- writes `dataset/metadata.csv` — one row per image with size, checksum, quality
  metrics and colour statistics,
- writes `dataset/dataset_summary.json` — counts per label plus every rejection and
  its reason.

Rejected files are listed on screen and in the summary, with the reason, so nothing
fails silently.

**The labels are whatever you wrote on the folders.** The tool does not classify soil
and does not check that a label is correct.

### Verified behaviour

The tool was tested on synthetic generated images (not soil photos) covering: valid
JPEG and PNG files, a duplicate file, a text file renamed to `.jpg`, a `.txt` file, an
empty folder, a missing folder, and `--dry-run`. In each case it behaved as described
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
