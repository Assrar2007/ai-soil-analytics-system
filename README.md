# AI-Powered Soil Analytics System for Nutrient Assessment and Intelligent Crop Advisory

A local web application for recording soil test results, uploading soil photographs,
validating and preprocessing those photographs with OpenCV, and storing everything in
PostgreSQL.

---

## Read this first: what this project does and does not do

This matters more than any feature list, and the same wording appears in the
application itself.

**It does:**

- let a farmer register their farms, and record soil tests and photographs against each field;
- store soil test values a farmer or lab measured: nitrogen, phosphorus, potassium, pH, organic matter and moisture;
- accept soil photographs through an API, from a file or the device camera, and check them thoroughly on the server;
- correct photo orientation from EXIF, preprocess with OpenCV, and separate the sample from its background with GrabCut;
- classify a likely nutrient deficiency with a gradient-boosting model, and explain each prediction with SHAP;
- rank 16 crops for a soil profile, and calculate fertiliser quantities, bag counts and a three-stage application schedule;
- track every measure over time, detect which are improving or declining, and raise severity-sorted alerts;
- produce PDF reports, work as an installable offline-capable web app, and translate the advisory screens into Hindi, Kannada and Tamil;
- store everything in PostgreSQL.

**It does not:**

- **estimate nutrient values from photographs.** Nothing here predicts N, P, K, pH, organic matter or moisture from an image. That is not something a phone photo can do reliably, and no part of this project attempts it.
- **contain a model validated on field data.** Two models exist, trained very differently, and both carry their provenance in every API response:
  - the **deficiency classifier** is trained on **6,000 synthetic samples** generated from published soil-test bands. Its 96.75% accuracy is high *because it learned the thresholds it was generated from*; that number describes synthetic data and says nothing about real soil. Every response carries `trained_on_real_data: false`.
  - the **soil-type CNN** (EfficientNet-B0 with Grad-CAM) **is trained**, on 1,189 real photographs across seven soil types — **86.11% accuracy, macro F1 0.80** on a held-out test split. But accuracy is uneven: black soil scores F1 0.99, alluvial only **0.42**, because alluvial has just 52 images. The dataset carries no field metadata, so the test split could not be held out by location, and the figure is optimistic for genuinely new ground. Source, licence (CC BY-NC 4.0) and required citation are in `dataset/DATASET.md`; the full evaluation is in `docs/MODEL_EVALUATION.md`.
- **give validated agronomic advice.** The crop ranking, fertiliser arithmetic and trend analysis are published reference values and arithmetic, not trained models and not validated for any district, crop or lab method. Each screen carries a "Rules & arithmetic" badge and tells the farmer to confirm with their agriculture officer.
- **read advice aloud in every language.** Speech uses the browser's own voices; where the device has no voice for the chosen language the app says so rather than reading Hindi text in an English accent. No cloud speech service is wired in.

No dataset was supplied with the brief. For most of this project's life the CNN
therefore shipped untrained, and the application said so on screen rather than
showing a number that meant nothing. A suitable public dataset was located on
10 December 2026, checked for licence and provenance, and the model trained on it.

The habit built during that time is the reason the result is worth trusting: every
figure here is labelled with what produced it and what it does not cover. Measuring
the trained model end to end immediately caught a train/serve mismatch costing nearly
ten points of accuracy — the API had been classifying the OpenCV-processed image
rather than the original the model was trained on. That is documented in
`docs/MODEL_EVALUATION.md` section 2.5, along with the fix.

---

## 1. Technology, and why

| Layer | Choice | Reason |
|---|---|---|
| Backend | Python 3.10+ with FastAPI | Validates request data automatically and generates interactive API documentation at `/docs`, which doubles as the API testing tool for your screenshots. |
| Database | PostgreSQL 13+ via SQLAlchemy 2 | Required by the mentor's task. SQLAlchemy creates the tables automatically, and `database/schema.sql` holds the equivalent SQL. |
| Image processing | OpenCV (`opencv-python-headless`) | Required by the mentor's task. The headless build avoids GUI libraries that often fail to install on Windows. |
| Frontend | Plain HTML, CSS and JavaScript, served by the same server | No Node.js, no build step, no second terminal window. One command starts everything. |
| Auth | PBKDF2-SHA256 passwords, JWT (HS256) via PyJWT | PyJWT is pure Python with no compiler needed, unlike `bcrypt` or `python-jose`. |

