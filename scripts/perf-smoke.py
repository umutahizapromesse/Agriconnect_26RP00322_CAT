#!/usr/bin/env python3
"""Small standard-library latency sample for the local health endpoint."""

import statistics
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen


URL = "http://127.0.0.1:8080/health"
REQUESTS = 40
CONCURRENCY = 8


def sample(_: int) -> float:
    started = time.perf_counter()
    with urlopen(URL, timeout=5) as response:
        if response.status != 200:
            raise RuntimeError(f"health request returned HTTP {response.status}")
        response.read()
    return (time.perf_counter() - started) * 1000


with ThreadPoolExecutor(max_workers=CONCURRENCY) as executor:
    timings = list(executor.map(sample, range(REQUESTS)))

ordered = sorted(timings)
p95_index = min(len(ordered) - 1, int(0.95 * len(ordered)))
print(f"requests={len(timings)} concurrency={CONCURRENCY} successful={len(timings)}")
print(
    "latency_ms "
    f"min={min(timings):.2f} "
    f"mean={statistics.mean(timings):.2f} "
    f"p50={statistics.median(timings):.2f} "
    f"p95={ordered[p95_index]:.2f} "
    f"max={max(timings):.2f}"
)
