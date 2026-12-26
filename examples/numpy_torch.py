import numpy as np
import torch

import copyscope as cs

x = np.arange(8, dtype=np.float32)
with cs.trace() as report:
    independent = torch.tensor(x)
    shared = torch.from_numpy(x)
assert torch.equal(shared, independent)
x[0] = -1
assert shared[0] == -1 and independent[0] == 0
assert report.copied_bytes == 32
report.show()
