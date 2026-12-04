# Which screenshots to capture

The three `screenshots/` folders are **empty on purpose**. A screenshot is evidence
that the software ran on your machine, so it has to come from your machine. Nothing in
this project fabricates one.

Capture these after you have actually performed each step. If you skip a step, leave
its screenshot out rather than substituting something else.

**On Windows:** `Win + Shift + S` to snip, or `Alt + PrtScn` for the active window.
Save as PNG. Before you start, add a soil test or two and upload at least one image, so
the screens are not empty.

Suggested file names are given so the folders stay in a sensible order.

---

## screenshots/Backend_API

From **http://127.0.0.1:8000/docs**.

| File | What to capture |
|---|---|
| `01_api_overview.png` | The full `/docs` page showing all endpoint groups |
| `02_register_response.png` | `POST /api/auth/register` executed, showing 201 and the farmer record |
| `03_login_response.png` | `POST /api/auth/login` executed, showing 200 and the `access_token` |
| `04_authorize.png` | The **Authorize** dialog with the token pasted in |
| `05_soil_test_create_201.png` | `POST /api/soil-tests` executed, showing 201 and the saved record |
| `06_soil_test_invalid_422.png` | The same endpoint with `"ph": 20`, showing 422 and the per-field error |
| `07_soil_test_history.png` | `GET /api/soil-tests` showing `total` and the items list |
| `08_soil_test_stats.png` | `GET /api/soil-tests/stats` showing averages, minimum and maximum |
| `09_interpretation.png` | `GET /api/soil-tests/{id}/interpretation` — make sure `"is_trained_model": false` is visible |
| `10_image_validate_ok.png` | `POST /api/images/validate` showing all eight checks passing |
| `11_image_upload_201.png` | `POST /api/images` showing 201 with the preprocessing, quality and colour blocks |
| `12_image_rejected_415.png` | `POST /api/images` with your renamed text file, showing 415 and the message |
| `13_health.png` | `GET /api/health` showing `"database": "ok"` |

For 11, scroll so the `preprocessing.steps` and `quality` sections are visible — that
single response is the clearest evidence that validation, OpenCV and the database all
work together.

---

## screenshots/Database

Use **pgAdmin** (Query Tool) or **psql**, connected to `soil_analytics`. The queries are
ready to copy from `database/demo_queries.sql`.

| File | Query | What it shows |
|---|---|---|
| `01_tables_list.png` | query 1, or the pgAdmin tree | The three tables exist |
| `02_farmers_table.png` | query 2 | Farmer rows (the query deliberately omits password hashes) |
| `03_soil_tests_table.png` | query 3 | Soil test rows with NPK, pH, organic matter and moisture |
| `04_soil_images_table.png` | query 4 | Image rows with format, size, dimensions and timestamps |
| `05_relationship_join.png` | query 5 | Images joined to their soil test and farmer — this is the relationship evidence |
| `06_opencv_jsonb.png` | query 6 | Brightness, sharpness, warnings, mean colour and step count stored as JSONB |
| `07_constraints.png` | query 7 | Foreign keys and CHECK constraints |
| `08_schema_diagram.png` | *(optional)* | pgAdmin's ERD for the `public` schema, if you want a diagram |

If your mentor wants to see the structure rather than the data, also screenshot the
columns view of `soil_images` in pgAdmin.

---

## screenshots/WebpageUI_Screenshots

From **http://127.0.0.1:8000**. Maximise the browser window first.

| File | What to capture |
|---|---|
| `01_login.png` | The login page |
| `02_register.png` | The registration form |
| `03_dashboard.png` | The dashboard with real data: the colour band, the three counts, recent tests, averages and latest images |
| `04_soil_test_form.png` | The empty **New soil test** form |
| `05_soil_test_form_errors.png` | The same form after submitting invalid values, with the red messages visible |
| `06_soil_test_saved.png` | A saved soil test's detail page, with the measurement tiles and the interpretation panel |
| `07_upload_page.png` | The upload page with a photo chosen and the preview showing |
| `08_upload_rejected.png` | The red panel after uploading the renamed text file, with the failed check named |
| `09_validation_passed.png` | The result of **Check image only**, with all eight ticks |
| `10_upload_result.png` | The before/after OpenCV comparison with the pipeline steps below it |
| `11_quality_and_colour.png` | The photo quality and colour statistics panels (scroll down on the same page) |
| `12_history_tests.png` | The history table with several soil tests and their image counts |
| `13_history_images.png` | The **Soil images** tab with thumbnails |
| `14_image_detail.png` | An image detail page showing metadata and the SHA-256 |
| `15_database_error.png` | The red banner with PostgreSQL stopped — proof that failures are handled |
| `16_mobile_view.png` | *(optional)* The dashboard with the window narrowed to phone width |

Number 15 is worth the trouble. Most submissions only show the happy path; showing a
handled failure is what separates a working project from a demo.

---

## Also worth capturing

Not required by the example folder layout, but good evidence. Put them in the folder
that fits best, or make a fourth folder named `Tests`.

| File | What to capture |
|---|---|
| `test_results.png` | The terminal after `test.bat`, showing **80 passed** |
| `server_startup.png` | The terminal when the server starts, showing it connected to PostgreSQL |
| `dataset_build.png` | The output of `python dataset/tools/build_dataset.py`, **only if** you actually collected photos |

---

## Before you zip the folder

- Check that no screenshot shows your database password, your `.env` file, or a
  personal email address you would rather not submit.
- Delete `.env`. Keep `.env.example`.
- Confirm each screenshot shows something you really did. If you did not run a step,
  leave the screenshot out and say so — an honest gap is defensible, a fabricated
  screenshot is not.
