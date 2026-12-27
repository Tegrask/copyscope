"""Run the owner's local smoke test from a clean environment."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import tomllib
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"][
    "version"
]
NAME = f"copyscope-{VERSION}-py3-none-any.whl"


def verify(path: Path) -> str:
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    evidence = path.parent / "evidence.json"
    if evidence.exists():
        record = json.loads(evidence.read_text(encoding="utf-8"))
        if record["sha256"][path.name] != digest:
            raise ValueError(f"SHA-256 stimmt nicht mit {evidence} überein")
        return f"SHA-256 geprüft, Commit {record['commit']} · {digest}"
    return f"SHA-256 ohne vorhandenen Vergleichswert · {digest}"


def run_test(work: Path, out: Path, full: bool, log):
    env = os.environ.copy()
    for key in ("PYTHONPATH", "PYTHONHOME"):
        env.pop(key, None)
    env.update(PYTHONUTF8="1", PIP_DISABLE_PIP_VERSION_CHECK="1")

    def run(*cmd, status=0):
        proc = subprocess.run(
            cmd,
            cwd=work,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
        )
        if proc.returncode != status:
            raise RuntimeError(
                f"{Path(cmd[0]).name} {cmd[1]} · Exit Soll {status}, Ist {proc.returncode}\n{proc.stdout[-600:]}\n{proc.stderr[-1600:]}"
            )
        return proc

    def compare(name, got, want):
        message = f"{name} · Soll {want} · Ist {got}"
        if got != want:
            raise ValueError(message)
        log("PASS " + message)

    directory = work / "env"
    venv.create(directory, with_pip=True)
    windows = os.name == "nt"
    bin_dir = directory / ("Scripts" if windows else "bin")
    python = bin_dir / ("python.exe" if windows else "python")
    console = bin_dir / ("copyscope.exe" if windows else "copyscope")
    pip = (python, "-m", "pip", "--isolated", "--disable-pip-version-check")
    wheel = ROOT / "dist" / NAME
    if not wheel.exists():
        log("Kein vorhandenes Wheel. Neuer lokaler Build aus dem aktuellen Projektstand.")
        run(*pip, "install", "build")
        run(python, "-m", "build", "--wheel", "--outdir", out, ROOT)
        wheel = out / NAME
    if wheel.is_symlink() or not wheel.is_file():
        raise ValueError(f"Kein reguläres lokales Wheel unter {wheel}")
    log(str(wheel))
    log(verify(wheel))
    run(*pip, "install", "numpy>=1.26.4")
    run(*pip, "install", "--no-deps", "--no-index", wheel)
    run(*pip, "check")
    info = run(
        python, "-I", "-c", "import copyscope as c;print(c.__version__);print(c.__file__)"
    ).stdout.splitlines()
    compare("Importversion", info[0], VERSION)
    compare(
        "Import aus temporärer venv",
        Path(info[1]).resolve().is_relative_to(directory.resolve()),
        True,
    )
    module = (python, "-m", "copyscope")
    for command in [(console,), module]:
        compare(
            "Version " + Path(command[0]).name,
            run(*command, "--version").stdout.strip(),
            "copyscope " + VERSION,
        )
    compare("Demo", run(console, "demo").stdout.strip(), "523776")
    for name, total in (("copy_chain", 12288), ("optimized", 8192)):
        script = ROOT / "examples" / (name + ".py")
        data = out / (name + ".json")
        page = out / (name + ".html")
        result = run(
            *(module if name == "optimized" else (console,)),
            "run",
            "--json",
            data,
            "--html",
            page,
            "--max-copied-bytes",
            str(total),
            script,
        )
        compare(name + " Ausgabe", result.stdout.strip(), "523776")
        record = json.loads(data.read_text(encoding="utf-8"))
        embedded = (
            page.read_text(encoding="utf-8").split('id="data">', 1)[1].split("</script>", 1)[0]
        )
        compare(name + " Zielbytes", record["copied_bytes"], total)
        compare(
            name + " Ereignisse",
            [e["copied_bytes"] for e in record["events"]],
            [0, 4096, 8192] if total == 12288 else [0, 8192],
        )
        compare(name + " HTML entspricht JSON", json.loads(embedded) == record, True)
        log(str(data))
        log(str(page))
    fail = run(
        console, "run", "--max-copied-bytes", "12287", ROOT / "examples/copy_chain.py", status=3
    )
    compare("Absichtliche Budgetüberschreitung bei 12287", fail.returncode, 3)
    compare("Budgetdiagnose", "Budget exceeded" in fail.stderr, True)
    if full:
        log("Optionale CPU-Integrationen werden in der temporären Umgebung installiert.")
        run(*pip, "install", "pandas>=2.2", "pyarrow>=16", "pytest")
        if sys.platform == "darwin":
            run(*pip, "install", "torch>=2.6")
        else:
            run(
                *pip,
                "install",
                "--extra-index-url",
                "https://download.pytorch.org/whl/cpu",
                "torch==2.11.0+cpu",
            )
        run(*pip, "check")
        for example in ("pandas_numpy", "arrow_numpy", "numpy_torch", "pipeline", "transfers"):
            result = run(python, ROOT / "examples" / (example + ".py"))
            log("SKIP CUDA ohne GPU-Laufzeit" if "SKIP" in result.stdout else "PASS " + example)
        run(python, "-m", "pytest", "-q", ROOT / "examples/test_budget.py")
        log("PASS pytest-Budget")


def main():
    if not sys.stdout.isatty() and hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--full", action="store_true", help="Include optional CPU integrations")
    args = parser.parse_args()
    base = ROOT / "acceptance-output"
    base.mkdir(exist_ok=True)
    out = Path(tempfile.mkdtemp(dir=base, prefix="test-"))
    report = out / "Endtest.txt"

    def log(message):
        with report.open("a", encoding="utf-8") as file:
            print(message, file=file)
        print(message, flush=True)

    log("CopyScope · Lokaler Endtest. Separat von den Entwicklertests und der Freigabe.")
    log(str(report))
    try:
        with tempfile.TemporaryDirectory() as work:
            run_test(Path(work), out, args.full, log)
    except Exception as exc:  # noqa: BLE001 - record failures in the persistent report
        log(f"FAIL {type(exc).__name__} · {exc}")
        return 1
    log("PASS CopyScope " + VERSION + " · Lokaler Endtest bestanden")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
