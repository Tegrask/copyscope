# Profiling cost

Run `python scripts/benchmark.py` in the installed environment. These are
synthetic measurements from Windows 11 build 26300, Intel64 Family 6 Model
165, CPython 3.14.0, NumPy 2.5.5. Timing includes entering and leaving the
trace. The same input is reused in each run. Each mode gets two warm-ups and
nine timed repetitions with garbage collection between them. The last column
comes from a separate tracemalloc run including the original input. It measures
tracked allocations and can miss native memory. It is independent of the
logical byte count. No reports are rendered in the loop.

| Workload | Trace | Median ms | Range ms | Sample SD ms | Peak KiB |
| --- | --- | ---: | ---: | ---: | ---: |
| 2000 copies, 16 float32 | off | 2.401 | 1.607–2.695 | 0.352 | 0.87 |
| same | on | 102.895 | 91.374–113.568 | 7.066 | 1475.80 |
| 32 copies, 1048576 float32 | off | 46.147 | 40.371–63.751 | 8.177 | 8192.60 |
| same | on | 50.545 | 47.099–54.408 | 2.374 | 8234.61 |
| 1000 copies and casts, 1024 float32 to float64 | off | 5.037 | 3.720–7.520 | 1.012 | 16.69 |
| same | on | 117.712 | 114.026–132.333 | 5.753 | 1710.62 |

Removing redundant root lookups, reusing repeated basenames and fast paths for
contiguous arrays reduced the small-copy median from 140.724 to 102.895 ms
on this machine. The paired median dropped from 140.606 to 117.712 ms.
The additional tracked peaks are roughly 1475, 42 and 1694 KiB.
Tiny operations still incur substantial Python overhead. Profile a bounded
region. Metadata grows with event count. A weak-reference assertion checks
that keeping the report does not keep the original array alive. Background
load and allocation reuse can affect these timings.
