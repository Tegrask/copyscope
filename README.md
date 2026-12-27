# CopyScope

Trace, understand and eliminate hidden memory copies across Python data and machine learning pipelines.

CopyScope runs a Python file once and points to conversions by file and line.
It compares live buffer ranges, records evidence and lets you put a byte
budget around a regression. Everything runs locally. No account or server.

## Try the local 0.1.0 candidate

Use standard CPython 3.11–3.14 in a virtual environment. From this checkout
install the local project. For a reviewed build substitute its exact local
wheel path for the dot.

```sh
python -m pip install .
copyscope --help
copyscope --version
copyscope doctor
copyscope demo
copyscope run examples/copy_chain.py
copyscope run --json report.json --html report.html examples/copy_chain.py
python -m copyscope run examples/copy_chain.py
```

The example prints **523776** on stdout. Diagnostics go to stderr. Open
report.html directly to filter by operation or storage and follow source links.

| Location | Call | Evidence | Confirmed destination bytes |
| --- | --- | --- | ---: |
| copy_chain.py line 4 | np.asarray(x) | shared float32 view | 0 |
| line 5 | np.copy(a) | separate float32 snapshot | 4096 |
| line 6 | np.asarray(b, dtype=np.float64) | separate cast | 8192 |

The total is **12288 logical destination bytes**. It excludes the original
arange allocation. It does not measure peak RAM, physical bus traffic or
savings. Unknown events are excluded and reported separately. An empty trace
means no observed operations. Invisible calls may still have copied data.

```sh
copyscope run --max-copied-bytes 12288 examples/copy_chain.py
copyscope run --max-copied-bytes 12287 examples/copy_chain.py
copyscope run examples/optimized.py
```

The second command intentionally exits 3. In this read-only pipeline,
changing `b = np.copy(a)` to `b = a` preserves the result and leaves 8192
cast bytes. If another consumer modifies a before the cast, the two programs
can disagree. Run the [mutation test](tests/test_cli.py) before applying
similar changes.

## In Python

```python
import numpy as np
import copyscope as cs

x = np.arange(1024, dtype=np.float32)
with cs.trace() as report:
    y = np.copy(x)
report.show()
assert report.copied_bytes == 4096
assert cs.overlap(x, y) == "separate"

with cs.budget(max_copied_bytes=0):
    z = np.asarray(x)

with cs.trace(strict=True) as report:
    result = report.call(x.astype, np.float64)
assert report.cast_bytes == 8192
```

Use [the standalone pytest guard](examples/test_budget.py) in a project.
An overlap result alone cannot show whether a copy occurred.

## Integrations

NumPy is the only required dependency. Existing optional packages are used
when encountered. For new environments, install local extras with
`python -m pip install ".[pandas,arrow]"`. Select a compatible CPU or CUDA
build from the [PyTorch installer](https://pytorch.org/get-started/locally/).
The torch extra is opt-in. Avoid asking pip to resolve a new Torch build in
an environment with a working installation.

| Backend | Automatic in run and trace | Explicit report.call |
| --- | --- | --- |
| NumPy | array, asarray, copy, reshape, transpose | same plus bound astype, reshape, transpose, copy, __getitem__, operator.getitem, np.add and np.multiply |
| pandas | NumPy calls on supported objects | Series.to_numpy, DataFrame.to_numpy |
| PyArrow | NumPy calls on supported objects | pa.array, numeric Array and ChunkedArray to_numpy |
| PyTorch | tensor, as_tensor, from_numpy | same plus Tensor.numpy, clone, detach, contiguous, to, cpu, cuda |

Use ordinary eager execution. Aliases bound before tracing, native syntax
and subprocesses can escape automatic hooks. A strict budget catches known
gaps. It cannot certify unobserved work. Review [the measurement rules](docs/measurement.md)
and [backend limits](docs/adapters.md) before treating totals as a regression signal.

## Guides

- [Command reference](docs/cli.md) and [Python API](docs/api.md)
- [Examples with expected results](examples/README.md) and [troubleshooting](docs/compatibility.md)
- [JSON schema](docs/report.schema.json) and [benchmark protocol](docs/benchmarks.md)
- [Contributor checks](AGENTS.md), [changelog](CHANGELOG.md) and [license](LICENSE)
- [Artifact verification](docs/packaging.md) and [future release checklist](docs/release.md)

This candidate is intended for local installation. The public-index command
`python -m pip install copyscope` is reserved for after a verified release.
