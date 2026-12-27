# Local artifact audit

From a clean feature checkout with the development tools installed, use an
empty dist directory and run the following in order.

```sh
python -m build
python -m twine check --strict dist/*
python scripts/check_dist.py
python scripts/acceptance.py
```

The audit checks both archives, then installs their absolute paths into
separate temporary virtual environments outside the source tree. It runs
pip check, the console and module, regression tests and an uninstall and
reinstall cycle. It writes dist/evidence.json with the HEAD commit, working
tree flag, environment, test summaries and SHA-256 values. A dirty rehearsal
cannot establish a release identity. Any rebuild requires a fresh audit.
Run acceptance only against trusted local files. Hash comparison detects a
changed wheel, not tampering with both the wheel and the evidence.
