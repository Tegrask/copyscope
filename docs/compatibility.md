# Compatibility and troubleshooting

Target ordinary CPython 3.11–3.14 on Windows, Linux and macOS. NumPy 1.26.4
is the floor on Python 3.11 and 3.12. Use a newer compatible wheel on 3.13
or 3.14. Windows checks used Python 3.11.14 with 1.26.4, and 3.12.12,
3.13.11 and 3.14.0 with NumPy 2.5.5. Verification of optional integrations
used pandas 3.1.2, PyArrow 27.0.0 and PyTorch 2.11.0 on Windows 3.14.
Optional dependency floors are resolver constraints. Other combinations are
unverified unless recorded by a passing run. Recheck after upgrades.

| Symptom | Action |
| --- | --- |
| No operations | Check aliases, threads, subprocesses and the operation table in the README. Use report.call on the native method. |
| Unknown or partial | Inspect storage, reason, null masks and chunks. Test overlap while both objects are live. Do not treat unknown bytes as avoided work. |
| Read-only view | Keep the snapshot if mutation is required. Do not flip the writable flag. |
| Reversed NumPy slice rejected by Torch | Keep a deliberate independent contiguous copy. Check shape, dtype and later mutations. |
| Autograd refuses numpy() | Decide whether detaching is semantically correct. A detached view can still share storage. |
| CPU-only Torch | The CUDA test skips. Install a matching build in a separate environment for GPU testing. |
| Missing dependency | Run copyscope doctor in the same environment. Check the Python executable and install only the needed extra. |
| Unexpected script status | Try the same argv with Python. Script failures take priority. Inspect stderr and writable report directories. |
| Slow short operations | Limit the trace to the suspected section. Every captured event retains metadata. |

No support claim is made for Python below 3.11, Python 3.15+, free-threaded
builds, non-CPython runtimes, Torch compilation, lazy arrays, remote execution,
custom import loaders, device backends beyond CPU and CUDA or transparent
coverage of Python syntax and library internals. Existing imported aliases,
native calls, callbacks within conversions, process boundaries and custom
dispatch may escape observation. Do not rely on hook identity or pickle
temporary wrappers. Do not run mutually interfering instrumentation.
