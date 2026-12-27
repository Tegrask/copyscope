"""Context-local routing with process-wide, reference-counted hooks."""

from __future__ import annotations

import json
import operator
import sys
import weakref
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps
from importlib.abc import Loader
from importlib.machinery import PathFinder
from pathlib import Path
from threading import RLock
from types import FrameType
from typing import Any, TypeVar

import numpy as np

from . import render
from .model import Event, ObjectInfo, measure

T = TypeVar("T")
_active: ContextVar[tuple[Report, ...]] = ContextVar("reports", default=())
_busy = ContextVar("observing", default=False)
_lock = RLock()
_users = 0
_hooks: list[tuple[Any, str, Any, Any]] = []
_functions = [
    (getattr(np, n), "numpy." + n) for n in ("array", "asarray", "copy", "reshape", "transpose")
]
_functions.extend(
    [(operator.getitem, "numpy.getitem"), (np.add, "computation"), (np.multiply, "computation")]
)


def identify(fn: Any, args: tuple[Any, ...], kwargs: dict[str, Any]) -> tuple[str, Any]:
    first = args[0] if args else kwargs.get("a", kwargs.get("object", kwargs.get("data")))
    for known, kind in _functions:
        if known is fn:
            return kind, first
    for owner, attr, original, wrapped in _hooks.copy():
        if owner is sys.modules.get("torch") and (fn is wrapped or fn is original):
            return "torch." + attr, first
        if fn is wrapped:
            if owner is np:
                return "numpy." + attr, first
            break
    for name in ("astype", "reshape", "transpose", "__getitem__", "copy"):
        if fn is getattr(np.ndarray, name):
            return "numpy." + name, first
    obj = getattr(fn, "__self__", None)
    name = getattr(fn, "__name__", "")
    if type(obj) in (np.ndarray, np.memmap) and name in (
        "astype",
        "reshape",
        "transpose",
        "__getitem__",
        "copy",
    ):
        return "numpy." + name, obj
    if type(obj).__module__.partition(".")[0] == "pandas" and name == "to_numpy":
        return "pandas.to_numpy", obj
    if type(obj).__module__.partition(".")[0] == "pyarrow" and name == "to_numpy":
        return "pyarrow.to_numpy", obj
    if "pyarrow" in sys.modules and fn is getattr(sys.modules["pyarrow"], "array", None):
        return "pyarrow.array", first
    if type(obj).__module__.partition(".")[0] == "torch" and name in (
        "clone",
        "detach",
        "to",
        "cpu",
        "cuda",
        "numpy",
        "contiguous",
    ):
        return "torch." + name, obj
    return "unknown", first


class Report:
    def __init__(self) -> None:
        self.events: list[Event] = []
        self._live: dict[int, tuple[weakref.ReferenceType[Any], str, int | None]] = {}
        self._serial = 0
        self._open = True

    @property
    def copied_bytes(self) -> int:
        return sum(e.copied_bytes or 0 for e in self.events)

    @property
    def cast_bytes(self) -> int:
        return sum(e.copied_bytes or 0 for e in self.events if e.cast)

    @property
    def transfer_bytes(self) -> int:
        return sum(e.copied_bytes or 0 for e in self.events if e.operation == "transfer")

    @property
    def gaps(self) -> int:
        return sum(e.operation == "unknown" for e in self.events)

    def _identity(self, obj: Any, producer: int | None = None) -> tuple[str, int | None]:
        key = id(obj)
        entry = self._live.get(key)
        if entry and entry[0]() is obj:
            ref, label, previous = entry
            if producer:
                self._live[key] = (ref, label, producer)
            return label, previous
        self._serial += 1
        label = f"o{self._serial}"
        live = self._live

        def drop(ref: weakref.ReferenceType[Any]) -> None:
            if key in live and live[key][0] is ref:
                live.pop(key)

        try:
            live[key] = (weakref.ref(obj, drop), label, producer)
        except TypeError:
            pass
        return label, None

    def _append(
        self,
        fn: Any,
        args: tuple[Any, ...],
        kwargs: dict[str, Any],
        result: Any,
        frame: FrameType,
    ) -> None:
        try:
            api, left = identify(fn, args, kwargs)
            a, b, storage, op, size, cast, reason, advice = measure(api, left, result)
        except Exception:  # noqa: BLE001 - observation cannot replace a successful result
            api, left = "unknown", None
            a, b, storage, op, size, cast, reason, advice = measure(api, None, None)
        number = len(self.events) + 1
        source, parent = self._identity(left)
        target, _ = self._identity(result, number)
        file = frame.f_code.co_filename.replace("\\", "/").rsplit("/", 1)[-1]
        if self.events and file == self.events[-1].file:
            file = self.events[-1].file
        elif not file.isprintable() or len(file) > 160:
            file = "".join(c for c in file if c.isprintable())[:160]
        if parent and op == "transfer":
            previous = self.events[parent - 1]
            if previous.operation == "transfer" and b and previous.source.device == b.device:
                advice = "Possible round trip. Keep data on the destination only if intervening work and mutations allow it."
        self.events.append(
            Event(
                number,
                api,
                op,
                storage,
                ObjectInfo.describe(source, a),
                ObjectInfo.describe(target, b),
                file,
                frame.f_lineno,
                size,
                cast,
                reason,
                parent,
                advice,
            )
        )

    def show(self) -> None:
        render.show(self)

    def to_dict(self) -> dict[str, Any]:
        return render.summarize(self)

    def write_json(self, path: str | Path) -> None:
        Path(path).write_text(json.dumps(self.to_dict(), indent=2), encoding="utf-8")

    def write_html(self, path: str | Path) -> None:
        Path(path).write_text(render.html(self), encoding="utf-8")

    def call(self, fn: Callable[..., T], /, *args: Any, **kwargs: Any) -> T:
        if not self._open or self not in _active.get():
            raise RuntimeError("Report.call requires an active trace")
        return _invoke(fn, args, kwargs, sys._getframe(1))


