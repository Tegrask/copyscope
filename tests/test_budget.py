import numpy as np
import pytest

import copyscope as cs


@pytest.mark.parametrize("limit", [8, 9, None])
def test_pass(limit):
    with cs.budget(max_copied_bytes=limit, strict=True) as r:
        np.copy(np.arange(8, dtype="u1"))
    assert r.copied_bytes == 8
    with cs.budget(max_copied_bytes=0):
        np.asarray(np.arange(1))


@pytest.mark.parametrize("limit", [-1, False, "1", 0.5])
def test_invalid(limit):
    with pytest.raises(ValueError), cs.budget(max_copied_bytes=limit):
        pytest.fail("invalid")


def test_fail():
    with pytest.raises(cs.BudgetExceeded), cs.budget(max_copied_bytes=7):
        np.copy(np.zeros(1))
    with pytest.raises(cs.CoverageError), cs.budget(strict=True):
        np.arange(2)
    with pytest.raises(cs.CoverageError), cs.trace(strict=True):
        np.asarray([])
    with pytest.raises(KeyError), cs.budget(max_copied_bytes=0, strict=True):
        np.copy(np.zeros(1))
        raise KeyError
