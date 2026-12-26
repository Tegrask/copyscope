# Command reference

Use copyscope or python -m copyscope. --help lists commands. --version
prints the installed distribution version. doctor imports each optional
library for a synthetic probe and checks CUDA availability. Missing libraries
are reported and never installed. demo runs a synthetic NumPy chain.

```text
copyscope run [--json FILE] [--html FILE] [--strict] [--max-copied-bytes N] SCRIPT [ARGS...]
```

Put flags before SCRIPT. Quote spaces and Unicode filenames in your shell.
The script runs once as __main__ with its directory first on sys.path, in the
current directory. Its stdout stays separate from diagnostics on stderr.
Use trusted scripts only. This is in-process execution, not a sandbox.
Imports may see NumPy already loaded. Scripts that depend on interpreter
startup, sys.orig_argv, process replacement or multiprocessing may differ.

A normal return or SystemExit(0) produces the report. An uncaught exception
or nonzero SystemExit takes precedence and bypasses reporting. Exit 2 means
usage or output error, 4 means strict coverage failure and 3 means the limit
was exceeded, in that order. Use distinct output paths in existing directories.
Files are replaced. An empty report cannot establish zero copies.

Run examples/copy_chain.py for 12288 logical bytes, then examples/optimized.py
for 8192. Both print 523776. Only remove the snapshot if later mutation is
excluded. In the first example, changing x before the cast leaves b intact.
The second example would read the changed data.
