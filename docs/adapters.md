# Optional integrations

Use the bound method form `report.call(series.to_numpy, copy=False)` for pandas
Series and DataFrame. The adapter compares existing NumPy blocks, including
the data and mask of nullable integers, floats and booleans. A mixed frame
can cast even with copy=False. Copy-on-write views may be read-only. Never
force them writable. Use copy=True for independent mutation. Unsupported
extension arrays, other managers and more than 64 blocks can yield unknown.
This uses private BlockManager fields, so retest after pandas upgrades.