Everything runs from one command on one port. That is the main reason for these choices:
a demo that needs two terminals and a build step is a demo that fails in front of a mentor.

---

## 2. Install

You need **Python 3.10 or newer** and **PostgreSQL 13 or newer** installed.
During PostgreSQL installation, remember the password you set for the `postgres` user.

### Windows

Double-click **`setup.bat`**, or from a command prompt in the project folder:

```
setup.bat
```

It creates a virtual environment, installs the dependencies and copies `.env.example`
to `.env`.

### macOS / Linux

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
```

---

## 3. Create the databases

Two databases: the real one, and a test one that the automated tests wipe.

**Using psql** (from the project folder):

```
psql -U postgres -f database/setup_database.sql
```

Open `database/setup_database.sql` first and replace `CHANGE_ME` with a password of
your choice.

**Using pgAdmin instead:** create a login role `soil_user` with a password, then create
two databases, `soil_analytics` and `soil_analytics_test`, both owned by `soil_user`.

Then open **`.env`** in a text editor and set the same password in both lines:

```
DATABASE_URL=postgresql+psycopg2://soil_user:YOUR_PASSWORD@localhost:5432/soil_analytics
TEST_DATABASE_URL=postgresql+psycopg2://soil_user:YOUR_PASSWORD@localhost:5432/soil_analytics_test
SECRET_KEY=paste-a-long-random-string-here
```

Generate a secret key with:

```
python -c "import secrets; print(secrets.token_hex(32))"
```

If you skip `SECRET_KEY`, the app still runs but generates a temporary key each time,
so everyone is logged out whenever the server restarts.

You do **not** need to create the tables yourself. The application creates them on
first connection. `database/schema.sql` is provided for reference and for marking, and
an automated test checks that it matches the application's tables exactly.

---

## 3b. Upgrading a database from the Week 1-3 version

**Skip this if you are creating the databases fresh.**

If you already have a `soil_analytics` database from the earlier version, it is
missing the `farms` table, `soil_tests.farm_id` and `soil_images.segmented_filename`.
The application creates missing *tables* at start-up but never adds a *column* to a
table that already exists, so without this step every soil test query fails.

Either start clean:

```sql
DROP DATABASE soil_analytics;
CREATE DATABASE soil_analytics OWNER soil_user;
```

or keep your data:

```bash
psql -U soil_user -d soil_analytics -f database/migrate_week3_to_week8.sql
```

The script is safe to run more than once. It was tested by building a Week 3-shaped
database with data in it, running the migration twice, and then running the Week 8
application against the result: the legacy rows survived and the advisory, analysis and
PDF endpoints all returned 200.

Soil images uploaded by the old version get an empty `segmented_filename`, because the
background-removed file genuinely does not exist for them — requesting that variant
returns 404 rather than pretending the processed image is a segmented one.

---

## 4. Run

**Windows:** double-click **`run.bat`**.

**macOS / Linux:**

```bash
source venv/bin/activate
python run.py
```

Then open **http://127.0.0.1:8000** and register an account.

API documentation: **http://127.0.0.1:8000/docs**

To stop the server, press Ctrl+C in its window.

---

## 5. Five-minute demonstration

1. Open http://127.0.0.1:8000 and register an account.
   The top right shows **Database connected**.
2. **New soil test.** Try saving with an empty form first — every field shows its own
   error. Enter a sample label and values such as N 312, P 8.5, K 240, pH 6.8,
   organic matter 1.9, moisture 21, then save.
   The detail page shows the values with low/medium/high badges and the rule-based
   reading, clearly marked as a demonstration.
3. **Upload soil image.** First choose any `.txt` file renamed to `.jpg` — the server
   rejects it and names the exact check that failed. Then choose a real soil photo and
   press **Check image only** to see every check pass without saving anything.
4. Press **Upload and process.** You get the before/after OpenCV comparison, the
   pipeline steps with their parameters, the quality metrics and the colour statistics.
   Upload the same file again — it is detected as a duplicate.
5. **History.** Both tabs, search, and the image counts per test.
6. **Stop PostgreSQL**, reload the page: a clear red banner explains what is wrong.
   Start PostgreSQL again and the banner clears by itself within about 20 seconds,
   without restarting the app.

---

## 6. Testing

### Automated tests

```
test.bat
```

or

```bash
source venv/bin/activate
python -m pytest backend/tests -v
```

**189 tests, all passing** (verified against PostgreSQL 16 on 10 December 2026), plus
**9 end-to-end browser tests** in `tests/e2e`, run against **Chromium, Firefox and
WebKit** — 27 browser test runs, no failures, no engine-specific workarounds.
They use `TEST_DATABASE_URL` and refuse to run unless that database name contains
`test`, so your real data cannot be wiped by accident.

What they cover:

| Area | Examples |
|---|---|
| Accounts | registration, login, duplicate email, wrong password, logout, profile update |
| JWT | token structure and claims, tampered payload and signature, `alg: none` forgery, a token signed with another key, expiry |
| Farms | create, duplicate name per farmer, field validation, search and sort, update, delete keeping soil tests, cascade from the farmer, ownership isolation |
| Farm linking | linking and unlinking soil tests, rejecting another farmer's farm, filtering tests by farm, per-farm statistics and history |
| EXIF orientation | all eight orientation values, malformed EXIF, portrait correction end to end |
| GrabCut | foreground separation, graceful fallback on unsegmentable images, stored and served variant |
| Augmentation | determinism, colour preservation, the preview endpoint and its limits |
| Soil test values | each field's range limits, boundary values, missing fields, unknown fields, `NaN` and `Infinity`, malformed JSON, future and impossible dates |
| Soil test API | pagination, search (including a literal `%`), four sort orders, update, delete, statistics |
| Privacy | one farmer cannot read, edit or delete another farmer's tests or images |
| Image validation | wrong extension, empty file, text and PDF renamed to `.jpg`, GIF content, extension/content mismatch, truncated JPEG and PNG, undecodable data, too small, too large, oversized header ("decompression bomb"), path-like filenames |
| Image handling | JPEG, PNG, WebP, greyscale, transparency, portrait crop geometry, duplicate detection, linking and unlinking, file deletion, missing file on disk |
| Preprocessing | output size, determinism, hue preserved by CLAHE, quality warnings for dark and blurry images, uniform image |
| Failure handling | database down returns a clear 503, frontend still loads, automatic recovery, a failed insert leaves no orphan files, PostgreSQL CHECK constraints |
| Schema | `database/schema.sql` matches the application's tables, column for column and constraint for constraint |
| Crop ranking | stable crop keys, ordering, bounded scores, acidic soil preferring ragi over wheat |
| Fertiliser arithmetic | DAP and urea together supply **exactly** the nitrogen needed, DAP supplies exactly the phosphorus, the three-stage schedule splits urea without losing or inventing any, low soil raises the dose and high soil lowers it, per-acre conversion, bag counts always round **up** |
| Trends | two readings minimum, declining nitrogen detected, pH judged by distance from neutral (rising past 7 counts as declining), changes below the noise floor called stable, alerts sorted most severe first |
| Model honesty | every deficiency response declares `trained_on_real_data: false`, fusion refuses when the CNN is unavailable *and* when it was not trained on real data, image influence capped, soil health score bounded |
| Reports | both PDFs download as real PDFs, no raw subscript characters (they rendered as black boxes), unknown report kind rejected |
| Routing | `/api/compare` is not shadowed by `/api/soil-tests/{id}` — a regression test for a bug found on 9 December |
| PWA | service worker served from the root with the right scope header, manifest is valid JSON, **every asset the worker precaches actually exists**, offline page present, `/api` never cached, no third-party resources in the page |

### End-to-end browser tests

```bash
pip install -r requirements-e2e.txt
python -m playwright install chromium
python run.py                       # one terminal
python -m pytest tests/e2e -q       # another
```

Eight Playwright (Chromium) tests drive the real application: the advisory screen
renders crops and a fertiliser plan, the analysis screen shows the score ring and the
fusion state, trends draws one chart per measure and raises alerts, comparing two tests
produces a table, `#/tests/<id>/advisory` is not swallowed by the catch-all route,
switching to Hindi translates the navigation, the service worker registers, and **no
page threw a JavaScript error during the whole walkthrough**. Run three times
consecutively to confirm they are not flaky.

