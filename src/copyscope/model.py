"""Frozen, value-free event records."""

from dataclasses import dataclass
from typing import Any

from .storage import Layout, inspect_layout, relation


@dataclass(frozen=True, slots=True)
class ObjectInfo:
    ref: str
    framework: str
    dtype: str
    shape: tuple[int, ...]
    device: str
    strides: tuple[int, ...] | None
    offset: int | None
    readonly: bool | None
    grad: bool

    @classmethod
    def describe(cls, ref: str, layout: Layout | None) -> "ObjectInfo":
        if layout is None:
            return cls(ref, "unknown", "unknown", (), "unknown", None, None, None, False)
        strides = layout.spans[0].strides if len(layout.spans) == 1 else None
        return cls(
            ref,
            layout.framework,
            layout.dtype,
            layout.shape,
            layout.device,
            strides,
            layout.offset,
            layout.readonly,
            layout.grad,
        )


@dataclass(frozen=True, slots=True)
class Event:
    id: int
    api: str
    operation: str
    storage: str
    source: ObjectInfo
    target: ObjectInfo
    file: str
    line: int
    copied_bytes: int | None
    cast: bool
    reason: str
    parent: int | None
    advice: str


def classify(
    api: str, left: Any, right: Any, a: Layout | None, b: Layout | None, storage: str
) -> tuple[str, int | None, bool, str]:
    if api == "computation":
        return "computation", 0, False, "Known arithmetic function"
    if api == "unknown" or not a or not b:
        return "unknown", None, False, "Unsupported call or layout"
    if not b.nbytes:
        if b.nbytes == 0:
            return "unknown", 0, False, "Empty output has no addressed bytes"
        return "unknown", None, False, "Unmeasured output size"
    if storage in ("partial", "unknown"):
        return "unknown", None, False, "Incomplete buffer evidence"
    if storage == "shared":
        return "view", 0, False, "Live byte ranges overlap within a supported conversion"
    cast = a.dtype != b.dtype
    if a.device != b.device:
        return "transfer", b.nbytes, cast, "Conversion across devices, counted at destination"
    if cast:
        return "cast", b.nbytes, True, "Conversion changed dtype and storage is separate"
    return "copy", b.nbytes, False, "Known conversion with disjoint addressed bytes"


def measure(
    api: str, left: Any, right: Any
) -> tuple[Layout | None, Layout | None, str, str, int | None, bool, str, str]:
    a, b = inspect_layout(left), inspect_layout(right)
    storage = relation(a, b, left, right)
    op, size, cast, reason = classify(api, left, right, a, b, storage)
    advice = ""
    if (
        op == "copy"
        and api in ("numpy.copy", "numpy.array")
        and type(left) is type(right)
        and a
        and b
        and not a.readonly
        and a.dtype != "object"
        and a.spans[0].strides == b.spans[0].strides
    ):
        advice = "For read-only use without a snapshot or layout requirement, try np.asarray(x) instead of an explicit copy. Later writes alias. Check values and strides."
    if (
        op == "copy"
        and api == "torch.tensor"
        and a
        and b
        and a.framework == "numpy"
        and not a.readonly
        and not b.grad
        and left.flags.c_contiguous
    ):
        advice = "For writable CPU input without gradients or snapshot requirements, try torch.from_numpy(x) instead of torch.tensor(x). Mutations propagate both ways."
    return a, b, storage, op, size, cast, reason, advice
