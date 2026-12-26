"""CPU fixed-width numeric Arrow buffers, with sliced logical extents."""

from typing import Any

from .storage import Layout, Span


def inspect_arrow(x: Any) -> Layout | None:
    import pyarrow as pa

    if not isinstance(x, (pa.Array, pa.ChunkedArray)):
        return None
    if not (pa.types.is_integer(x.type) or pa.types.is_floating(x.type)):
        return None
    if isinstance(x, pa.ChunkedArray):
        if x.num_chunks > 64:
            return None
        chunks = x.chunks
    else:
        chunks = [x]
    width = x.type.bit_width // 8
    spans = []
    extra = False
    for chunk in chunks:
        bitmap, values = chunk.buffers()
        if values is None or not values.is_cpu:
            return None
        extra |= bitmap is not None
        spans.append(
            Span(values.address + chunk.offset * width, (len(chunk),), (width,), width)
        )
    dtype = {"float": "float32", "double": "float64", "halffloat": "float16"}.get(
        str(x.type), str(x.type)
    )
    offset = chunks[0].offset * width if len(chunks) == 1 else None
    return Layout(
        "pyarrow",
        dtype,
        (len(x),),
        "cpu",
        tuple(spans),
        len(x) * width,
        offset,
        True,
        auxiliary=extra,
    )
