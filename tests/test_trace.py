import asyncio
import gc
import operator
import sys
import weakref
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st

import copyscope as cs


@given(st.integers(1, 2048), st.sampled_from(["int16", "float32", "uint8"]))
def test_chain(n, dtype):
    values = np.random.default_rng(n).integers(0, 100, n).astype(dtype)
    with cs.trace() as r:
        view = np.asarray(values)
        line = sys._getframe().f_lineno + 1
        snapshot = np.copy(view)
        output = np.asarray(snapshot, dtype="float64")
    assert np.shares_memory(view, values) and not np.shares_memory(view, snapshot)
    np.testing.assert_array_equal(output, values)
    a, b, c = r.events
    assert b.line == line and b.file == "test_trace.py"
    assert [a.operation, b.operation, c.operation] == ["view", "copy", "cast"]
    assert c.parent == b.id and b.parent == a.id
    assert r.copied_bytes == snapshot.nbytes + output.nbytes
    assert r.cast_bytes == output.nbytes and not r.gaps


def test_native():
    x = np.arange(12).reshape(3, 4)
    with cs.trace() as r:
        y = r.call(x.transpose)
        r.call(np.reshape, y, (12,))
        r.call(operator.getitem, x, ([1, 0],))
        r.call(x.__getitem__, slice(None, None, -1))
        r.call(x.astype, x.dtype, copy=False)
        r.call(np.add, x, 1)
        r.call(np.ndarray.astype, x, "int16")
        np.array(object=x)
    assert [e.operation for e in r.events] == [
        "view",
        "copy",
        "copy",
        "view",
        "view",
        "computation",
        "cast",
        "copy",
    ]
    assert r.events[3].target.offset == x.strides[0] * 2
    assert r.copied_bytes == x.nbytes * 2 + x[:2].nbytes + x.size * 2


def test_cleanup_and_alias():
    alias = np.copy
    x = np.arange(8)
    with pytest.raises(KeyboardInterrupt), cs.trace() as outer:
        with cs.trace() as inner:
            alias(x)
            inner.call(alias, x)
            inner.call(np.copy, x)
            np.copy(x)
        np.copy(x)
        raise KeyboardInterrupt
    assert alias is np.copy
    assert len(outer.events) == 4 and len(inner.events) == 3
    with pytest.raises(RuntimeError):
        inner.call(alias, x)
    with cs.trace() as report:
        y = np.copy(x)
        refs = weakref.ref(x), weakref.ref(y)
    del x, y
    gc.collect()
    assert report.events and all(ref() is None for ref in refs)


def test_unknown():
    class Trap:
        def __array__(self):
            raise AssertionError

    with cs.trace() as r:
        r.call(lambda value: value, Trap())
        np.asarray([1, 2])
        np.copy(np.empty(0))
    assert r.copied_bytes == 0 and r.gaps
    assert r.events[0].copied_bytes is None
    assert r.events[-1].copied_bytes == 0


def test_parallel():
    def worker(n):
        with cs.trace() as r:
            np.copy(np.zeros(n, dtype="u1"))
        return r.copied_bytes

    async def task(n):
        with cs.trace() as r:
            await asyncio.sleep(0)
            np.copy(np.zeros(n, dtype="u1"))
        return r.copied_bytes

    async def tasks():
        return await asyncio.gather(task(7), task(11))

    with ThreadPoolExecutor(4) as pool:
        assert list(pool.map(worker, range(1, 20))) == list(range(1, 20))
    assert asyncio.run(tasks()) == [7, 11]


def test_original_error():
    with cs.trace() as r, pytest.raises(ValueError):
        np.asarray(["wrong"], dtype=float)
    assert not r.events
