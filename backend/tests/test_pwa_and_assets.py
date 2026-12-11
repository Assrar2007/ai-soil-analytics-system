"""Week 8: the progressive web app's plumbing.

These are cheap tests guarding things that break silently: a service worker
served from the wrong path controls nothing, a shell asset list that lists a
renamed file makes the whole install fail, and a manifest that stops being
valid JSON disables installation with no visible error.
"""
import json
import re
from pathlib import Path

FRONTEND = Path(__file__).resolve().parents[2] / "frontend"


def test_service_worker_is_served_from_the_root(client):
    # A worker served from /static/ can only control /static/, so navigations
    # would never be cached and the app would not be installable.
    r = client.get("/sw.js")
    assert r.status_code == 200
    assert "javascript" in r.headers["content-type"]
    assert r.headers.get("service-worker-allowed") == "/"


def test_manifest_is_served_and_is_valid_json(client):
    r = client.get("/manifest.webmanifest")
    assert r.status_code == 200
    manifest = json.loads(r.content)
    assert manifest["start_url"]
    assert manifest["display"] == "standalone"
    assert len(manifest["icons"]) >= 2
    for icon in manifest["icons"]:
        assert client.get(icon["src"]).status_code == 200, icon["src"]


def test_every_asset_the_worker_precaches_actually_exists(client):
    source = (FRONTEND / "sw.js").read_text(encoding="utf-8")
    listed = re.search(r"const SHELL_ASSETS = \[(.*?)\];", source, re.S)
    assert listed, "SHELL_ASSETS list not found in sw.js"
    urls = re.findall(r'"([^"]+)"', listed.group(1))
    assert urls
    assert len(urls) == len(set(urls)), "duplicate entries in SHELL_ASSETS"
    for url in urls:
        assert client.get(url).status_code == 200, f"precached asset missing: {url}"


def test_the_offline_page_is_available(client):
    r = client.get("/static/offline.html")
    assert r.status_code == 200
    assert "offline" in r.text.lower()


def test_api_requests_are_never_cached_by_the_worker():
    # Showing a stale soil reading as current could lead to the wrong
    # fertiliser being applied, so /api must stay network-only.
    source = (FRONTEND / "sw.js").read_text(encoding="utf-8")
    assert "network-only" in source.lower() or "networkOnly" in source


def test_the_page_loads_no_third_party_resources():
    # An installed PWA that fetches its font from a CDN shows unstyled text
    # whenever the device is offline, and leaks a request on every visit.
    html = (FRONTEND / "index.html").read_text(encoding="utf-8")
    assert "fonts.googleapis.com" not in html
    assert "fonts.gstatic.com" not in html
    assert not re.search(r'(src|href)="https?://', html), "external resource in index.html"


def test_the_self_hosted_font_is_served(client):
    css = (FRONTEND / "css" / "styles.css").read_text(encoding="utf-8")
    for url in re.findall(r'url\("([^"]+)"\)', css):
        assert client.get(url).status_code == 200, url


def test_every_script_the_page_loads_exists(client):
    html = (FRONTEND / "index.html").read_text(encoding="utf-8")
    for src in re.findall(r'<script src="([^"]+)"', html):
        assert client.get(src).status_code == 200, src


def test_translations_cover_the_same_keys_or_fall_back_visibly():
    source = (FRONTEND / "js" / "i18n.js").read_text(encoding="utf-8")
    # Every advertised language must have a table, even a partial one; the
    # app reports the shortfall rather than hiding it.
    for code in ("en", "hi", "kn", "ta"):
        assert re.search(r"\n  %s: \{" % code, source), f"no string table for {code}"
    assert "untranslatedCount" in source


def test_no_leftover_scaffolding_markers_in_the_frontend():
    """Catch edit markers that are valid JavaScript but undefined at runtime.

    `setContent__PLACEHOLDER = ...` once shipped in farmsPage: a leftover from a
    scripted edit whose revert missed it. `node --check` passes on it because it
    parses fine; under "use strict" it throws only when that page is opened.
    """
    suspects = ("__PLACEHOLDER", "TODO_REPLACE", "XXX_TEMP", "<<<<<<<", ">>>>>>>")
    offenders = []
    for path in sorted(FRONTEND.rglob("*.js")):
        text = path.read_text(encoding="utf-8")
        for marker in suspects:
            if marker in text:
                offenders.append(f"{path.name}: {marker}")
    assert not offenders, "leftover edit markers: " + ", ".join(offenders)


def test_every_frontend_script_is_strict_mode():
    # Strict mode is what turns an assignment to an undeclared variable into a
    # loud ReferenceError instead of a silent global — which is what made the
    # leftover marker above detectable at all.
    #
    # The directive must be the first *statement*, so skip leading comments and
    # blank lines rather than checking a fixed slice of the file: these files
    # open with a multi-line explanatory comment.
    for name in ("app.js", "advisory.js", "i18n.js", "voice.js", "pwa.js"):
        first_statement = None
        in_block_comment = False
        for raw in (FRONTEND / "js" / name).read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if in_block_comment:
                if "*/" in line:
                    in_block_comment = False
                    line = line.split("*/", 1)[1].strip()
                    if not line:
                        continue
                else:
                    continue
            if not line or line.startswith("//"):
                continue
            if line.startswith("/*"):
                if "*/" not in line:
                    in_block_comment = True
                    continue
                line = line.split("*/", 1)[1].strip()
                if not line:
                    continue
            first_statement = line
            break
        assert first_statement == '"use strict";', (
            f"{name} must start with \"use strict\"; found {first_statement!r}")


def test_every_script_the_page_loads_is_precached():
    """The reverse of the check above, and the one that was missing.

    `test_every_asset_the_worker_precaches_actually_exists` catches a stale
    entry in SHELL_ASSETS. It cannot catch a NEW script added to index.html and
    forgotten in sw.js - which happened with help.js: online it worked
    perfectly, and offline the file simply was not there.

    An offline-first app whose offline mode is missing a script is the kind of
    defect nobody finds in a demo, because demos have network.
    """
    page = (FRONTEND / "index.html").read_text(encoding="utf-8")
    worker = (FRONTEND / "sw.js").read_text(encoding="utf-8")

    listed = re.search(r"const SHELL_ASSETS = \[(.*?)\];", worker, re.S)
    assert listed, "SHELL_ASSETS list not found in sw.js"
    precached = set(re.findall(r'"([^"]+)"', listed.group(1)))

    referenced = set(re.findall(r'<script[^>]+src="([^"]+)"', page))
    referenced |= set(re.findall(r'<link[^>]+rel="stylesheet"[^>]+href="([^"]+)"', page))
    # Only local assets; a third-party URL is covered by its own test.
    referenced = {u for u in referenced if u.startswith("/")}
    assert referenced, "no local scripts or stylesheets found in index.html"

    missing = sorted(referenced - precached)
    assert not missing, (
        "index.html loads these but sw.js does not precache them, so they are "
        f"unavailable offline: {missing}"
    )


def test_the_worker_version_changes_when_the_asset_list_does():
    """A new asset needs a new cache name, or clients keep serving the old list.

    This cannot be checked automatically against history, so it asserts the
    weaker property that a version exists and is not the placeholder. The real
    discipline is in the comment: bump VERSION whenever SHELL_ASSETS changes.
    """
    worker = (FRONTEND / "sw.js").read_text(encoding="utf-8")
    version = re.search(r'const VERSION = "([^"]+)"', worker)
    assert version, "sw.js must declare a VERSION"
    assert version.group(1) not in ("", "v0", "TODO")
