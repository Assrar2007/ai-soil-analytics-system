# Database screenshots

8 screenshots of real `psql` sessions against the live `soil_analytics` database on
PostgreSQL 16, captured on 14 November 2026. The queries come from
`database/demo_queries.sql`.

| File | What it shows |
|---|---|
| `01_tables_and_structure.png` | The three tables, and the full column list of `soil_images` |
| `02_farmers_table.png` | Farmer rows (password hashes deliberately not selected) |
| `03_soil_tests_table.png` | Soil test rows: N, P, K, pH, organic matter, moisture |
| `04_soil_images_table.png` | Image records in expanded form, including checksum and sizes |
| `05_relationship_join.png` | Images joined to their soil test and farmer, plus per-test image counts |
| `06_opencv_results_jsonb.png` | OpenCV quality and colour results stored as JSONB |
| `07_constraints.png` | Primary keys, foreign keys and every CHECK constraint |
| `08_check_constraint_rejects_bad_data.png` | PostgreSQL refusing a pH of 15, and the current image links |

Screenshot 08 is the useful one for marking: it shows the database itself rejecting an
invalid value with `violates check constraint "ck_soil_tests_ph"`, proving the rules are
enforced in PostgreSQL and not only in the API.

## How these were captured

The build environment has no pgAdmin and no desktop, so these are screenshots of a real
terminal (`xterm` on a virtual display) running `psql` against the live database. The
output is genuine query output, not typed or edited.

**If your mentor expects pgAdmin screenshots, re-capture these yourself.** Open pgAdmin,
connect to `soil_analytics`, paste each query from `database/demo_queries.sql` into the
Query Tool, and screenshot the result grid. The data and the queries are identical; only
the tool differs.

The records shown were created through the running application during the screenshot
session, using example readings and synthetic images (see
`../WebpageUI_Screenshots/README.md`).
