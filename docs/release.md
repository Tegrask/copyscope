# Release checklist for a future authorized release

Stop at a reviewed candidate. Owner acceptance and explicit release approval
are prerequisites for any publishing work. No publishing workflow is active.

1. Recheck project ownership and name availability separately on TestPyPI and
   PyPI. A 404 is no reservation. Stop on a collision or uncertain identity.
   Review the MIT license, package metadata, branch diff, CI, supported
   versions, release notes and the owner's acceptance result.
2. Follow the [artifact audit](packaging.md) from a clean approved commit.
   Keep the exact wheel and sdist and compare hashes with evidence.json.
   Record the build identity and verify that the version is unused. Any
   changed archive needs new tests and owner review.
3. After separate authorization, configure distinct pending or existing
   [Trusted Publishers](https://docs.pypi.org/trusted-publishers/adding-a-publisher/)
   on TestPyPI and PyPI for Tegrask/copyscope. Use distinct protected GitHub
   environments, exact future workflow filenames and manual approval per
   environment. Permit OIDC id-token write only in the approved publishing
   job. Never place registry credentials in Git, logs or chat.
4. Only when specifically authorized for TestPyPI, send just the verified
   archives to the test registry. In a new venv install NumPy from its normal
   index first. Then run the test command below with no extra index. Check
   installed metadata, pip check, import path, doctor, demo and reference
   totals. Verify the downloaded hashes and rendered project description.
5. Obtain explicit production authorization before using the separate PyPI
   publisher with those exact archives. Never upload evidence files. Confirm
   hashes and metadata on PyPI. In two fresh environments run the pinned and
   unpinned checks separately and verify the installed version, entry point,
   demo and reference script in each. Record discrepancies before proceeding.
6. Merge, tag, repository visibility, GitHub Release and any other external
   step each require explicit owner instructions.

Future TestPyPI verification only

```sh
python -m pip install numpy
python -m pip install --no-deps --index-url https://test.pypi.org/simple/ copyscope==0.1.0
```

Future PyPI verification only, one environment per command

```sh
python -m pip install copyscope==0.1.0
python -m pip install copyscope
```
