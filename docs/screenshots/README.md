# Screenshots

Captured on 9 December 2026 from the application running locally against
PostgreSQL 16, using Playwright with Chromium at 1340x900 and a 2x device scale.
They are screenshots of the real running software, not mockups.

| File | What it shows |
|---|---|
| `week5_soil_analysis_shap.png` | Soil health score ring, deficiency prediction with its SHAP contributions, published nutrient bands, and the hybrid-fusion panel reporting that no soil type was predicted |
| `week5-6_crop_advisory.png` | Ranked crops with suitability bars and per-crop reasoning, the fertiliser plan with whole-field totals and bag counts, the three-stage application schedule, and soil improvement actions |
| `week6_advisory_list.png` | Choosing a soil test to get advice for |
| `week7_trends_and_alerts.png` | Six measures charted over three samples, direction badges, and severity-sorted alerts for a degrading soil |
| `week7_compare_tests.png` | Two soil tests side by side with change and direction per measure |
| `week8_settings_language_pwa.png` | Language picker reporting how many keys fall back to English, the translation-scope and unreviewed-translation notices, speech availability, install card and offline-cache control |
| `week8_advisory_hindi.png` | The same advisory screen in Hindi |

## What the screenshots honestly show

- The **data is demonstration data** entered through the UI during capture: one farm
  ("North plot", 4.5 acres) with three soil tests across 2026 showing a declining
  trend. These are not measurements from a real field.
- The deficiency prediction comes from a model trained on **synthetic** data. The
  "Synthetic-trained model" badge is visible in the screenshot and is not decoration.
- The soil-type panel reads **"no soil type is predicted"** because no trained CNN
  ships with this project. That is the real state of the software, not a loading error.
- `week8_settings_language_pwa.png` shows **no install button**, because headless
  Chromium does not fire `beforeinstallprompt`. The fallback instructions shown in its
  place are what a user sees in that situation.
- "Voice for English: Not installed on this device" is accurate for the capture
  machine, which has no speech voices installed.
