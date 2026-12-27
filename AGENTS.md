# CopyScope contributor instructions

## Working agreement

- Read this file, the active task, applicable nested instructions and the working tree before changing anything. Protect unrelated work. Stay on the requested feature branch. Keep code, public docs, CLI messages, tests and commit messages in English. Report to the owner in German.
- Complete implementation, tests, examples, documentation and verification autonomously. Set up isolated environments yourself. Keep user Python installations and global Git settings untouched. Ask only about an actual blocker that requires the owner.
- Keep the library local. No telemetry, service, network calls during analysis, automatic installation at import time or automatic execution of user workloads twice. Use synthetic data for tests and reports.

## Evidence and correctness

- Distinguish shared storage, logical copies, casts, device transfers, new computations and unknowns. Keep storage relationships separate from operation types. A different pointer, a new object or a high memory peak alone is insufficient proof of copying.
- Record how each conclusion was obtained. Do not equate logical output bytes with peak RAM, physical bus traffic or savings. Count a conversion once even if multiple hooks observe it. Preserve uncertainty and expose coverage gaps.
- Avoid retaining user buffers, changing writeability or triggering conversion, synchronization or materialization just to inspect data. Restore instrumentation on every exit. Document unsupported versions, modes and operations. Never silently report an unobserved operation as zero copies.
- Use real backends and independent checks for behavioral claims. Add regression tests for fixes. Report passed, failed, skipped and untested items separately. Do not make a check green by weakening it.

## Test first, commit after verification

1. Scope one coherent change. Define its observable behavior and add tests, ideally demonstrating the failure before fixing it. For docs or setup, validate the documented commands or artifact.
2. Run the relevant tests and project checks yourself. Run the available core regression suite before each commit. Inspect the intended diff and check whitespace. Never commit a known failing change or present a blocked check as passed.
3. Stage only related paths. Keep code, its tests and the matching documentation in one small, independently useful commit. Use descriptive English Conventional Commits. Record the checks performed in the commit body or a short task log. No bulk final commit, forced pushes, history rewrites, secrets, environments, raw profiles, generated reports or built packages.
4. When a check cannot run here, try a compatible isolated environment or CI. If an essential check has no executable substitute, state the blocker and keep the affected change uncommitted. Do not abandon independent work.
5. Before handoff, run the full supported matrix, reproduce examples against installed artifacts outside the source tree, validate packaging and review the final diff. Report the exact commit, commands, results, limitations and any missing evidence.

## Release control

- The owner performs the final acceptance test. Development ends at a tested local candidate and reviewable branch. Do not merge to the default branch, publish, tag, change visibility, create a release or enable uploading without a new explicit owner instruction for that step.
- Keep routine CI read-only with respect to repository contents and package registries. No publishing credentials in tracked files, logs or chat. A changed artifact needs fresh verification. Keep the release version, build identity and evidence aligned.

## Reproducible checks

Create a project venv with `python -m venv .venv` and use its Python and
console scripts for every command below. On PowerShell prepend the Scripts
directory to this session's PATH with `$env:PATH="$PWD\.venv\Scripts;$env:PATH"`.
On POSIX use `export PATH="$PWD/.venv/bin:$PATH"`.

```sh
python -m pip install -e ".[test,dev]"
python -m pytest -q
ruff check .
ruff format --check .
python -m mypy src
```

For a new CPU integration environment install pandas, pyarrow and a compatible
Torch build. Keep pre-existing Torch installations untouched.

```sh
python -m pip install pandas pyarrow
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pytest -q --cov=copyscope --cov-branch --cov-report=term-missing --cov-report=json:coverage.json --junitxml=integration.xml
python scripts/check_coverage.py
python -m pytest -q examples/test_budget.py
python scripts/benchmark.py
```

On a CUDA machine with a suitable Torch build use `python -m pytest -q -m gpu`.
The browser check requires playwright and Edge on Windows, or Playwright
Chromium elsewhere. Run `python scripts/browser_check.py`.

Build from a clean checkout into an empty dist directory.

```sh
python -m build
python -m twine check --strict dist/*
python scripts/check_dist.py
python scripts/acceptance.py
```

Use `py scripts/acceptance.py` for the owner's Windows check.
See [artifact audit](docs/packaging.md) before relying on any evidence.
