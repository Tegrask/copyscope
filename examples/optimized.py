import numpy as np

x = np.arange(1024, dtype=np.float32)
a = np.asarray(x)
c = np.asarray(a, dtype=np.float64)
print(int(c.sum()))
