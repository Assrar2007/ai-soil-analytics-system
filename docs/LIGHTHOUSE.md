# Lighthouse audit

Measured 11 December 2026. Raw reports are in `docs/lighthouse/` — open the
`.html` files in a browser to see every audit, or read the `.json` for the
machine-readable scores. Nothing in this file is typed by hand; every number
below is in those reports.

## Results against the project document's targets

| Target in the project document | Required | Measured | |
|---|---|---|---|
| Lighthouse PWA | ≥ 90 | **100** | PASS |
| Lighthouse Performance | ≥ 75 | **96** | PASS |

Two categories the document did not ask for, measured anyway:

| Category | Score |
|---|---|
| Accessibility | 98 |
| Best Practices | 96 |
| SEO | 90 |

## A complication worth raising before anyone else does

**The PWA category no longer exists in current Lighthouse.** It was removed in
Lighthouse v12 (2024); v13.8.0 offers only accessibility, best-practices,
performance, seo and agentic-browsing. A requirement written as "Lighthouse PWA
≥ 90" cannot be satisfied by running today's Lighthouse at all.

So two runs were made, and both reports are included:

| Run | Version | Purpose |
|---|---|---|
| `mobile.report.*` | 13.8.0 | Current scores, including Performance 96 |
| `pwa_lh11.report.*` | 11.7.1 | The PWA category as the document assumes it, scoring 100 |

Using an older version to measure a retired metric is a reasonable way to
answer the requirement as written, provided it is labelled — which is why it is
labelled here rather than quietly reported as "Lighthouse PWA: 100".

## Performance detail (Lighthouse 13.8.0, mobile emulation)

| Metric | Value |
|---|---|
| First Contentful Paint | 2.1 s |
| Largest Contentful Paint | 2.4 s |
| Speed Index | 2.1 s |
| Time to Interactive | 2.4 s |
| Total Blocking Time | **0 ms** |
| Cumulative Layout Shift | **0** |

Total Blocking Time of 0 ms and Cumulative Layout Shift of 0 are both a direct
consequence of the build having no framework: there is no hydration pass to
block the main thread, and no component mounting after first paint to shift the
layout underneath the reader.

## PWA detail (Lighthouse 11.7.1)

Every applicable audit passes:

| Audit | Result |
|---|---|
| Manifest and service worker meet installability requirements | PASS |
| Configured for a custom splash screen | PASS |
| Sets a theme color for the address bar | PASS |
| Content is sized correctly for the viewport | PASS |
| Has a viewport meta tag | PASS |
| Manifest has a maskable icon | PASS |

Three further audits report `n/a` — "works cross-browser", "transitions don't
block on the network" and "each page has a URL". Lighthouse has never scored
these automatically; they are manual checks. All three hold here and are
evidenced elsewhere: cross-browser by the Playwright suite passing on Chromium,
Firefox and WebKit, and per-page URLs by the hash router, which gives every
screen its own address.

## What was and was not measured

**Measured:** the landing and login page served by the application, under
Lighthouse's default mobile emulation (slow 4G throttling, 1.6× CPU slowdown),
against a local server.

**Not measured:**

- **Authenticated screens.** Lighthouse runs unauthenticated, so the dashboard,
  analysis and advisory screens were not audited. Those pages do more work than
  the login page, so their Performance score would be lower.
- **Real network conditions.** A local server has no DNS, TLS or latency cost.
  Lighthouse's throttling simulates slow 4G, but a real connection to a real
  host would be slower.
- **A real low-end Android device.** Emulation applies a fixed CPU multiplier;
  it does not reproduce a specific phone's thermal behaviour or camera latency.
  That gap is listed in the README's limitations and is still open.

## Reproducing this

With the application running on port 8000:

```bash
npx lighthouse http://127.0.0.1:8000/ \
  --output=json --output=html --output-path=docs/lighthouse/mobile \
  --chrome-flags="--headless=new"

npx lighthouse@11 http://127.0.0.1:8000/ \
  --only-categories=pwa,performance \
  --output=json --output=html --output-path=docs/lighthouse/pwa_lh11 \
  --chrome-flags="--headless=new"
```

Scores vary by a few points between runs on different hardware; the gap to the
targets here is wide enough that the conclusion does not depend on that.
