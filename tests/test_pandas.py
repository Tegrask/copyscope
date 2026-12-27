import numpy as np
import pytest

import copyscope as cs

pd = pytest.importorskip("pandas")


@pytest.mark.parametrize("frame", [True, False])
@pytest.mark.parametrize("copy", [True, False])
def test_export(copy, frame):
    a = np.arange(12)
    obj = pd.DataFrame(a.reshape(3, 4), copy=False) if frame else pd.Series(a, copy=False)
    with cs.trace() as r:
        out = r.call(obj.to_numpy, copy=copy)
    np.testing.assert_array_equal(out.ravel(), a)
    assert np.shares_memory(a, out) is not copy
    (event,) = r.events
    assert event.source.framework == "pandas"
    assert event.storage == ("separate" if copy else "shared")
    assert event.target.readonly == (not out.flags.writeable)
    assert r.copied_bytes == (out.nbytes if copy else 0)
    if not copy and int(pd.__version__.split(".")[0]) >= 3:
        assert not out.flags.writeable
    if copy:
        out.fill(-1)
        assert a[0] == 0


def test_mixed_nullable():
    mixed = pd.DataFrame({"first": [1, 2], "second": [1.5, 2.5]})
    nullable = pd.Series([1, None], dtype="Int64")
    with cs.trace() as r:
        a = r.call(mixed.to_numpy, copy=False)
        b = r.call(nullable.to_numpy, dtype=float, na_value=np.nan)
        c = r.call(nullable.to_numpy, copy=True, dtype=object)
    assert not np.shares_memory(mixed["first"].to_numpy(), a)
    assert np.isnan(b[1]) and c[1] is pd.NA
    assert r.events[0].operation == "cast"
    assert r.events[1].storage == "separate"
    assert r.copied_bytes == a.nbytes + b.nbytes + c.nbytes


def test_unsupported():
    assert cs.overlap(pd.Index([1, 2]), np.arange(2)) == "unknown"
    assert cs.overlap(pd.Series(["a", "b"], dtype="string"), np.arange(2)) == "unknown"
    many = pd.DataFrame({i: pd.Series([1], dtype="Int64") for i in range(65)})
    assert cs.overlap(many, np.arange(2)) == "unknown"