### Manual browser testing

A scripted browser walkthrough was also run with Playwright (Chromium), covering 27
checks: login redirect, empty-form validation, wrong password, registration, soil test
entry with invalid then valid values, upload rejection, validate-only, upload with
linking, the comparison image rendering, duplicate detection, history search and its
empty state, the images tab, unlinking, dashboard counts, deletion with its confirmation
dialog, the mobile layout at 390px, the unknown-route page and logout. All 27 passed.

A further 6 checks cover the navigation bug described below: that re-clicking the
current page resets the link dropdown, the result panel and the preview, that the next
upload is correctly unlinked, that a full page reload restores nothing, and that the
dashboard counts match the database. All 6 passed.

That script was a build-time verification tool, not a deliverable, so it is not included;
`docs/TESTING.md` lists the same steps for you to repeat by hand.

### Bugs found during testing and fixed

- **A photo could be linked to the wrong soil test.** Clicking a navigation link to the
  page you are already on fires no `hashchange` event, so the upload page never
  re-rendered: the previous link selection, preview and result panel all stayed on
  screen, and the next upload silently reused the earlier selection. Found by noticing
  the dashboard reported three linked images when only two had been linked, then
  confirmed directly in the database. Any same-page navigation now re-renders a clean
  page, and the chosen soil test is tracked in JavaScript rather than read back from the
  dropdown, so what is uploaded always matches what is on screen.
