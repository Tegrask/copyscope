import asyncio
import gc
import importlib
import sys
import weakref

import numpy as np
import pytest

import copyscope as cs


def test_native_byte_order_and_readonly():
    x = np.arange(4, dtype=np.int32)
    x.flags.writeable = False
    with cs.trace() as r:
        out = r.call(x.astype, x.dtype.newbyteorder())
        np.copy(x)
    assert r.cast_bytes == out.nbytes and r.events[0].source.dtype != r.events[0].target.dtype
    assert not x.flags.writeable and not any(e.advice for e in r.events)


def test_complex_limit(monkeypatch):
    x = np.arange(10000)

    def hard(*args, **kwargs):
        assert kwargs["max_work"] == 512
        raise np.exceptions.TooHardError

    monkeypatch.setattr(np, "shares_memory", hard)
    assert cs.overlap(x[::2], x[1::2]) == "unknown"


def test_failed_install(monkeypatch):
    module = importlib.import_module("copyscope.trace")
    original = module._patch
    before = np.copy

    def fail(owner, name):
        original(owner, name)
        if name == "copy":
            raise RuntimeError

    monkeypatch.setattr(module, "_patch", fail)
    with pytest.raises(RuntimeError), cs.trace():
        pytest.fail()
    assert np.copy is before and module._finder not in sys.meta_path


def test_no_retention_while_active():
    with cs.trace() as r:
        x = np.arange(10)
        y = np.copy(x)
        refs = weakref.ref(x), weakref.ref(y)
        del x, y
        gc.collect()
        assert all(ref() is None for ref in refs)
        assert not r._live


def test_escaped_hook_and_task():
    async def later():
        await asyncio.sleep(0)
        np.copy(np.ones(1))

    async def execute():
        with cs.trace() as r:
            escaped = np.copy
            task = asyncio.create_task(later())
        with cs.trace() as other:
            await task
        assert escaped(np.arange(3)).size == 3 and not r.events and not other.events

    asyncio.run(execute())


def test_failed_inspection(monkeypatch):
    module = importlib.import_module("copyscope.trace")

    def fail(*args):
        raise ValueError

    monkeypatch.setattr(module, "identify", fail)
    x = np.arange(4)
    with cs.trace() as r:
        y = np.copy(x)
    assert r.gaps == 1 and y is not x
    np.testing.assert_array_equal(x, y)


def test_structured_private():
    x = np.zeros(4, dtype=[("private_secret", "i4")])
    with cs.trace() as r:
        np.copy(x)
    assert "private_secret" not in str(r.to_dict())
    assert r.copied_bytes == 16


def test_object_slots():
    x = np.array([{"id": 2}], dtype=object)
    with cs.trace() as r:
        y = np.copy(x)
    assert r.copied_bytes == x.itemsize
    assert x[0] is y[0] and not r.events[0].advice


def test_explicit_report_invocation_and_foreign_patch():
    orig = np.copy

    def custom(x):
        return orig(x)

    try:
        with cs.trace() as r:
            x = np.arange(3)
            r.call(np.copy, x)
            np.copy = custom
        assert np.copy is custom and r.copied_bytes == x.nbytes
    finally:
        np.copy = orig


def test_untraced_thread():
    from concurrent.futures import ThreadPoolExecutor

    with cs.trace() as r, ThreadPoolExecutor(1) as pool:
        x = pool.submit(np.copy, np.arange(7)).result()
    assert x.size == 7 and not r.events
