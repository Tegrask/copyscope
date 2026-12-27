import numpy as np
import pandas as pd

import copyscope as cs

data = pd.DataFrame({"count": [1, 2], "weight": [2.5, 3.5]})
with cs.trace() as report:
    out = report.call(data.to_numpy, copy=False)
assert out.dtype == np.float64 and out.sum() == 9
assert report.copied_bytes == 32
report.show()