- Upload buttons stayed disabled and stuck on "Uploading…" after a rejected file,
  because `event.currentTarget` is null after an `await`.
- Searching for `%` in history matched every record — LIKE wildcards are now escaped.
- The drop zone's dashed border collapsed because a `<label>` is inline by default.
- The before/after image stretched too wide on large screens.
- The dashboard recomputed its statistics three times per request.

**Found while building Weeks 4-8 (9 December):**

- **An older page could overwrite a newer one.** Every screen fetches its data
  asynchronously. Navigating while a fetch was in flight let the slower, older page
  write its markup into the new page's container — the "Add a farm" form rendered the
  dashboard's content underneath the farm form's breadcrumbs, so the form was simply
  not there. Each render now takes a sequence number and a page that is no longer
  current drops its write.
- **`/api/soil-tests/compare` was parsed as a soil test with the id "compare"** and
  rejected with "must be a number". Which route won depended only on the order the
  routers happened to be registered in `main.py`, so it could have broken again on any
  reordering. The endpoint moved to `/api/compare`, where it cannot collide, with a
  regression test.
- **`#/tests/<id>/advisory` rendered the plain soil-test page**, because the catch-all
  `#/tests/<id>` route was declared before the specific ones.
- **`t` was used both as the translation function and as a loop variable** over soil
  tests. Inside those callbacks the translator was shadowed; the next person to call
  `t("...")` there would have got a soil test. Renamed, with a scan confirming no bare
  `t.` or `t[` references remain.
- **The soil-type training script crashed on an imbalanced test split.** Found by
  running it: `classification_report` was given seven class names but only six classes
  appeared in a small test split. Fixed with an explicit `labels=` argument, and the
  script now names any class the test split missed.
- **Subscripts rendered as black boxes in the PDFs** — Helvetica has no glyph for
  U+2082/U+2085, so "P₂O₅" printed as two black squares. Replaced with ReportLab
  `<sub>` markup and verified with `pdftotext`.
