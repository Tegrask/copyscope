# Reproduce the synthetic cases

Run from the checkout with the installed package in your environment.
Install only the optional libraries needed. Choose a compatible Torch build
for your machine. These scripts assert their own results except the two plain
NumPy pipelines.

| Command | Additional dependency | Expected result and explanation |
| --- | --- | --- |
| copyscope run examples/copy_chain.py | none | 523776, view plus 4096 copy and 8192 cast bytes |
| copyscope run examples/optimized.py | none | 523776, 8192 cast bytes, safe for read-only use |
| python examples/pandas_numpy.py | pandas | 32 bytes to unify mixed columns |
| python examples/arrow_numpy.py | pyarrow | slice shares, joining chunks copies 64 bytes |
| python examples/numpy_torch.py | torch | 32 bytes for snapshot, second tensor shares mutations |
| python examples/transfers.py | CUDA Torch and GPU | 128 bytes across two transfers, explicit skip on CPU |
| python examples/pipeline.py | all three | 128 bytes for writable export and snapshot before sharing with Torch |
| python -m pytest -q examples/test_budget.py | pytest | one passing zero-copy guard for normalized input |

For the optimized script, do not remove b if x can change before the cast.
For the combined example, Arrow's immutable interface does not prevent
mutation through an existing writable alias. Do not write to the source
while the Arrow array is in use.
