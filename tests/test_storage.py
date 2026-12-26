import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st

from copyscope import overlap


@given(st.slices(64), st.slices(64))
def test_slice_sets(left, right):
    x = np.arange(64, dtype=np.int16)
    a, b = set(range(64)[left]), set(range(64)[right])
    expected = "separate" if not a & b else "shared" if a <= b or b <= a else "partial"
    assert overlap(x[left], x[right]) == expected


@pytest.mark.parametrize("dtype", [float, object])
def test_views(dtype):
    x = np.arange(24, dtype=dtype).reshape(4, 6)
    assert overlap(x, x.T) == "shared"
    assert overlap(x[:, ::2], x[:, 1::2]) == "separate"
    assert overlap(x[1:], x[:-1]) == "partial"
    assert overlap(x, np.broadcast_to(x[0], (10000, 6))) == "shared"
    assert overlap(x, x.copy()) == "separate"
    assert overlap(x, None) == "unknown"
    assert overlap(x[:0], x[:0]) == "separate"


def test_mapped(tmp_path):
    a = np.memmap(tmp_path / "source", mode="w+", shape=16)
    assert overlap(a, a[2:]) == "shared"
    assert overlap(a, a.copy()) == "separate"


def test_large():
    a = np.arange(100000)
    assert overlap(a[::2], a[1::2]) == "separate"
    assert overlap(a[::2], a[2::2]) == "partial"
    assert overlap(a, a[::-1]) == "shared"