- **The page loaded its font from Google Fonts.** An installed, offline PWA would have
  shown unstyled text, and every visit leaked a request to a third party. The font is
  now served by the application itself, and a test fails if any external resource
  reappears in `index.html`.
- **A leftover edit marker shipped in the farms list page.** `setContent__PLACEHOLDER = ...`
  survived a scripted edit whose revert did not match it. It is valid JavaScript, so
  `node --check` passed; under `"use strict"` it threw only when `#/farms` was opened,
  leaving "Loading your farms…" on screen forever. The browser tests covered
  `#/farms/new` and `#/farms/<id>` but never the list route, so nothing caught it.
  Fixed, and three tests added: one that walks **every** route asserting no JavaScript
  error and no page left showing a loading placeholder, one that greps the frontend for
  leftover edit markers, and one that checks every script is in strict mode. The route
  walker was verified by reintroducing the bug and confirming it fails.
- **No `SECRET_KEY` plus more than one worker would have failed logins at random**,
  because each worker generates its own temporary key. The start-up warning now says
  so explicitly, and `docs/DEPLOYMENT.md` leads with it.

---

## 6b. Architecture, models and performance

| Document | What it covers |
|---|---|
| `docs/ARCHITECTURE.md` | System architecture and data flow diagrams (SVG + PNG) |
| `docs/MODEL_EVALUATION.md` | Both models: real metrics for the deficiency classifier, and why the CNN has none |
| `docs/LOAD_TESTING.md` | Measured throughput and latency, and the worker-count comparison |
| `docs/API.md` | Every endpoint, with the provenance fields each response carries |
| `docs/TESTING.md` | What is tested and how, including cross-browser status |
| `docs/DEPLOYMENT.md` | How to run it, opening with a table of what has and has not been executed |

---

## 7. Project structure

```
AI_Soil_Analytics_System/
├── README.md                     this file
├── run.py                        starts the server
├── setup.bat / run.bat / test.bat   Windows helpers
├── requirements.txt              runtime dependencies (pinned)
├── requirements-dev.txt          + pytest and httpx
├── .env.example                  configuration template, no real secrets
├── backend/
│   ├── app/
│   │   ├── main.py               app setup, error handlers, static files
│   │   ├── config.py             settings from .env
│   │   ├── database.py           engine, session, reconnection, health check
│   │   ├── models.py             farmers, soil_tests, soil_images
│   │   ├── schemas.py            request/response validation rules
│   │   ├── security.py           password hashing and signed tokens
│   │   ├── deps.py               "who is logged in" dependency
│   │   ├── routers/              auth, farms, soil_tests, images, dashboard
│   │   └── services/
│   │       ├── image_validation.py   the eight server-side checks
│   │       ├── preprocessing.py      the OpenCV pipeline
│   │       ├── storage.py            file storage, atomic writes
│   │       └── advisory.py           rule-based interpretation (demo)
│   └── tests/                    80 automated tests
├── frontend/
│   ├── index.html
│   ├── css/styles.css
│   └── js/app.js                 single-page app, no build step
├── database/
│   ├── schema.sql                tables, keys, indexes, CHECK constraints
│   ├── setup_database.sql        creates the role and the two databases
│   └── demo_queries.sql          queries for the Database screenshots
├── dataset/
│   ├── DATASET.md                collection protocol, source/licence table
│   ├── tools/build_dataset.py    validates and preprocesses your photos
│   ├── raw/                      you put photos here (empty)
│   └── processed/                generated output (empty)
├── docs/
│   ├── API.md                    every endpoint, with curl examples
│   ├── TESTING.md                manual test script, including failure cases
│   └── SCREENSHOTS.md            exactly which screenshots to capture
└── screenshots/
    ├── Backend_API/              empty — your real captures go here
    ├── Database/
    └── WebpageUI_Screenshots/
```

Uploaded images are written to `storage/` (created on first run), which is deliberately
outside the three screenshot folders and excluded from version control.

---

## 8. The four mentor requirements, and where each one lives

