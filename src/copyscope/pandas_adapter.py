"""pandas 2/3 BlockManager adapter. Never call to_numpy for inspection."""

from typing import Any

import numpy as np

from .storage import Layout, numpy_span


def inspect_pandas(obj: Any) -> Layout | None:
    import pandas as pd

    if type(obj) not in (pd.Series, pd.DataFrame):
        return None
    blocks = obj._mgr.blocks
    if len(blocks) > 64:
        return None
    spans = []
    dtypes = set()
    masked = False
    for block in blocks:
        values = block.values
        if type(values) in (
            pd.arrays.IntegerArray,
            pd.arrays.FloatingArray,
            pd.arrays.BooleanArray,
        ):
            masked = True
            spans.append(numpy_span(values._mask))
            values = values._data
        if type(values) is not np.ndarray:
            return None
        spans.append(numpy_span(values))
        dtypes.add(values.dtype.name)
    dtype = dtypes.pop() if len(dtypes) == 1 else "mixed"
    return Layout("pandas", dtype, obj.shape, "cpu", tuple(spans), None, auxiliary=masked)
