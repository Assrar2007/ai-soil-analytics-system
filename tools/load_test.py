"""Load and stress test for the Soil Analytics API.

Measures throughput and latency under concurrent load against a running
instance. Reports percentiles rather than averages: a mean hides the slow
requests, and the slow requests are what a farmer on a weak connection meets.

    python tools/load_test.py --email you@example.com --password YourPass1

Honest scope: this measures ONE process on ONE machine over loopback. It says
nothing about behaviour behind a proxy, across a network, or with many workers.
Numbers from a laptop are not a capacity plan.
"""
from __future__ import annotations

import argparse
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor

try:
    import httpx
except ImportError:
    sys.exit("httpx is missing. Run: venv\\Scripts\\pip install httpx")


def percentile(values, pct):
    if not values:
        return float("nan")
    ordered = sorted(values)
    k = (len(ordered) - 1) * pct / 100
    lo, hi = int(k), min(int(k) + 1, len(ordered) - 1)
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (k - lo)


def hammer(base, path, headers, requests, concurrency):
    """Fire `requests` GETs at `path`, `concurrency` at a time."""
    latencies, errors = [], 0

    def one(_):
        nonlocal errors
        started = time.perf_counter()
        try:
            with httpx.Client(base_url=base, timeout=30) as c:
                r = c.get(path, headers=headers)
            elapsed = (time.perf_counter() - started) * 1000
            if r.status_code != 200:
                errors += 1
                return None
            return elapsed
        except Exception:
            errors += 1
            return None

    wall_start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        for result in pool.map(one, range(requests)):
            if result is not None:
                latencies.append(result)
    wall = time.perf_counter() - wall_start
    return latencies, errors, wall


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8000")
    ap.add_argument("--email", required=True)
    ap.add_argument("--password", required=True)
    ap.add_argument("--requests", type=int, default=200)
    ap.add_argument("--concurrency", type=int, default=20)
    args = ap.parse_args()

    base = args.url.rstrip("/")
    with httpx.Client(base_url=base, timeout=30) as c:
        login = c.post("/api/auth/login",
                       json={"email": args.email, "password": args.password})
        if login.status_code != 200:
            sys.exit(f"Login failed: {login.status_code} {login.text[:160]}")
        token = login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        tests = c.get("/api/soil-tests?limit=1", headers=headers).json()
        if not tests["items"]:
            sys.exit("No soil tests found. Run tools/seed_demo_data.py first.")
        test_id = tests["items"][0]["id"]

    # Endpoints chosen to span the cost range: a trivial health check, a plain
    # database read, and the analysis endpoint, which runs the model and SHAP.
    endpoints = [
        ("health check", "/api/health", {}),
        ("dashboard summary", "/api/dashboard/summary", headers),
        ("soil test list", "/api/soil-tests?limit=20", headers),
        ("trends (all)", "/api/trends", headers),
        ("full analysis (model + SHAP)", f"/api/soil-tests/{test_id}/analysis", headers),
        ("crop advisory", f"/api/soil-tests/{test_id}/advisory", headers),
    ]

    print(f"Target        {base}")
    print(f"Load          {args.requests} requests, {args.concurrency} concurrent\n")
    print(f"{'Endpoint':<32}{'req/s':>8}{'p50':>9}{'p95':>9}{'p99':>9}{'max':>9}{'err':>6}")
    print("-" * 82)

    worst = 0.0
    for name, path, hdr in endpoints:
        lat, errors, wall = hammer(base, path, hdr, args.requests, args.concurrency)
        if not lat:
            print(f"{name:<32}{'FAILED':>8}{'':>36}{errors:>6}")
            continue
        rps = len(lat) / wall
        p95 = percentile(lat, 95)
        worst = max(worst, p95)
        print(f"{name:<32}{rps:>8.1f}{percentile(lat,50):>8.0f}ms{p95:>8.0f}ms"
              f"{percentile(lat,99):>8.0f}ms{max(lat):>8.0f}ms{errors:>6}")

    print("-" * 82)
    print(f"\nMeasured on one process over loopback. Not a capacity plan: no proxy,")
    print(f"no network latency, single worker. Worst p95 across endpoints: {worst:.0f} ms.")


if __name__ == "__main__":
    main()