### 1. Soil image upload API and server-side validation

`POST /api/images` and `POST /api/images/validate`
(`backend/app/services/image_validation.py`).

Eight checks run in order, cheapest first, and **nothing is written to disk until all
of them pass**:

1. a file was actually sent;
2. the extension is `.jpg`, `.jpeg`, `.png` or `.webp`;
3. the file is not empty and not over the size limit (8 MB by default);
4. the **content** is really JPEG, PNG or WebP, read from its magic bytes — the
   browser's `Content-Type` header is never trusted;
5. the extension matches the real content, so a PNG renamed to `.jpg` is refused;
6. the dimensions in the file header are within the pixel limit, checked **before**
   decoding, so a small file claiming to be 30000×30000 cannot exhaust memory;
7. the file is complete, not truncated mid-download;
8. OpenCV can actually decode the pixels, and the result meets the 100×100 minimum.

Before any of the processing below, the photo is turned the right way up from its
EXIF Orientation tag. Phone cameras record rotation there instead of rotating the
pixels, so a portrait photo would otherwise be processed sideways. The file is
decoded with `IMREAD_IGNORE_ORIENTATION` and the transform applied explicitly, so
the behaviour is recorded in the image's record rather than left to whatever the
installed OpenCV happens to do.

Failures return the right HTTP status (400, 413, 415 or 422), a message written for a
person rather than a programmer, and an `X-Failed-Check` header naming the check.
Duplicate uploads are detected by SHA-256 and return 409 with the existing image's id.

### 2. Soil test data API

`backend/app/routers/soil_tests.py` — create, list, read, update, delete, statistics and
interpretation. Each reading can be linked to one of the farmer's farms
(`backend/app/routers/farms.py`), which gives per-farm history and averages. NPK, pH, organic matter and moisture are each range-checked in the API
*and* constrained in PostgreSQL, so bad data cannot get in even if the API is bypassed.

### 3. OpenCV preprocessing and dataset collection

`backend/app/services/preprocessing.py`:

| Step | Parameters | Why |
|---|---|---|
| Decode | `cv2.imdecode(IMREAD_COLOR)` | Guarantees 3-channel BGR; greyscale and transparency are converted. |
| Resize + centre crop | 512×512, `INTER_AREA` shrinking / `INTER_CUBIC` enlarging | A fixed square size makes images from different cameras comparable, and is the shape image models expect. `INTER_AREA` avoids aliasing when shrinking. |
| Bilateral denoise | `d=5, sigmaColor=40, sigmaSpace=5` | Removes sensor noise while keeping the edges of soil grains and aggregates. |
| CLAHE on lightness | LAB colour space, L channel only, `clipLimit=2.0`, `8×8` tiles | Evens out shadows and uneven field light so texture is visible. Applied only to lightness, so the soil's hue is not altered. |
| GrabCut background removal | central 80% rectangle, 3 iterations, morphological clean-up | Separates the sample from a hand, tray rim or grass. Produces a separate segmented image; the enhanced photo keeps the full frame, so nothing is lost when segmentation is imperfect. If it would keep under 10% of the frame it is discarded as a bad segmentation. |
| White balance | **deliberately not applied** | Grey-world balancing assumes a scene averages to grey. A close-up of brown soil does not, so it would distort the real colour. Proper correction needs a reference card in the frame. |

Feature-preserving augmentation for a future training pipeline lives alongside the
pipeline: flips, 90° rotations, small rotations with reflected borders, and mild
brightness/contrast jitter. Hue shifts, channel swaps and greyscale conversion are
deliberately excluded, because colour is the feature a soil model would learn from.
`GET /api/images/{id}/augmentations` renders a preview sheet on request;
`build_dataset.py --augment N` writes copies to disk for training.

Every image also gets quality metrics (brightness, contrast, Laplacian sharpness,
clipped-pixel ratio, with plain-language warnings) and colour statistics (mean RGB,
CIE L\*a\*b\*, HSV, and three dominant colours by k-means). All of it is stored as JSONB
and shown in the interface.

