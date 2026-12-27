"""Short-lived layouts. Never put a Layout or a pointer into an event."""

from dataclasses import dataclass
from itertools import product
from math import prod
from typing import Any

import numpy as np


@dataclass(frozen=True, slots=True)
class Span:
    start: int
    shape: tuple[int, ...]
    strides: tuple[int, ...]
    width: int

    def bounds(self) -> tuple[int, int, bool]:
        lo = hi = self.start
        dense = True
        for stride, n in sorted(zip(self.strides, self.shape), key=lambda p: abs(p[0])):
            if n <= 1 or not stride:
                continue
            dense &= abs(stride) <= hi - lo + self.width
            delta = (n - 1) * stride
            lo += min(delta, 0)
            hi += max(delta, 0)
        return lo, hi + self.width, dense

    def addresses(self) -> set[int] | None:
        sizes = [n if s else 1 for n, s in zip(self.shape, self.strides)]
        if prod(sizes) * self.width > 2048 or len(sizes) > 16:
            return None
        return {
            self.start + sum(i * s for i, s in zip(idx, self.strides)) + byte
            for idx in product(*(range(n) for n in sizes))
            for byte in range(self.width)
        }


@dataclass(slots=True)
class Layout:
    framework: str
    dtype: str
    shape: tuple[int, ...]
    device: str
    spans: tuple[Span, ...]
    nbytes: int | None
    offset: int | None = None
    readonly: bool | None = None
    grad: bool = False
    auxiliary: bool = False


def numpy_span(x: np.ndarray) -> Span:
    return Span(x.__array_interface__["data"][0], x.shape, x.strides, x.itemsize)


def inspect_layout(x: Any) -> Layout | None:
    if type(x) in (np.ndarray, np.memmap):
        root = x
        while type(root.base) in (np.ndarray, np.memmap):
            root = root.base
        span = numpy_span(x)
        dtype = "structured" if x.dtype.fields else x.dtype.name
        if not x.dtype.isnative and not x.dtype.fields:
            dtype = x.dtype.byteorder + dtype
        return Layout(
            "numpy",
            dtype,
            x.shape,
            "cpu",
            (span,),
            x.nbytes,
            0 if x is root else span.start - root.__array_interface__["data"][0],
            not x.flags.writeable,
        )
    if type(x).__module__.partition(".")[0] == "torch":
        from .torch_adapter import inspect_tensor

        return inspect_tensor(x)
    if type(x).__module__.partition(".")[0] == "pyarrow":
        from .arrow_adapter import inspect_arrow

        return inspect_arrow(x)
    if type(x).__module__.partition(".")[0] == "pandas":
        from .pandas_adapter import inspect_pandas

        return inspect_pandas(x)
    return None


def compare(a: Span, b: Span, left: Any, right: Any) -> str:
    if not (prod(a.shape) * a.width and prod(b.shape) * b.width):
        return "separate"
    if a == b:
        return "shared"
    if (
        len(a.shape) == len(b.shape) == 1
        and a.strides == (a.width,)
        and b.strides == (b.width,)
    ):
        if (
            a.start + a.width * a.shape[0] <= b.start
            or b.start + b.width * b.shape[0] <= a.start
        ):
            return "separate"
    lo, hi, dense = a.bounds()
    low, high, full = b.bounds()
    if hi <= low or high <= lo:
        return "separate"
    if (dense and lo <= low and high <= hi) or (full and low <= lo and hi <= high):
        return "shared"
    if dense and full:
        return "partial"
    x, y = a.addresses(), b.addresses()
    if x is not None and y is not None:
        if not x & y:
            return "separate"
        return "shared" if x <= y or y <= x else "partial"
    if isinstance(left, np.ndarray) and isinstance(right, np.ndarray):
        try:
            return "partial" if np.shares_memory(left, right, max_work=512) else "separate"
        except np.exceptions.TooHardError:
            pass
    return "unknown"


def relation(a: Layout | None, b: Layout | None, left: Any, right: Any) -> str:
    if not a or not b:
        return "unknown"
    if a.device != b.device:
        return "separate"
    if not a.spans or not b.spans:
        return "unknown"
    if len(a.spans) == len(b.spans) == 1:
        result = compare(a.spans[0], b.spans[0], left, right)
        if result == "shared" and a.auxiliary != b.auxiliary:
            return "partial"
        return result
    results = {compare(x, y, left, right) for x in a.spans for y in b.spans}
    if results == {"separate"}:
        return "separate"
    if results & {"shared", "partial"}:
        return "partial"
    return "unknown"


def overlap(left: Any, right: Any) -> str:
    """Compare live virtual byte ranges, without inferring an operation."""
    return relation(inspect_layout(left), inspect_layout(right), left, right)
