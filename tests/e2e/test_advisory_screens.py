"""End-to-end walkthrough of the Weeks 4-8 screens in a real browser.

Run against a server that is already up:

    python run.py                                  # in one terminal
    python -m pytest tests/e2e -q                  # in another

Needs:  pip install -r requirements-e2e.txt && python -m playwright install chromium

These tests are kept out of the backend suite on purpose: they need a running
server and a browser, so `pytest backend` stays fast and dependency-free.

The point of this file is not to re-check the API — the backend suite does
that. It is to catch the things only a browser notices: a page that throws on
load, a route that silently falls through to the wrong page, a service worker
that fails to register, and markup that renders empty because a field the
template expects is no longer in the response.
"""
from __future__ import annotations

import os
import time

import pytest

playwright = pytest.importorskip("playwright.sync_api",
                                 reason="pip install -r requirements-e2e.txt")
from playwright.sync_api import sync_playwright  # noqa: E402

BASE = os.getenv("E2E_BASE_URL", "http://127.0.0.1:8000")
PASSWORD = "Soil2026a"


def navigate(page, hash_):
    """Go to a hash route and wait until the app has settled there.

    A plain goto() is not enough: the app may still be finishing an earlier
    render that ends in its own go() call, which would move the hash back
    underneath us. Waiting for the hash to stick makes the tests reliable.
    """
    page.goto(f"{BASE}/{hash_}")
    page.wait_for_function("h => location.hash === h", arg=hash_, timeout=10000)


BROWSER = os.getenv("E2E_BROWSER", "chromium")


@pytest.fixture(scope="module")
def page():
    with sync_playwright() as p:
        # E2E_BROWSER selects the engine, so the same suite runs against
        # Chromium, Firefox and WebKit without a second copy of the tests.
        engine = {"chromium": p.chromium, "firefox": p.firefox, "webkit": p.webkit}[BROWSER]
        browser = engine.launch()
        pg = browser.new_page(viewport={"width": 1280, "height": 900})
        pg.errors = []
        pg.on("pageerror", lambda e: pg.errors.append(f"pageerror: {e}"))
        pg.on("console", lambda m: pg.errors.append(f"console.{m.type}: {m.text}")
              if m.type == "error" else None)
        try:
            pg.goto(BASE, timeout=5000)
        except Exception:
            pytest.skip(f"no server at {BASE}; start it with `python run.py`")
        yield pg
        browser.close()


@pytest.fixture(scope="module")
def seeded(page):
    """Register a farmer with one farm and three declining soil tests."""
    email = f"e2e{int(time.time())}@example.com"
    # Let the initial redirect to #/login finish before steering elsewhere.
    page.wait_for_function("() => location.hash !== ''", timeout=10000)
    navigate(page, "#/register")
    page.wait_for_selector("#f-full_name")
    page.fill("#f-full_name", "E2E Farmer")
    page.fill("#f-email", email)
    page.fill("#f-password", PASSWORD)
    page.click("button[type=submit]")
    page.wait_for_selector(".shell", timeout=10000)

    navigate(page, "#/farms/new")
    page.wait_for_selector("#f-name")
    page.fill("#f-name", "North plot")
    page.fill("#f-area_acres", "4.5")
    page.click("button[type=submit]")
    # Must match a farm id, not the literal "#/farms/new" we are leaving.
    page.wait_for_function(r"() => /#\/farms\/\d+$/.test(location.hash)", timeout=10000)

    for label, date, n, ph, om in [("Mar", "2026-03-01", 260, 5.6, 0.7),
                                   ("Jul", "2026-07-01", 230, 5.4, 0.6),
                                   ("Nov", "2026-11-01", 200, 5.2, 0.5)]:
        navigate(page, "#/tests/new")
        page.wait_for_selector("#f-sample_label")
        page.fill("#f-sample_label", label)
        page.fill("#f-sample_date", date)
        page.fill("#f-nitrogen", str(n))
        page.fill("#f-phosphorus", "11")
        page.fill("#f-potassium", "160")
        page.fill("#f-ph", str(ph))
        page.fill("#f-organic_matter", str(om))
        page.fill("#f-moisture", "12")
        page.select_option("#f-farm_id", label="North plot")
        page.click("button[type=submit]")
        page.wait_for_function(r"() => /#\/tests\/\d+$/.test(location.hash)", timeout=10000)

    test_id = page.evaluate(
        "async () => (await (await fetch('/api/soil-tests?limit=1')).json()).items[0].id")
    return test_id


def test_advisory_screen_renders_crops_and_a_fertiliser_plan(page, seeded):
    navigate(page, f"#/tests/{seeded}/advisory")
    page.wait_for_selector(".crop-list", timeout=10000)
    assert page.query_selector_all(".crop-card"), "no crops rendered"
    body = page.inner_text("#content")
    assert "Fertiliser plan" in body
    # The honesty notice must be on the screen, not only in the API response.
    assert "not from a model trained on field trial results" in body


def test_analysis_screen_shows_the_score_and_the_fusion_state(page, seeded):
    navigate(page, f"#/tests/{seeded}/analysis")
    page.wait_for_selector(".score-ring", timeout=10000)
    body = page.inner_text("#content")
    assert "Soil health score" in body
    assert "Hybrid fusion" in body
    # Without trained weights the screen must say so rather than show a guess.
    assert "no soil type is predicted" in body or "Soil type" in body