Dataset collection: `dataset/tools/build_dataset.py` and `dataset/DATASET.md`.
**No dataset has been obtained** — see section 10.

### 4. PostgreSQL integration

Four related tables (`database/schema.sql`):

```
farmers ──┬──< farms ──< soil_tests ──< soil_images
          ├──< soil_tests
          └──< soil_images
```

- `farmers 1 ──< farms`, `ON DELETE CASCADE`.
- `farms 1 ──< soil_tests`, optional, `ON DELETE SET NULL` — deleting a farm keeps
  its soil tests and simply unlinks them.
- `farmers 1 ──< soil_tests`, `ON DELETE CASCADE`.
- `soil_tests 1 ──< soil_images`, optional, `ON DELETE SET NULL` — deleting a soil test
  keeps its photos and simply unlinks them, because a photo is evidence in its own right.
- `UNIQUE (farmer_id, sha256)` stops the same photo being stored twice per farmer.
- `CHECK` constraints enforce every value range at the database level.
- Image **files** live on disk; the database holds their metadata, checksum, validation
  results, pipeline parameters, quality metrics and colour statistics.

---

## 9. Error handling

| Situation | What happens |
|---|---|
| PostgreSQL is down at startup | The server still starts and logs a clear explanation. The web page loads and shows a red banner saying what to check. |
| PostgreSQL goes down while running | Requests return HTTP 503 with a message naming `DATABASE_URL` and PostgreSQL. The page shows the banner. |
| PostgreSQL comes back | The connection recovers automatically and the banner clears within about 20 seconds. No restart needed. |
| Invalid form values | Each field shows its own message, both in the browser and from the server. |
| Rejected image | The exact reason and the failed check are shown, with the file preview kept so you can try another. |
| Database insert fails after files were written | The files are deleted, so no orphans are left behind. |
| Image file missing from disk | A 404 explains that the record exists but the file is gone, rather than a stack trace. |
| Session expires | A message appears and you are returned to the login page. |
| Server unreachable | The page says so and tells you how to restart it. |

---

## 10. Honest limitations

1. **The soil-image dataset is not from USDA or ICAR**, which the brief named and
   which publish no such labelled image corpus. It is a public research dataset of
   1,189 photographs under **CC BY-NC 4.0** — non-commercial only, and the citation
   in `dataset/DATASET.md` is a condition of use, not a courtesy. It carries no field
   metadata, so the test split could not be held out by location.
2. **The soil-type CNN is trained but not validated on field data.** 86.11% accuracy
   and macro F1 0.80 on a held-out split of that dataset. Quote both: the gap between
   them is class imbalance, and alluvial soil scores **F1 0.42** on 36 training images.
   Accuracy on a farmer's own field would very likely be lower.
3. **The deficiency classifier is still trained on synthetic samples** generated from
   published soil-test bands. Every one of its responses carries
   `trained_on_real_data: false`. This is the model behind the nutrient advice.
4. **Nutrient values are never estimated from photographs.** N, P, K, pH, organic
   matter and moisture come only from the soil test form. The CNN classifies soil
   *type* and nothing else.
5. **The degradation predictor is fitted, not trained.** Ordinary least squares fitted
   to one field's own readings at request time — no training corpus, no accuracy
   figure, `is_trained_model: false`. It refuses to report a trend below 3 readings,
   under 60 days of span, or above p = 0.05. See `docs/MODEL_EVALUATION.md` section 4.
6. **The advisory rules are illustrative.** The thresholds are commonly published
   soil-test bands, not values validated for your region, crop or lab method.
7. **A partially corrupted JPEG may still be accepted.** libjpeg can recover a JPEG
   whose middle bytes are damaged, and OpenCV then decodes it with visible artefacts.
   The guarantee made and tested is that the server never crashes: it either accepts a
   decodable image or returns 422.
8. **The server cannot confirm a photo shows soil.** It validates that the file is a
   genuine, complete, decodable image. Upload a photo of a wall and it will be accepted.
