# System architecture and data flow

Two diagrams. Both are SVG (editable, scales cleanly) with a PNG beside each for
pasting into slides or documents.

## System architecture

![Architecture](diagrams/architecture.png)

`diagrams/architecture.svg` · `diagrams/architecture.png`

Four layers: a plain-JavaScript progressive web app in the browser, a FastAPI
application, a service layer holding all the domain logic, and PostgreSQL with
filesystem image storage beside it.

Two points the diagram makes deliberately:

- **Model artefacts are shown separately from the code that uses them.** The
  deficiency model ships; the soil-type CNN does not. That asymmetry is the
  single most important fact about this system and it should be visible in any
  description of it.
- **There is no arrow from image storage to nutrient values.** No component
  derives nitrogen, phosphorus, potassium, pH, organic matter or moisture from a
  photograph.

## Data flow

![Data flow](diagrams/data_flow.png)

`diagrams/data_flow.svg` · `diagrams/data_flow.png`

The two inputs — a photograph and a set of soil test values — travel in separate
lanes and meet only at fusion. Today fusion refuses, because the image lane has
no trained model, so everything in the output step is produced from the soil test
lane alone.

The dashed red path is implemented but inactive. It becomes active when
`ml/tools/train_soil_cnn.py` is run against a labelled dataset.

## Regenerating the PNGs after editing an SVG

The SVGs are the source. To re-render:

```bash
python - <<'PY'
from playwright.sync_api import sync_playwright
import pathlib
for name, w, h in [("architecture", 1180, 860), ("data_flow", 1240, 960)]:
    svg = pathlib.Path(f"docs/diagrams/{name}.svg").read_text()
    tmp = pathlib.Path("_render.html")
    tmp.write_text(f"<!doctype html><html><body style='margin:0'>{svg}</body></html>")
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=2)
        pg.goto(tmp.resolve().as_uri()); pg.wait_for_timeout(700)
        pg.screenshot(path=f"docs/diagrams/{name}.png")
        b.close()
    tmp.unlink()
PY
```

Rendering through Chromium rather than a converter keeps the output identical to
what a browser shows, and needs no extra dependency — Playwright is already
installed for the end-to-end tests.
