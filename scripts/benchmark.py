"""Run only on synthetic data. Time and tracemalloc are separate experiments."""

import gc
import platform
import statistics
import time
import tracemalloc
import weakref
from contextlib import nullcontext

import numpy as np

import copyscope as cs


def run(size, count, kind, trace):
    data = np.arange(size, dtype=np.float32)
    ref = weakref.ref(data)
    start = time.perf_counter_ns()
    with cs.trace() if trace else nullcontext() as report:
        for _ in range(count):
            if kind == "pair":
                tmp = np.copy(data)
                np.asarray(tmp, dtype=np.float64)
            else:
                np.copy(data)
    elapsed = (time.perf_counter_ns() - start) / 1e6
    del data
    assert ref() is None
    if report:
        assert report.copied_bytes == size * count * (12 if kind == "pair" else 4)
    return elapsed


def main():
    print(platform.platform(), platform.processor(), platform.python_version(), np.__version__)
    print("case traced median_ms min_ms max_ms stdev_ms traced_peak_KiB")
    for size, count, kind in [
        (16, 2000, "small"),
        (1048576, 32, "large"),
        (1024, 1000, "pair"),
    ]:
        for active in (False, True):
            for _ in range(2):
                run(size, count, kind, active)
            samples = []
            for _ in range(9):
                gc.collect()
                samples.append(run(size, count, kind, active))
            gc.collect()
            tracemalloc.start()
            run(size, count, kind, active)
            peak = tracemalloc.get_traced_memory()[1] / 1024
            tracemalloc.stop()
            print(
                kind,
                active,
                *[
                    round(x, 3)
                    for x in (
                        statistics.median(samples),
                        min(samples),
                        max(samples),
                        statistics.stdev(samples),
                        peak,
                    )
                ],
            )


if __name__ == "__main__":
    main()
