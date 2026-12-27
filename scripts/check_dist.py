"""Audit local archives and test each installation outside the checkout."""

import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tomllib
import venv
import zipfile
from email.parser import BytesParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
VERSION = PROJECT["version"]
DIST = ROOT / "dist"
BASE = "copyscope-" + VERSION
WHEEL = DIST / (BASE + "-py3-none-any.whl")
SDIST = DIST / (BASE + ".tar.gz")


def check_archives():
    with zipfile.ZipFile(WHEEL) as wheel:
        assert wheel.testzip() is None
        info = BASE + ".dist-info/"
        files = set(wheel.namelist())
        sources = {
            p.relative_to(ROOT / "src").as_posix()
            for p in (ROOT / "src/copyscope").iterdir()
            if p.is_file()
        }
        assert files == sources | {
            info + n
            for n in (
                "METADATA",
                "WHEEL",
                "RECORD",
                "entry_points.txt",
                "licenses/LICENSE",
                "top_level.txt",
            )
        }, files
        assert {"copyscope/report.html", "copyscope/py.typed"} <= files
        assert b"copyscope = copyscope.cli:main" in wheel.read(info + "entry_points.txt")
        metadata = BytesParser().parsebytes(wheel.read(info + "METADATA"))
        assert metadata["Name"] == "copyscope" and metadata["Version"] == VERSION
        assert metadata["License-Expression"] == "MIT"
        assert set(metadata.get_all("Provides-Extra")) == set(PROJECT["optional-dependencies"])
        assert [x for x in metadata.get_all("Requires-Dist") if ";" not in x] == PROJECT[
            "dependencies"
        ]
        assert (ROOT / "README.md").read_text(encoding="utf-8").strip() in wheel.read(
            info + "METADATA"
        ).decode().replace("\r\n", "\n")
        for path in sources:
            ref = (ROOT / "src" / path).read_bytes().replace(b"\r\n", b"\n")
            assert wheel.read(path).replace(b"\r\n", b"\n") == ref
    with tarfile.open(SDIST) as archive:
        paths = set()
        for item in archive:
            assert item.isfile() or item.isdir()
            if item.isdir():
                continue
            assert item.name.startswith(BASE + "/")
            path = item.name[len(BASE) + 1 :]
            paths.add(path)
            assert ".." not in path.split("/") and not path.startswith("/")
            assert path in (
                "README.md",
                "MANIFEST.in",
                "PKG-INFO",
                "pyproject.toml",
                "setup.cfg",
                "LICENSE",
                "ENDTEST.md",
                "CHANGELOG.md",
            ) or path.startswith(
                (
                    "src/copyscope/",
                    "src/copyscope.egg-info/",
                    "tests/",
                    "examples/",
                    "docs/",
                    "scripts/",
                )
            ), path
            assert "__pycache__" not in path and not path.endswith(
                (".pyc", ".log", ".whl", ".env")
            )
        assert {"src/" + p for p in sources} <= paths
        assert {
            "scripts/acceptance.py",
            "docs/report.schema.json",
            "tests/test_cli.py",
            "examples/copy_chain.py",
            "README.md",
            "LICENSE",
            "pyproject.toml",
        } <= paths


def verify_install(package, work):
    env = os.environ.copy()
    for key in ("PYTHONPATH", "PYTHONHOME"):
        env.pop(key, None)
    env.update(PYTHONUTF8="1", PIP_DISABLE_PIP_VERSION_CHECK="1")

    def run(*cmd, status=0):
        proc = subprocess.run(
            cmd,
            cwd=work,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if proc.returncode != status:
            raise RuntimeError(
                f"{cmd[0]} returned {proc.returncode}\n{proc.stdout[-2500:]}\n{proc.stderr[-1600:]}"
            )
        return proc.stdout.strip()

    for folder in ("examples", "scripts", "docs", "tests"):
        shutil.copytree(
            ROOT / folder, work / folder, ignore=shutil.ignore_patterns("__pycache__")
        )
    shutil.copyfile(ROOT / "pyproject.toml", work / "pyproject.toml")
    directory = work / "env"
    venv.create(directory, with_pip=True)
    windows = os.name == "nt"
    bin_dir = directory / ("Scripts" if windows else "bin")
    python = bin_dir / ("python.exe" if windows else "python")
    console = bin_dir / ("copyscope.exe" if windows else "copyscope")
    pip = (python, "-m", "pip", "--isolated", "--disable-pip-version-check")
    run(*pip, "install", package)
    run(*pip, "check")
    inspect = "import copyscope as c,sys; print(c.__version__);print(c.__file__);assert not {'torch','pandas','pyarrow'} & sys.modules.keys()"
    version, path = run(python, "-I", "-c", inspect).splitlines()
    assert version == VERSION and Path(path).resolve().is_relative_to(directory.resolve())
    assert run(console, "--version") == "copyscope " + VERSION
    assert run(python, "-m", "copyscope", "--version") == "copyscope " + VERSION
    assert run(console, "demo") == "523776"
    assert (
        run(console, "run", "--max-copied-bytes", "12287", "examples/copy_chain.py", status=3)
        == "523776"
    )
    assert run(python, "-m", "copyscope", "run", "examples/optimized.py") == "523776"
    run(*pip, "install", *PROJECT["optional-dependencies"]["test"])
    summary = run(
        python,
        "-m",
        "pytest",
        "--import-mode=importlib",
        "-q",
        "tests",
        "examples/test_budget.py",
    )
    run(*pip, "uninstall", "-y", "copyscope")
    run(
        python,
        "-I",
        "-c",
        "import importlib.util; assert importlib.util.find_spec('copyscope') is None",
    )
    assert not console.exists()
    run(*pip, "install", package)
    run(*pip, "check")
    assert run(console, "demo") == "523776"
    assert run(python, "-I", "-c", inspect).splitlines()[0] == VERSION
    return summary.splitlines()[-1]


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    check_archives()
    subprocess.run(
        [sys.executable, "-m", "twine", "check", "--strict", WHEEL, SDIST], check=True
    )
    git = ["git", "-C", str(ROOT)]
    dirty = bool(subprocess.check_output([*git, "status", "--porcelain"]))
    evidence = {
        "commit": subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip(),
        "dirty": dirty,
        "version": VERSION,
        "python": sys.version,
        "platform": platform.platform(),
        "sha256": {},
        "tests": {},
    }
    for package in (WHEEL, SDIST):
        print("Checking", package, flush=True)
        digest = hashlib.sha256(package.read_bytes()).hexdigest()
        with tempfile.TemporaryDirectory() as work:
            result = verify_install(package, Path(work))
        assert hashlib.sha256(package.read_bytes()).hexdigest() == digest
        evidence["sha256"][package.name] = digest
        evidence["tests"][package.name] = result
        print(result, flush=True)
    output = json.dumps(evidence, indent=2)
    (DIST / "evidence.json").write_text(output, encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
