from __future__ import annotations

import json
import sys
from dataclasses import asdict
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .trace import Report

LIMITS = "Confirmed logical destination bytes only. Not peak RAM, physical bus traffic or savings. Unknown bytes excluded. Earlier aliases, native calls and subprocesses can escape observation."


def summarize(report: Report) -> dict[str, Any]:
    return dict(
        schema_version=1,
        copied_bytes=report.copied_bytes,
        cast_bytes=report.cast_bytes,
        transfer_bytes=report.transfer_bytes,
        gaps=report.gaps,
        status="empty" if not report.events else "incomplete" if report.gaps else "observed",
        limits=LIMITS,
        events=[asdict(e) for e in report.events],
    )


def show(report: Report) -> None:
    def emit(msg: str) -> None:
        print(msg, file=sys.stderr)

    if not report.events:
        emit("CopyScope | No operations observed. Copy volume unknown.")
    else:
        emit(
            f"CopyScope | {report.copied_bytes} logical bytes | casts {report.cast_bytes} | transfers {report.transfer_bytes} | {len(report.events)} events | {report.gaps} unknown"
        )
        for e in sorted(
            report.events,
            key=lambda e: e.copied_bytes if e.copied_bytes is not None else -1,
            reverse=True,
        )[:10]:
            amount = "?" if e.copied_bytes is None else str(e.copied_bytes)

            def label(x: Any) -> str:
                return f"{x.ref} {x.framework}.{x.dtype}{x.shape}@{x.device}"

            emit(
                f"  #{e.id} {e.file}:{e.line}  {e.api} {e.operation} {amount} B [{e.storage}]  {label(e.source)} -> {label(e.target)}"
            )
            emit("    " + e.reason)
            if e.advice:
                emit("    " + e.advice)
    emit(LIMITS)


def html(report: Report) -> str:
    payload = (
        json.dumps(summarize(report))
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )
    return (
        Path(__file__)
        .with_name("report.html")
        .read_text(encoding="utf-8")
        .replace("__DATA__", payload)
    )
