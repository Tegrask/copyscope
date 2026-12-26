import numpy as np

import copyscope as cs


def normalize(data):
    return np.asarray(data, dtype=np.float32)


def test_normalized_batch_is_reused():
    batch = np.arange(1024, dtype=np.float32)
    with cs.budget(max_copied_bytes=0, strict=True):
        result = normalize(batch)
    assert cs.overlap(batch, result) == "shared"
    np.testing.assert_array_equal(batch, result)
