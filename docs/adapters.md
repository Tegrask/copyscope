# Optional integrations

Use the bound method form `report.call(series.to_numpy, copy=False)` for pandas
Series and DataFrame. The adapter compares existing NumPy blocks, including
the data and mask of nullable integers, floats and booleans. A mixed frame
can cast even with copy=False. Copy-on-write views may be read-only. Never
force them writable. Use copy=True for independent mutation. Unsupported
extension arrays, other managers and more than 64 blocks can yield unknown.
This uses private BlockManager fields, so retest after pandas upgrades.

For PyArrow use `report.call(pa.array, x)` and
`report.call(a.to_numpy, zero_copy_only=False)`. Integer and floating-point
CPU arrays and up to 64 chunks are supported. Offsets apply to value buffers.
A shared value buffer plus a new validity bitmap is partial, with unknown
copied bytes. Totals exclude bitmap construction. A refused zero-copy request
raises its original exception. Strings, nested types and bit-packed values are
outside coverage. Pair checks focus on value ranges, not bitmap-only overlap.

Eager PyTorch tensor, from_numpy and as_tensor are automatic. A temporary
finder observes a normal filesystem import of torch during tracing. Import
Torch first if using custom loaders. Use `report.call(t.to, "cuda")` for
native Tensor methods including numpy, detach, clone, contiguous, cpu, cuda
and to. Dense strided CPU and CUDA tensors expose shape, byte strides,
storage offset, dtype and requires_grad. Meta, nested, sparse, quantized,
subclassed and compiled tensors are unsupported. No GPU readback or
synchronization is requested by inspection. Adjacent reverse transfers are
candidates for review only. Intervening mutations or host consumers may
require them. Never share read-only NumPy storage with a mutating tensor.
