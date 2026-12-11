# AI-Powered Soil Analytics System

Context for Claude Code. Read this before changing anything.

## What this is

A local web application. A farmer registers, records soil test readings
(nitrogen, phosphorus, potassium, pH, organic matter, moisture), and uploads soil
photographs. The server validates each image, preprocesses it with OpenCV, and
stores both the readings and the image metadata in PostgreSQL.

The full brief runs to 8 weeks in 4 modules. **Weeks 1-3 are complete:**

- Week 1 - registration, JWT login, password hashing, logout, protected routes,
  per-user dashboard
- Week 2 - farm management (add, view, edit, delete), soil test readings with
  validation, stored in PostgreSQL and linked to farms and users
- Week 3 - image upload (JPEG/PNG/WebP), device camera capture with front/rear
  switching, preview, format and size validation, EXIF orientation correction,
  resize and normalise, CLAHE, GrabCut background removal, feature-preserving
  augmentation, store and retrieve

**Weeks 4-8 are not started:** CNN soil classification, Grad-CAM, gradient-boosted
deficiency prediction, SHAP, hybrid fusion, crop and fertiliser recommendation,
degradation trends, PDF reports, multilingual support, voice, PWA.
Week 4 is blocked on the soil image dataset, which does not exist yet.

Repository: `Assrar2007/ai-soil-analytics-system` (private)

## Constraints — do not break these

This project deliberately claims nothing it cannot back up. Keep it that way.

- **No model here is trained on real field data.** Two exist, and both must stay
  labelled wherever they appear:
  - the **deficiency classifier** is trained on *synthetic* samples generated from
    published soil-test bands. Its ~96.75% accuracy is high because it learned the
    thresholds it was generated from. Never quote that figure without the word
    "synthetic" beside it. Every response must keep `trained_on_real_data: false`.
  - the **soil-type CNN** is trained (10 Dec 2026) on 1,189 real photographs:
    **86.11% accuracy, macro F1 0.80**. Quote both, never accuracy alone — the gap
    between them is the class imbalance. Alluvial F1 is **0.42** on 52 images; say
    so whenever per-class results are discussed. The dataset is CC BY-NC 4.0 and
    **requires citation** (`dataset/DATASET.md`); it has no field metadata, so the
    test split is not held out by location and the figure flatters new ground.
    Weights stay `.gitignore`d. Do not commit weights from `--allow-smoke-test`.
- **Nutrient values are never estimated from photographs.** They come only from soil
  test data the user types in. No amount of image processing changes this.
- **Crop ranking, fertiliser arithmetic and trend analysis are rules and arithmetic**,
  not trained models. They carry `is_trained_model: false` and a "Rules & arithmetic"
  badge on screen. Keep both.
- **Fertiliser arithmetic must stay exact.** DAP meets phosphorus first and the
  nitrogen it also supplies is subtracted before urea is calculated; bag counts round
  **up**. `backend/tests/test_advisory.py` pins these to the chemistry. A plan that is
  quietly 15% out would pass a loose assertion and could cost a farmer a season.
- **The dataset is real and its terms are binding.** CC BY-NC 4.0: non-commercial
  only, attribution required. `ml/data/` stays `.gitignore`d — do not redistribute
  the images. Never invent a source, a licence or a file count.
- **Screenshots show the real running application.** Do not create mockups or present
  a screenshot as proof of something that has not been run.
- **Say what has not been run.** The Dockerfile, compose file and CI workflow have
  never been executed (no Docker daemon, no GitHub Actions run). `docs/DEPLOYMENT.md`
  opens with a table saying so. Keep that table honest as things get verified.
- **Translations are not expert-reviewed.** The settings screen says so and reports
  how many keys fall back to English. Do not remove either statement.
- **Never add an accuracy figure for anything measured on real soil.** Nothing has
  been, so any number would be fabricated.

If a change would require weakening one of these, stop and ask first.

## Stack

| Layer | Choice |
|---|---|
| Backend | FastAPI + Uvicorn |
| Auth | PyJWT (HS256) + PBKDF2-SHA256 passwords |
| ORM | SQLAlchemy 2 + psycopg2-binary |
| Database | PostgreSQL 13+ (developed on 16, also run on 19) |
| Images | opencv-python-headless + NumPy |
| Frontend | Plain HTML/CSS/JS, no build step, served by the same process |

**Python 3.10–3.13 only.** On 3.14 the pinned OpenCV and psycopg2 wheels may not
exist and pip falls back to compiling from source, which fails without a
compiler. On Windows create the venv with `py -3.13 -m venv venv`.

## Layout

```
backend/app/
  main.py          app setup, error handlers, static files
  config.py        settings from .env
  database.py      engine, session, reconnection, health check
  models.py        farmers, soil_tests, soil_images
  schemas.py       request/response validation
  security.py      PBKDF2 password hashing, HMAC-signed tokens
  deps.py          current-farmer dependency
  routers/         auth, farms, soil_tests, images, dashboard
  services/
    image_validation.py   the eight server-side checks
    preprocessing.py      the OpenCV pipeline
    storage.py            file storage, atomic writes
    advisory.py           rule-based interpretation (demo)
backend/tests/     137 tests
frontend/          index.html, css/styles.css, js/app.js
database/          schema.sql, setup_database.sql, demo_queries.sql
dataset/           DATASET.md, tools/build_dataset.py, raw/, processed/
docs/              API.md, TESTING.md, SCREENSHOTS.md, Milestone2_Report.docx
screenshots/       Backend_API, Database, WebpageUI_Screenshots, Web UI(Dashboard)
```

## Running

```bash
python -m venv venv          # py -3.13 -m venv venv on Windows
pip install -r requirements-dev.txt
cp .env.example .env         # then set the PostgreSQL password and SECRET_KEY
python run.py                # or run.bat on Windows
```