9. **No HTTPS, rate limiting or email verification.** This is a local demonstration
   application, not a deployment. Run it on `127.0.0.1`.
10. **S3 object storage works but has only been tested against the S3 protocol.** 23
    tests run the real upload and download endpoints against `moto`, an in-process S3
    implementation, with nothing written to local disk. No AWS or GCS credentials exist
    in this project, so it has never touched a real bucket. Local disk remains the
    default. See `docs/DEPLOYMENT.md` section 9.
11. **Deployed to Render on the free plan — without the CNN.** 512 MB of RAM cannot
    hold PyTorch, so `INSTALL_ML=false` there and the API reports the soil-type model
    unavailable, exactly as it does on any machine without torch. Uploaded photographs
    also do not survive a redeploy, because they sit on the container's own disk. An
    Azure VM was attempted first and blocked: the student subscription has no deployable
    VM size in any region its policy allows. See `docs/RENDER.md` and `docs/AZURE.md`.
12. **The Docker image and CI pipeline run; a full-feature cloud deployment is still
    untested.** CI
    run #1 on 11 December 2026 passed on the first attempt, and a `compose` job now
    brings the full stack up, writes and reads a record through it, and restarts the
    app to prove the named volumes hold. What has never been done is deploying to a
    real cloud: S3 storage is tested against the S3 protocol with `moto`, never
    against real AWS or GCS with real IAM credentials.
13. **The `.bat` files could not be tested.** They were written on Linux, where there is
    no `cmd.exe`. The underlying commands are all verified; if a `.bat` file misbehaves,
    the manual commands in sections 2 to 4 work.
14. **Lighthouse was measured on the login page only** (PWA 100, Performance 96 — see
    `docs/LIGHTHOUSE.md`). Lighthouse runs unauthenticated, so the dashboard, analysis
    and advisory screens were not audited and would score lower. It has also never run
    on a physical low-end Android device, so camera latency and thermal behaviour there
    remain unknown.
15. **Sarvam AI voice works, verified live on 11 December 2026.** Its 25 automated
    tests still mock the HTTP layer, because they must run without a key and without
    network access — so the tests prove the request shape and every failure path, and
    the live run proves Sarvam accepts it. Cloud speech needs `SARVAM_API_KEY` in
    `.env`; without one the browser voice is used, and on many devices that means no
    Kannada or Tamil. See `docs/VOICE.md`.
16. **Fonts load from Google Fonts.** Offline, the interface falls back to a system font
    and looks slightly different. Nothing breaks.
17. **Single user per browser session,** and images are served through the API rather
    than a CDN, so a page with many large images loads slowly.

---

## 11. Submitting

1. Run the application and work through section 5 so you know it works on your machine.
2. Run `test.bat` and screenshot the result.
3. Capture real screenshots following **`docs/SCREENSHOTS.md`**, saving them into the
   three `screenshots/` folders.
4. Fill in the source and licence table in `dataset/DATASET.md` if you collect images.
5. **Delete `.env`** before zipping — it contains your database password.
   `.env.example` stays.
6. Optionally delete `venv/`, `storage/` and `__pycache__/` to make the archive smaller.

### About the screenshots already in the folders

The three `screenshots/` folders contain 47 screenshots captured from this application
actually running against a live PostgreSQL 16 database. They are real captures, not
mockups. Each folder has a README listing every file and how it was produced.

Two honest caveats, repeated in those READMEs:

- The soil photos used are **synthetic textures generated with OpenCV**, because the
  build environment had no camera and no dataset. The validation, preprocessing and
  database records are genuine; the images are not photographs of soil.
- The API screenshots were taken from the same app served with Swagger UI's JavaScript
  loaded locally rather than from its CDN, which the build environment could not reach.
  On your machine, plain `http://127.0.0.1:8000/docs` shows exactly the same page.
- The database screenshots are real `psql` sessions, not pgAdmin.

**Re-capture them on your machine with your own soil photos before submitting.** Keep
the same file names and overwrite. Screenshots from your own run are stronger evidence,
and `docs/SCREENSHOTS.md` lists exactly what to capture.
