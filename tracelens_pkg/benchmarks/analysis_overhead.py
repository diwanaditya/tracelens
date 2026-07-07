"""Micro-benchmark: how much overhead does TraceLens add to exception handling?

Run with: python benchmarks/analysis_overhead.py

This is intentionally simple (stdlib `time`, no external benchmark
dependency) so it runs anywhere `tracelens` is installed, including in CI.
"""

from __future__ import annotations

import statistics
import time

from tracelens.core.engine import analyze_exception

ITERATIONS = 500


def _trigger() -> None:
    d: dict = {}
    d["missing_key"]


def bench_raw_exception_handling() -> float:
    start = time.perf_counter()
    for _ in range(ITERATIONS):
        try:
            _trigger()
        except KeyError:
            pass
    return time.perf_counter() - start


def bench_with_tracelens_analysis() -> float:
    start = time.perf_counter()
    for _ in range(ITERATIONS):
        try:
            _trigger()
        except KeyError as exc:
            analyze_exception(exc, capture_runtime=True)
    return time.perf_counter() - start


def main() -> None:
    baseline = bench_raw_exception_handling()
    with_analysis = bench_with_tracelens_analysis()

    per_call_overhead_ms = (with_analysis - baseline) / ITERATIONS * 1000

    print(f"Iterations:               {ITERATIONS}")
    print(f"Baseline (no analysis):   {baseline:.4f}s total")
    print(f"With TraceLens analysis:  {with_analysis:.4f}s total")
    print(f"Per-exception overhead:   {per_call_overhead_ms:.3f} ms")
    print()
    print("Note: this measures analysis cost only (post-exception, in the")
    print("`except` path) — it adds zero overhead to your program's normal,")
    print("non-exceptional code path, since no instrumentation runs until")
    print("an exception actually occurs.")


if __name__ == "__main__":
    main()
