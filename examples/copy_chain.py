import numpy as np

x = np.arange(1024, dtype=np.float32)
a = np.asarray(x)
b = np.copy(a)
c = np.asarray(b, dtype=np.float64)
print(int(c.sum()))