def _invoke(
    fn: Callable[..., T], args: tuple[Any, ...], kwargs: dict[str, Any], frame: FrameType
) -> T:
    token = _busy.set(True)
    try:
        result = fn(*args, **kwargs)
        for report in _active.get():
            if report._open:
                report._append(fn, args, kwargs, result, frame)
        return result
    finally:
        _busy.reset(token)


def _patch(owner: Any, name: str) -> None:
    fn = getattr(owner, name)

    @wraps(fn)
    def observed(*args: Any, **kwargs: Any) -> Any:
        if not _active.get() or _busy.get():
            return fn(*args, **kwargs)
        frame = sys._getframe(1)
        if frame.f_globals.get("__name__", "").partition(".")[0] in (
            "numpy",
            "torch",
            "pyarrow",
            "pandas",
        ):
            return fn(*args, **kwargs)
        return _invoke(fn, args, kwargs, frame)

    _hooks.append((owner, name, fn, observed))
    setattr(owner, name, observed)


def _attach_torch(module: Any) -> None:
    if (
        module
        and hasattr(module, "from_numpy")
        and not any(owner is module for owner, *_ in _hooks)
    ):
        for attr in ("from_numpy", "as_tensor", "tensor"):
            _patch(module, attr)


class _TorchLoader(Loader):
    def __init__(self, loader: Any):
        self.loader = loader

    def create_module(self, spec: Any) -> Any:
        return self.loader.create_module(spec)

    def exec_module(self, module: Any) -> None:
        token = _busy.set(True)
        try:
            self.loader.exec_module(module)
            with _lock:
                if _users:
                    _attach_torch(module)
        finally:
            _busy.reset(token)
            module.__loader__ = module.__spec__.loader = self.loader


class _TorchFinder:
    def find_spec(self, fullname: str, path: Any = None, target: Any = None) -> Any:
        if fullname != "torch":
            return None
        spec = PathFinder.find_spec(fullname, path, target)
        if spec and spec.loader:
            spec.loader = _TorchLoader(spec.loader)
        return spec


_finder = _TorchFinder()


def _restore() -> None:
    if _finder in sys.meta_path:
        sys.meta_path.remove(_finder)
    while _hooks:
        owner, name, fn, wrapped = _hooks.pop()
        if getattr(owner, name, None) is wrapped:
            setattr(owner, name, fn)


class CoverageError(RuntimeError):
    """No events or incomplete evidence in strict mode."""


@contextmanager
def trace(*, strict: bool = False) -> Iterator[Report]:
    global _users
    report = Report()
    with _lock:
        if not _users:
            try:
                for name in ("array", "asarray", "copy", "reshape", "transpose"):
                    _patch(np, name)
                _attach_torch(sys.modules.get("torch"))
                sys.meta_path.insert(sys.meta_path.index(PathFinder), _finder)
            except BaseException:
                _restore()
                raise
        _users += 1
    token = _active.set((*_active.get(), report))
    try:
        yield report
        if strict and (not report.events or report.gaps):
            raise CoverageError("No observed operations or incomplete evidence")
    finally:
        report._open = False
        report._live.clear()
        _active.reset(token)
        with _lock:
            _users -= 1
            if not _users:
                _restore()
