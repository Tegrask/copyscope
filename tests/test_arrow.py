import numpy as np
import pytest

import copyscope as cs

pa = pytest.importorskip("pyarrow")


def test_primitive():
    x = np.arange(12, dtype="i4")
    with cs.trace() as r:
        arr = r.call(pa.array, x)
        part = arr.slice(3, 5)
        view = r.call(part.to_numpy, zero_copy_only=True)
        other = r.call(pa.array, x[::2])
        cast = r.call(pa.array, x, type=pa.float64())
    assert np.shares_memory(view, x) and not view.flags.writeable
    assert arr.buffers()[1].address == x.ctypes.data
    assert r.events[1].source.offset == 12
    assert not np.shares_memory(other.to_numpy(), x)
    assert r.copied_bytes == other.nbytes + cast.nbytes and r.cast_bytes == cast.nbytes
    assert [e.storage for e in r.events] == ["shared", "shared", "separate", "separate"]


def test_bitmap_chunks():
    x = np.arange(10, dtype=np.int32)
    with cs.trace() as r:
        a = r.call(pa.array, x, mask=x == 2)
        with pytest.raises(pa.ArrowInvalid):
            r.call(a.to_numpy, zero_copy_only=True)
        y = r.call(a.to_numpy, zero_copy_only=False)
        chunks = pa.chunked_array([a.slice(1, 3), a.slice(4, 4)])
        z = r.call(chunks.to_numpy, zero_copy_only=False)
    assert np.isnan(y[2]) and np.isnan(z[1])
    assert r.events[0].storage == "partial" and r.events[0].copied_bytes is None
    assert r.copied_bytes == y.nbytes + z.nbytes
    assert cs.overlap(x, chunks) == "partial"
    assert cs.overlap(x, pa.array(["a"])) == "unknown"


def test_unsupported():
    a = np.arange(5)
    assert cs.overlap(pa.scalar(1), a) == "unknown"
    assert cs.overlap(pa.chunked_array([pa.array(a)] * 65), a) == "unknown"
    assert cs.overlap(pa.chunked_array([], type=pa.int64()), a) == "unknown"
