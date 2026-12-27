# CopyScope

**Find the line that copied an array. Put a byte budget on it.**

CopyScope runs your Python script once and reports where supported conversions
share memory, copy data, change dtype or move between devices. Trace NumPy
pipelines and inspect transitions to and from pandas, PyArrow and PyTorch.
Analysis stays local. Open the HTML report directly, without a server or account.

## Install and try it

```sh
python -m pip install copyscope
copyscope doctor
copyscope demo
```

The demo prints `523776` on stdout. The report on stderr accounts for **12,288
logical destination bytes** in three calls. NumPy is the only required
dependency. The core is tested on CPython 3.11–3.14 across Windows, Linux
and macOS.

## Trace a script without editing it

Save this example as `copy_chain.py`, or substitute a trusted script of your own.

```python
import numpy as np

x = np.arange(1024, dtype=np.float32)
a = np.asarray(x)
b = np.copy(a)
c = np.asarray(b, dtype=np.float64)
print(int(c.sum()))
```

```sh
copyscope run --json report.json --html report.html copy_chain.py
```

| Line | Operation | Storage evidence | Logical bytes copied |
| --- | --- | --- | ---: |
| 4 | `np.asarray(x)` | Shares the original float32 buffer | 0 |
| 5 | `np.copy(a)` | Creates an independent float32 snapshot | 4,096 |
| 6 | `np.asarray(b, dtype=np.float64)` | Writes float64 values to separate storage | 8,192 |

Open `report.html` to sort by size, filter by operation or storage relationship,
and follow a result back to its source. Use `report.json` for automated checks.

For this read-only calculation, replace `b = np.copy(a)` with `b = a`. The
result stays the same and only the 8,192-byte cast remains. Keep the snapshot
if anything might change `a` before the cast. With the alias, a later write
through either name changes what the other one sees.

## Catch regressions

```sh
copyscope run --max-copied-bytes 12288 copy_chain.py
copyscope run --max-copied-bytes 12287 copy_chain.py
```

Equality is allowed. The second command intentionally exits with code 3 on
the original script. Pass `--strict` to fail on an empty trace or an observed
operation with incomplete evidence. Script errors take priority. Put all
CopyScope options before the filename and script arguments after it.
You can also use `python -m copyscope`.

## Use the Python API

```python
import numpy as np
import copyscope as cs

x = np.arange(1024, dtype=np.float32)
with cs.trace() as report:
    y = np.copy(x)
report.show()
assert report.copied_bytes == 4096
assert cs.overlap(x, y) == "separate"

with cs.trace(strict=True) as report:
    result = report.call(x.astype, np.float64)
assert report.cast_bytes == 8192
```

Use a budget in a pytest test to protect a specific path. Exceeding it raises
`cs.BudgetExceeded`. Strict mode raises `cs.CoverageError` on missing evidence.

```python
import numpy as np
import copyscope as cs


def test_reuse_float32_batch():
    batch = np.arange(1024, dtype=np.float32)
    with cs.budget(max_copied_bytes=0, strict=True):
        result = np.asarray(batch, dtype=np.float32)
    assert cs.overlap(batch, result) == "shared"
```

## Supported conversions

| Library | Automatic during a trace | Examples of explicit calls |
| --- | --- | --- |
| NumPy | `array`, `asarray`, `copy`, `reshape`, `transpose` | `report.call(x.astype, np.float64)`, `report.call(x.__getitem__, index)` |
| pandas | Supported objects passed to NumPy hooks | `report.call(frame.to_numpy, copy=False)` for a DataFrame or Series |
| PyArrow | Supported objects passed to NumPy hooks | `report.call(pa.array, x)`, `report.call(array.to_numpy, zero_copy_only=False)` |
| PyTorch | `tensor`, `as_tensor`, `from_numpy` | `report.call(t.to, "cuda")`, `report.call(t.cpu)`, `report.call(t.numpy)`, `clone`, `detach`, `contiguous` |

Existing optional installations are detected when used. In a new environment,
install `python -m pip install "copyscope[pandas,arrow]"` for both data
adapters. A `torch` extra is also available. For a particular CPU or CUDA
build, follow the [PyTorch installation guide](https://pytorch.org/get-started/locally/).
Keep an existing compatible Torch installation.

## How to read the numbers

- Totals count confirmed logical destination bytes once per conversion.
  Cast and transfer subtotals can overlap. Fresh allocations such as
  `np.arange` are excluded. Peak RAM, physical bus traffic and savings
  cannot be inferred from these totals.
- `cs.overlap(left, right)` compares live storage. It returns `shared`,
  `partial`, `separate` or `unknown`. A pair alone cannot show what
  operation produced either object.
- Unknown sizes are excluded from totals. An empty trace means no operations
  were observed. Earlier aliases, native methods, other threads and
  subprocesses can escape automatic hooks. Use `report.call` on a supported
  function or bound method directly. Strict mode cannot detect invisible work.
- Use ordinary eager execution. The adapters focus on NumPy arrays, pandas
  blocks, numeric Arrow buffers and dense strided CPU or CUDA tensors.

## From the source distribution

Run `python -m pip install .` in the unpacked source directory for a local
installation. The archive includes runnable scripts in `examples/`, the
command and Python references in `docs/cli.md` and `docs/api.md`, the JSON
schema in `docs/report.schema.json`, plus measurement rules, compatibility
notes and benchmarks in `docs/`.

CopyScope is distributed under the MIT license.
