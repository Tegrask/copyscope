import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

import copyscope as cs

EXAMPLES = Path(__file__).parents[1] / "examples"


def invoke(*args, cwd=None):
    return subprocess.run(
        [sys.executable, "-m", "copyscope", *args], capture_output=True, text=True, cwd=cwd
    )


@pytest.mark.parametrize(
    "filename,limit,status,total",
    [
        ("copy_chain.py", 12288, 0, 12288),
        ("copy_chain.py", 12287, 3, 12288),
        ("copy_chain.py", 13000, 0, 12288),
        ("optimized.py", 8192, 0, 8192),
    ],
)
def test_run(tmp_path, filename, limit, status, total):
    result = invoke(
        "run",
        "--json",
        "out.json",
        "--html",
        "out.html",
        "--max-copied-bytes",
        str(limit),
        EXAMPLES / filename,
        cwd=tmp_path,
    )
    assert result.returncode == status, result.stderr
    assert result.stdout == "523776\n" and str(total) in result.stderr
    data = json.loads((tmp_path / "out.json").read_text())
    assert data["copied_bytes"] == total and data["cast_bytes"] == 8192
    assert str(total) in (tmp_path / "out.html").read_text(encoding="utf-8")
    if total == 12288:
        assert [e["line"] for e in data["events"]] == [4, 5, 6]
        assert [e["copied_bytes"] for e in data["events"]] == [0, 4096, 8192]


def test_mutation():
    x = np.arange(1024, dtype=np.float32)
    with cs.trace() as r:
        view = np.asarray(x)
        snapshot = np.copy(view)
        converted = np.asarray(snapshot, dtype=np.float64)
    assert r.copied_bytes == 12288 and converted.sum() == 523776
    assert snapshot.dtype == view.dtype and snapshot.shape == view.shape
    np.testing.assert_array_equal(view, snapshot)
    x[0] = -9
    assert snapshot[0] == 0 and view[0] == -9


@pytest.mark.parametrize(
    "ending,status",
    [
        ("raise SystemExit(7)", 7),
        ("raise RuntimeError('oops')", 1),
        ("raise SystemExit(0)", 0),
        ("", 0),
    ],
)
def test_parity(tmp_path, ending, status):
    folder = tmp_path / "ä folder"
    folder.mkdir()
    target = folder / "test λ.py"
    (folder / "local_data.py").write_text("value=123")
    target.write_text(
        """import sys, os, numpy as np, local_data
print(sys.argv,os.getcwd(),local_data.value)
with open("counter","a") as f: f.write("x")
x=np.arange(7)
y=np.copy(x)
x[1]=99
print(y[1],x[1])
"""
        + ending
    )
    args = [target, "--json", "sp ace"]
    original = subprocess.run(
        [sys.executable, *args], text=True, capture_output=True, cwd=tmp_path
    )
    result = invoke("run", *args, cwd=tmp_path)
    assert (
        result.stdout == original.stdout and result.returncode == original.returncode == status
    )
    assert (tmp_path / "counter").read_text() == "xx"
    if status:
        assert (
            invoke("run", "--max-copied-bytes", "0", *args, cwd=tmp_path).returncode == status
        )


def test_errors(tmp_path):
    p = tmp_path / "noop.py"
    p.write_text("print('done')")
    r = invoke("run", "--strict", p)
    assert r.returncode == 4 and "No operations" in r.stderr
    for bad in ["-1", "bad"]:
        assert invoke("run", "--max-copied-bytes", bad, p).returncode == 2
    assert invoke("run", "--html", tmp_path, p).returncode == 2
    assert invoke("demo").returncode == 0
    assert invoke("--help").returncode == 0


def test_doctor_and_conflicts(tmp_path):
    d = invoke("doctor")
    assert d.returncode == 0 and "numpy" in d.stdout and "OK" in d.stdout
    script = tmp_path / "protected.py"
    script.write_text("pass")
    assert invoke("run", "--json", script, script).returncode == 2
    assert script.read_text() == "pass"
