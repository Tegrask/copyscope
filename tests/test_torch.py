import subprocess
import sys

import numpy as np
import pytest

import copyscope as cs

torch = pytest.importorskip("torch")


def test_late_import():
    subprocess.run(
        [
            sys.executable,
            "-c",
            """import copyscope as cs, numpy as np, sys
assert 'torch' not in sys.modules
with cs.trace() as r:
    import torch
    x=torch.tensor(np.arange(6))
assert len(r.events)==1 and r.copied_bytes==48, r.events[:3]
assert not hasattr(torch.tensor,'__wrapped__')
""",
        ],
        check=True,
    )


def test_constructors():
    a = np.arange(12, dtype="f4")
    alias = torch.from_numpy
    with cs.trace() as r:
        view = torch.from_numpy(a)
        other = torch.as_tensor(a)
        snap = torch.tensor(a)
        cast = torch.as_tensor(a, dtype=torch.float64)
        r.call(alias, a)
        with pytest.raises(ValueError):
            torch.from_numpy(a[::-1])
    assert [e.operation for e in r.events] == ["view", "view", "copy", "cast", "view"]
    assert r.copied_bytes == a.nbytes + cast.numel() * cast.element_size()
    assert r.events[2].advice and not r.events[3].advice
    assert np.shares_memory(a, view.numpy()) and not np.shares_memory(a, snap.numpy())
    assert torch.equal(view, snap) and view.dtype == snap.dtype and view.device == snap.device
    a[1] = -5
    assert view[1] == other[1] == -5 and snap[1] == 1


def test_native():
    x = torch.arange(16, dtype=torch.float32, requires_grad=True)[1::2]
    with cs.trace() as r:
        with pytest.raises(RuntimeError):
            r.call(x.numpy)
        y = r.call(x.detach)
        a = r.call(y.numpy)
        clone = r.call(x.clone)
        z = r.call(y.contiguous)
        r.call(z.contiguous)
        r.call(x.to, x.dtype)
        r.call(x.to, torch.float64)
    assert r.events[0].source.offset == 4 and r.events[1].source.strides == (8,)
    assert r.events[0].source.grad and not r.events[0].target.grad
    assert clone.requires_grad and not y.requires_grad and np.shares_memory(a, y.numpy())
    assert [e.operation for e in r.events] == [
        "view",
        "view",
        "copy",
        "copy",
        "view",
        "view",
        "cast",
    ]
    assert r.copied_bytes == 128
    assert cs.overlap(x, y) == "shared" and cs.overlap(y, z) == "separate"


def test_restrict_advice():
    a = np.arange(4, dtype=np.float32)
    a.flags.writeable = False
    with cs.trace() as r:
        torch.tensor(a)
        torch.tensor(a, requires_grad=True)
    assert all(not e.advice for e in r.events) and not a.flags.writeable


@pytest.mark.gpu
@pytest.mark.skipif(not torch.cuda.is_available(), reason="CUDA runtime and GPU required")
def test_transfer():
    x = torch.arange(1024, dtype=torch.float32)
    with cs.trace() as r:
        gpu = r.call(x.to, "cuda")
        same = r.call(gpu.to, "cuda")
        cpu = r.call(same.cpu)
        again = r.call(cpu.to, "cuda", dtype=torch.float64)
    assert torch.equal(x, cpu) and again.is_cuda
    assert r.transfer_bytes == r.copied_bytes == 16384 and r.cast_bytes == 8192
    assert r.events[3].parent == 3 and "round trip" in r.events[3].advice
    assert r.events[0].storage == "separate"


def test_unsupported():
    assert cs.overlap(torch.empty(1, device="meta"), np.arange(4)) == "unknown"
    data = np.arange(32768, dtype=np.float32)
    assert cs.overlap(torch.from_numpy(data[::2]), data[1::2]) == "unknown"
