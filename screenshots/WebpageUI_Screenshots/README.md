# Web interface screenshots

25 screenshots of the application actually running. Captured on 14 November 2026 from
a real Chromium browser driving the live app at `http://127.0.0.1:8000`, backed by a
live PostgreSQL 16 database. Nothing here is a mockup or a drawing.

| File | What it shows |
|---|---|
| `01_login_page.png` | Login screen |
| `02_register_page.png` | Registration form, filled in |
| `03_dashboard_empty_state.png` | Dashboard before any data exists |
| `04_soil_test_form_blank.png` | Empty soil test form |
| `05_soil_test_form_validation_errors.png` | Real per-field errors after submitting bad values |
| `06_soil_test_form_filled.png` | Soil test form with valid values |
| `07_soil_test_saved_detail.png` | Saved record with the rule-based interpretation |
| `08_upload_page.png` | Upload screen |
| `09_upload_rejected_invalid_file.png` | A text file renamed `.jpg`, rejected by the server |
| `10_upload_preview_selected.png` | File chosen, with browser preview |
| `11_server_validation_checks_passed.png` | All eight server-side checks passing |
| `12_opencv_before_after_result.png` | Full result page after upload and preprocessing |
| `13_opencv_comparison_closeup.png` | The before/after comparison on its own |
| `14_quality_and_colour_metrics.png` | Quality metrics and colour statistics |
| `15_duplicate_upload_detected.png` | The same file uploaded twice, detected by checksum |
| `16_dashboard_with_records.png` | Dashboard with 3 soil tests and 3 images |
| `17_history_soil_tests.png` | Soil test history table |
| `18_history_search_filter.png` | History filtered by a search term |
| `19_history_soil_images.png` | Image history |
| `20_image_record_detail.png` | One image record in full |
| `21_soil_test_with_linked_image.png` | A soil test showing its linked photo |
| `22_delete_confirmation.png` | Deletion confirmation dialog |
| `23_mobile_dashboard.png` | Dashboard at 390px phone width |
| `24_database_unavailable_banner.png` | PostgreSQL actually stopped: the handled failure |
| `25_recovered_after_database_restart.png` | PostgreSQL restarted: banner gone, records load again |

## Two things to be aware of

**The soil photos are synthetic.** `sample_clay_red.jpg`, `sample_sandy_pale.jpg` and
`sample_loam_dark.png` are textures generated with NumPy and OpenCV in the build
environment, which had no camera and no soil dataset. They are real image files that
went through the real validation and the real OpenCV pipeline, so the processing,
metrics and database records are genuine - but they are not photographs of soil, and
they are not from any dataset.

**The account and readings are example data** ("Asha Patil", Plot A/B/C). The values are
plausible but were typed in for the demonstration; they are not from a soil lab.

## You should re-capture these yourself

These screenshots prove the software works. For a submission, screenshots from **your**
machine with **your** photos are stronger evidence. Re-run the same steps following
`docs/TESTING.md` and replace these files, keeping the same names. In particular,
replace 09 to 21 using real soil photographs you have taken.