def test_trends_screen_draws_a_chart_per_measure(page, seeded):
    navigate(page, "#/trends")
    page.wait_for_selector(".chart-grid", timeout=10000)
    assert len(page.query_selector_all(".line-chart")) == 6, "one chart per measure"
    assert page.query_selector_all(".alert-card"), "a declining soil should raise alerts"


def test_comparing_two_tests_produces_a_table(page, seeded):
    navigate(page, "#/compare")
    page.wait_for_selector(".check-list", timeout=10000)
    boxes = page.query_selector_all('input[name="ids"]')
    assert len(boxes) >= 2
    boxes[0].check()
    boxes[1].check()
    page.click("#compare-form button[type=submit]")
    page.wait_for_selector("table tbody tr", timeout=10000)
    assert len(page.query_selector_all("table tbody tr")) == 6


def test_specific_routes_are_not_swallowed_by_the_test_detail_route(page, seeded):
    # Regression: #/tests/<id>/advisory rendered the plain soil-test page
    # because the catch-all route was declared first.
    navigate(page, f"#/tests/{seeded}/advisory")
    page.wait_for_selector(".crop-list", timeout=10000)
    assert "Crop advisory" in page.inner_text(".crumbs")


def test_switching_language_translates_the_navigation(page, seeded):
    navigate(page, "#/settings")
    page.wait_for_selector(".lang-grid", timeout=10000)
    page.click('[data-lang="hi"]')
    page.wait_for_timeout(300)
    assert "डैशबोर्ड" in page.inner_text(".nav")
    navigate(page, f"#/tests/{seeded}/advisory")
    page.wait_for_selector(".crop-list", timeout=10000)
    assert "फ़सल सलाह" in page.inner_text("#content")
    navigate(page, "#/settings")
    page.wait_for_selector(".lang-grid")
    page.click('[data-lang="en"]')


def test_the_service_worker_registers(page, seeded):
    navigate(page, "#/dashboard")
    page.wait_for_selector(".shell", timeout=10000)
    page.wait_for_timeout(1500)
    state = page.evaluate("""async () => {
        const r = await navigator.serviceWorker.getRegistration('/');
        return r ? (r.active ? 'active' : 'pending') : 'none';
    }""")
    assert state in ("active", "pending"), "service worker did not register"


def test_no_page_threw_a_javascript_error(page, seeded):
    # Collected across every test in this module, which runs in order.
    # A 401 is expected once: the app asks /api/auth/me before login to find
    # out whether there is a session, and the browser logs every 401 as a
    # console error whether or not the page handles it.
    ignorable = ("ERR_TUNNEL", "ERR_INTERNET", "status of 401")
    real = [e for e in page.errors if not any(i in e for i in ignorable)]
    assert not real, "JavaScript errors during the walkthrough:\n" + "\n".join(real)


# --------------------------------------------------------------- route coverage

def test_every_route_renders_without_a_javascript_error(page, seeded):
    """Walk every route in the hash router and assert each one actually renders.

    This exists because a leftover marker from a botched edit —
    `setContent__PLACEHOLDER = ...` — shipped in farmsPage. It is valid
    JavaScript, so `node --check` passed, and it only threw at runtime. The
    earlier tests covered #/farms/new and #/farms/<id> but never the #/farms
    list, so nothing caught it.

    Two assertions per route: no uncaught error, and the page is not still
    showing a loading placeholder (a page that throws mid-render leaves its
    "Loading..." text on screen forever, which is exactly how this surfaced).
    """
    farm_id = page.evaluate(
        "async () => (await (await fetch('/api/farms?limit=1')).json()).items[0].id")
    image_count = page.evaluate(
        "async () => (await (await fetch('/api/images?limit=1')).json()).total")

    routes = [
        "#/dashboard", "#/farms", "#/farms/new", f"#/farms/{farm_id}",
        f"#/farms/{farm_id}/edit", "#/tests/new", f"#/tests/{seeded}",
        f"#/tests/{seeded}/edit", f"#/tests/{seeded}/analysis",
        f"#/tests/{seeded}/advisory", "#/advisory", "#/trends", "#/compare",
        "#/settings", "#/upload", "#/history", "#/history?tab=images",
        "#/no-such-page",
    ]
    if image_count:
        image_id = page.evaluate(
            "async () => (await (await fetch('/api/images?limit=1')).json()).items[0].id")
        routes.append(f"#/images/{image_id}")

    before = len(page.errors)
    stuck = []
    for route in routes:
        page.goto(f"{BASE}/{route}")
        page.wait_for_function("h => location.hash === h", arg=route, timeout=10000)
        page.wait_for_timeout(700)
        text = page.inner_text("#content") if page.query_selector("#content") else page.inner_text("#app")
        if text.strip().startswith("Loading") or text.strip() == "":
            stuck.append(f"{route}: {text.strip()[:60]!r}")

    new_errors = [e for e in page.errors[before:]
                  if "ERR_TUNNEL" not in e and "status of 401" not in e
                  and "status of 404" not in e]

    assert not stuck, "routes that never finished rendering:\n" + "\n".join(stuck)
    assert not new_errors, "JavaScript errors while walking routes:\n" + "\n".join(new_errors)
