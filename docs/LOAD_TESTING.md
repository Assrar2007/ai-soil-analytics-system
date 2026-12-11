# Load and stress testing

Measured 10 December 2026 with `tools/load_test.py` against the application
running locally on PostgreSQL. Reproduce with:

```bash
python run.py                                    # one terminal
python tools/load_test.py --email you@example.com --password YourPass1
```

## What this does and does not tell you

It measures one process on one machine over loopback: no reverse proxy, no
network latency, no TLS, a 2-core development box. **It is not a capacity
plan**, and the absolute numbers will differ on other hardware. What it is good
for is comparing endpoints against each other, and measuring the effect of a
configuration change on the same machine.

Percentiles are reported rather than averages. A mean hides the slow requests,
and the slow requests are the ones a farmer on a weak connection actually meets.

## Service time — one request at a time

40 requests per endpoint, concurrency 1. With no queueing, latency here is the
real cost of serving one request.

| Endpoint | req/s | p50 | p95 | max | errors |
|---|---|---|---|---|---|
| Health check | 52.4 | 16 ms | 27 ms | 57 ms | 0 |
| Dashboard summary | 35.4 | 26 ms | 35 ms | 83 ms | 0 |
| Soil test list | 41.1 | 22 ms | 36 ms | 63 ms | 0 |
| Trends (all tests) | 49.5 | 18 ms | 22 ms | 56 ms | 0 |
| Crop advisory | 15.9 | 42 ms | 125 ms | 134 ms | 0 |
| **Full analysis (model + SHAP)** | **7.7** | **126 ms** | **151 ms** | **161 ms** | 0 |

The analysis endpoint costs roughly **eight times** a plain database read. That
is expected: it runs the gradient-boosting model, computes SHAP contributions,
scores soil health, evaluates fusion, and reads the soil test, its farm and its
images. 126 ms for that is reasonable, and no single stage dominates — the model
and SHAP together account for about 17 ms of it.

## Under concurrent load

200 requests per endpoint, 20 concurrent.

| Endpoint | 1 worker | 2 workers | Change |
|---|---|---|---|
| Health check | 88.1 req/s | 89.2 req/s | — |
| Dashboard summary | 60.3 req/s | 58.9 req/s | — |
| Soil test list | 69.4 req/s | 66.4 req/s | — |
| Trends (all tests) | 83.3 req/s | 80.5 req/s | — |
| Crop advisory | 13.3 req/s | 21.8 req/s | **1.6×** |
| Full analysis | 8.4 req/s | 15.9 req/s | **1.9×** |

p95 latency for full analysis fell from **8,383 ms to 4,479 ms**. No errors at
any point, on either configuration.

## What the numbers mean

**The limit is worker count, not the code.** At concurrency 20 against a single
worker, full analysis showed a p95 of 8.4 seconds — but its true service time is
126 ms. The difference is queueing: 20 requests arriving at one worker that can
serve about 8 per second will wait. Adding a second worker nearly doubled
throughput and halved p95, which is what a queueing bottleneck looks like.

The cheap endpoints did not improve, because at roughly 85 req/s they are
bounded by the two available cores and the client, not by the server's work.

**There was no bottleneck to fix in application code.** Profiling each stage of
the analysis endpoint showed the model, SHAP, fusion, crop ranking and
fertiliser calculation together taking under 20 ms; the remainder is database
access and response serialisation. The SHAP explainer is already built once and
cached rather than per request.

## What this changes

- `docs/DEPLOYMENT.md` recommends running with `--workers 2` as a starting
  point. These measurements are where that recommendation comes from.
- Each worker loads its own copy of the models, so worker count should be raised
  against available memory, not core count alone. With a trained CNN in place
  that cost would be far higher than it is today.
- If the analysis endpoint ever needs to serve many concurrent users, the
  options in order of cost are: more workers, then caching analysis results per
  soil test (they only change when the soil test is edited), then moving SHAP
  computation out of the request path.

## Not tested

- Behaviour behind a reverse proxy, with TLS, or across a real network
- Sustained load over hours, or memory growth under it
- Concurrent **writes** — these runs are read-only apart from the login
- Image upload under load, which is the most expensive write path
- Any machine other than the development box described above
