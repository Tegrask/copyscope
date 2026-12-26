import numpy as np
import pandas as pd
import pyarrow as pa
import torch

import copyscope as cs

series = pd.Series(np.arange(16, dtype=np.float32))
with cs.trace() as report:
    writable = report.call(series.to_numpy, copy=True)
    arrow = report.call(pa.array, writable)
    readonly = report.call(arrow.to_numpy)
    snapshot = np.copy(readonly)
    tensor = torch.from_numpy(snapshot)
assert tensor.sum().item() == 120 and report.copied_bytes == 128
assert [e.parent for e in report.events] == [None, 1, 2, 3, 4]
report.show()
