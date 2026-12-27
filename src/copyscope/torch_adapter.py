"""Eager, dense CPU and CUDA tensors only. No tensor reads or device calls."""

from typing import Any

from .storage import Layout, Span


def inspect_tensor(x: Any) -> Layout | None:
    import torch

    if (
        type(x) is not torch.Tensor
        or x.layout != torch.strided
        or x.device.type not in ("cpu", "cuda")
        or x.is_nested
        or x.is_quantized
    ):
        return None
    width = x.element_size()
    span = Span(x.data_ptr(), tuple(x.shape), tuple(v * width for v in x.stride()), width)
    return Layout(
        "torch",
        str(x.dtype).removeprefix("torch."),
        span.shape,
        str(x.device),
        (span,),
        x.numel() * width,
        int(x.storage_offset()) * width,
        grad=x.requires_grad,
    )
