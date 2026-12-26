import numpy as np
import pyarrow as pa

import copyscope as cs

values = np.arange(8, dtype=np.int32)
with cs.trace() as report:
    arr = report.call(pa.array, values)
    view = report.call(arr.slice(2).to_numpy, zero_copy_only=True)
    data = report.call(pa.chunked_array([arr, arr]).to_numpy, zero_copy_only=False)
assert np.shares_memory(view, values) and data.size == 16
assert report.copied_bytes == 64
report.show()