App at http://127.0.0.1:8000, API docs at /docs (22 endpoints).

Databases are created once with `database/setup_database.sql`. Tables are created
automatically by the application on first connection — do not add a migration
tool unless asked.

## Testing

```bash
python -m pytest backend/tests -v    # or test.bat
```

**137 tests, all passing.** They need `TEST_DATABASE_URL` in `.env` and refuse to
run unless that database name contains `test`, because they drop and recreate
every table.

Run the suite before committing. A bug reached the repo once because a change
was made without running it.

## Key implementation details

**Image validation** (`services/image_validation.py`) — eight checks, cheapest
first, nothing written to disk until all pass: file present, extension
allow-list, size limits, magic bytes (the browser's content-type is never
trusted), extension matches content, header dimensions before decode
(decompression-bomb defence), completeness, OpenCV decode plus minimum size.
Failures return the right status code and an `X-Failed-Check` header.

**EXIF orientation** (`services/image_validation.py`) — images are decoded with
`IMREAD_IGNORE_ORIENTATION` and the rotation applied explicitly from the EXIF tag.
OpenCV would do this itself, but silently and differently across versions. Do not
"simplify" this back to a plain `IMREAD_COLOR` decode: the explicit path is what
makes the behaviour recordable and stable.

**Preprocessing** (`services/preprocessing.py`) — decode to BGR, apply orientation,
resize and centre crop to 512×512 (INTER_AREA shrinking, INTER_CUBIC enlarging),
bilateral denoise (d=5, sigmaColor=40, sigmaSpace=5), GrabCut background removal,
CLAHE on the L channel in LAB (clipLimit 2.0, 8×8 tiles). White balance is
deliberately **not** applied: grey-world assumes a scene averages to grey, which a
close-up of brown soil does not. Keep that comment in the code; it explains a
deliberate omission.

GrabCut produces a *separate* segmented image. The enhanced photo keeps the full
frame on purpose, so an imperfect segmentation never destroys the record. If
segmentation would keep under 10% of the frame it is discarded as a bad result.

**Augmentation** is for a future training pipeline only, never applied to a
farmer's stored record. It uses flips, rotations and mild brightness jitter;
hue shifts and greyscale are excluded because colour is the feature of interest.

**Camera capture** (`frontend/js/app.js`) — `getUserMedia` with `facingMode`,
front/rear switching, and the selfie view un-mirrored on capture. The stream handle
lives at module scope (`activeCameraStream`) and is stopped on `hashchange` and
`pagehide`; without that the camera light stays on after navigating away.

**Database** — `farmers → farms` and `farmers → soil_tests` cascade on delete.
`farms → soil_tests` and `soil_tests → soil_images` are optional and use ON DELETE
SET NULL, so deleting a farm keeps its soil tests and deleting a test keeps its
photographs. `UNIQUE (farmer_id, sha256)` blocks duplicate uploads. CHECK
constraints enforce every measurement range at the database level as well as in
the API. Preprocessing steps, quality metrics and colour features are JSONB.

A test compares `database/schema.sql` against the tables the application creates,
column for column and constraint for constraint. If you change a model, update
`schema.sql` too or that test fails.

## Conventions

- Validation happens twice: Pydantic in the API, CHECK constraints in PostgreSQL.
- Error responses are `{"detail": "..."}`, with an `errors` list of
  `{field, message}` for validation failures. The frontend relies on that shape.
- Image files live on disk under UUID names; only metadata goes in the database.
- `.env` is gitignored and must never be committed. `.env.example` has no real
  values.
- The frontend is one file of plain JavaScript. Do not introduce a framework or a
  build step without being asked.

## Open items

- **Weeks 1-8 are implemented, including deployment artefacts.** What is *not* done
  is training the soil-type CNN (no dataset) and verifying the Docker/CI paths.
- The frontend is plain HTML/CSS/JS. The brief names Next.js with `next-pwa` and
  `next-i18next`; the service worker, manifest and i18n were implemented by hand
  instead, with no build step. `frontend/js/`: `i18n.js`, `voice.js`, `pwa.js`,
  `app.js` (shell, auth, farms, tests, images), `advisory.js` (Weeks 4-8 screens).
  Load order matters — `advisory.js` uses helpers defined in `app.js`.
- **Rendering is sequenced.** `render()` increments `renderSeq`; every async page
  function captures `const seq = renderSeq` and guards its DOM writes with
  `if (stale(seq)) return;`. Any new async page must do the same, or a slow fetch
  will overwrite whatever page the user has navigated to since.
- **Do not name a variable `t` in `app.js` or `advisory.js`** — `t()` is the
  translation function, and a loop variable called `t` shadows it silently.
- Translation covers the advisory screens only. Backend-generated prose (crop
  reasons, schedule stage names, alert text) is still English in every language.
- No soil dataset collected. `dataset/DATASET.md` holds the protocol and a
  source/licence table to fill in once images exist. Training:
  `python ml/tools/train_soil_cnn.py --raw ml/data/soil_types` (refuses to write
  weights below 30 images per class unless `--allow-smoke-test`).
- Docker and the GitHub Actions workflow have never been run. See the status table
  at the top of `docs/DEPLOYMENT.md`.
- Screenshots should be re-captured with real soil photographs.
- `docs/Milestone2_Report.docx` has `[your name]` in the byline.
- Units are kg/ha for NPK. If the mentor uses mg/kg, the limits are in
  `backend/app/schemas.py` and `database/schema.sql`.
- Camera capture is untested on a real phone. It needs HTTPS when the app is
  reached over a network; `127.0.0.1` is exempt.
- The `.bat` files were written on Linux and have only been run on Windows by the
  user, not in automated testing.
