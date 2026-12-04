# API screenshots

14 screenshots of the live API documentation page, with real requests executed against
the running server and real responses returned by it. Captured on 14 November 2026.

| File | What it shows |
|---|---|
| `01_api_documentation_overview.png` | All 22 endpoints, grouped by area |
| `02_register_farmer_201.png` | `POST /api/auth/register` -> 201 and the created farmer |
| `03_login_access_token_200.png` | `POST /api/auth/login` -> 200 with an access token |
| `04_authorize_with_token.png` | The Authorize dialog with the real token pasted in |
| `05_soil_test_create_201.png` | `POST /api/soil-tests` -> 201 with the saved record |
| `06_soil_test_invalid_422.png` | The same endpoint with bad values -> 422, one message per field |
| `07_soil_test_history_200.png` | `GET /api/soil-tests` -> paginated history |
| `08_soil_test_statistics_200.png` | `GET /api/soil-tests/stats` -> averages, minimum, maximum |
| `09_rule_based_interpretation_200.png` | Interpretation showing `"is_trained_model": false` |
| `10_image_validate_checks_200.png` | `POST /api/images/validate` -> all eight checks listed |
| `11_image_upload_201.png` | `POST /api/images` -> 201 with pipeline, quality and colour data |
| `12_image_rejected_415.png` | A renamed text file -> 415 with the reason |
| `13_health_check_200.png` | `GET /api/health` -> database reachable |
| `14_dashboard_summary_200.png` | `GET /api/dashboard/summary` -> counts and recent activity |

## How these were captured, stated plainly

The build environment has no internet access. FastAPI's `/docs` page loads the Swagger
UI JavaScript from a CDN, so that page renders blank there. To capture these, the same
unmodified application was served with the Swagger UI files loaded from local copies
instead of the CDN, at `/docs-local`.

Everything shown is real: the same app, the same OpenAPI schema, the same endpoints, and
real requests executed against the live server with a live PostgreSQL database. Only
where the browser fetched the Swagger JavaScript from was different. **On your machine
with internet access, plain `http://127.0.0.1:8000/docs` gives exactly this page**, so
re-capturing these from `/docs` is straightforward and worth doing.

The uploaded files are synthetic textures generated with OpenCV, not soil photographs
(see the note in `../WebpageUI_Screenshots/README.md`).

## One quirk worth knowing before you demonstrate this

On `POST /api/images`, Swagger UI pre-fills the optional `soil_test_id` box with the
literal word `string`. If you execute without changing it, the API correctly answers
**422 "soil_test_id must be a whole number."** Clear that box, or type a real soil test
id, before pressing Execute. Screenshot 11 was taken with `soil_test_id=1`.
