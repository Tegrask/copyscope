import argparse
import importlib
import runpy
import sys
from pathlib import Path

import numpy as np

from . import __version__, trace
from .budget import BudgetExceeded, check


def doctor() -> int:
    for name in ("numpy", "pandas", "pyarrow", "torch"):
        try:
            mod = importlib.import_module(name)
            a = np.arange(4, dtype=np.float32)
            with trace() as report:
                if name == "numpy":
                    np.copy(a)
                elif name == "pandas":
                    report.call(mod.Series(a).to_numpy, copy=True)
                elif name == "pyarrow":
                    report.call(mod.array(a).to_numpy)
                else:
                    mod.from_numpy(a)
            if not report.events or report.events[-1].operation != (
                "copy" if name in ("numpy", "pandas") else "view"
            ):
                raise RuntimeError("Probe mismatch")
            gpu = f", CUDA available={mod.cuda.is_available()}" if name == "torch" else ""
            print(f"{name} {mod.__version__} OK{gpu}")
        except Exception as exc:  # noqa: BLE001 - optional imports may fail in native libraries
            print(f"{name} unavailable ({type(exc).__name__})")
    return 0


def execute(script: str, args: list[str]) -> None:
    argv, path = sys.argv, sys.path
    sys.argv = [script, *args]
    sys.path = [str(Path(script).resolve().parent), *path]
    try:
        try:
            runpy.run_path(script, run_name="__main__")
        except SystemExit as exc:
            if exc.code is not None and exc.code != 0:
                raise
    finally:
        sys.argv, sys.path = argv, path


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="copyscope", description="Inspect local Python conversions."
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor", help="Probe installed adapters")
    commands.add_parser("demo", help="Run a synthetic NumPy chain")
    run = commands.add_parser("run", help="Run a trusted script once")
    run.add_argument("--json", type=Path, help="Write JSON")
    run.add_argument("--html", type=Path, help="Write offline HTML")
    run.add_argument("--strict", action="store_true", help="Fail on missing evidence")
    run.add_argument("--max-copied-bytes", type=int, help="Inclusive logical byte limit")
    run.add_argument("script")
    run.add_argument("args", nargs=argparse.REMAINDER)
    opts = parser.parse_args()
    if opts.command == "doctor":
        return doctor()
    if opts.command == "demo":
        with trace() as report:
            x = np.arange(1024, dtype=np.float32)
            a = np.asarray(x)
            b = np.copy(a)
            print(int(np.asarray(b, dtype=np.float64).sum()))
        report.show()
        return 0
    limit = opts.max_copied_bytes
    if limit is not None and limit < 0:
        parser.error("Budget must be nonnegative")
    paths = [Path(opts.script).resolve(), *(p.resolve() for p in (opts.json, opts.html) if p)]
    if len(set(paths)) != len(paths):
        parser.error("Script and output paths must be different")
    with trace() as report:
        execute(opts.script, opts.args)
    report.show()
    try:
        if opts.json:
            report.write_json(opts.json)
        if opts.html:
            report.write_html(opts.html)
    except OSError as exc:
        print(f"Cannot write report ({exc.strerror})", file=sys.stderr)
        return 2
    if opts.strict and (not report.events or report.gaps):
        print("Strict mode requires observed operations and complete evidence", file=sys.stderr)
        return 4
    try:
        check(report, limit)
    except BudgetExceeded as exc:
        print(exc, file=sys.stderr)
        return 3
    return 0
