# Candidate work and pre-implementation test matrix

Start from an empty local repository on feature/copyscope-0.1.0. No remote configured.
Work down this matrix. Commit bodies record completed checks.

| Stage | Required checks | Failure or boundary |
| --- | --- | --- |
| Package | Windows CPython 3.11–3.14, installed version, lazy imports | minimal NumPy, missing adapters |
| Storage | independent byte sets, strides, offsets, mmap, broadcast, weak references | partial, empty, object, bounded cost |
| Trace | reference chain and randomized variants, call, alias, reentry, threads, async | exceptions, cleanup, unknown, no events, strict and byte budgets |
| pandas | homogeneous, mixed, nullable, CoW, requested copy | read-only, indirect storage |
| Arrow | primitive, sliced, bitmap, chunks, NumPy round trip | partial buffers, zero-copy refusal |
| Torch | constructors, views, casts, mutations, autograd, transfer round trip | negative strides, device availability |
| Outputs | schema, privacy, totals, sort and filter in browser | hostile names, long/empty report, I/O errors |
| Runner | script parity, imports, argv, streams, status, budget precedence | interruption, spaces, Unicode |
| Examples | all CPU examples, GPU when available, independent mutation checks | absent optional packages |
| Quality | pytest, Hypothesis, Ruff, mypy, branch coverage, time and memory | quantify gaps, retained buffers |
| Release rehearsal | read-only CI, archives, isolated installs, uninstall, acceptance with/without wheel | invalid checksum, fresh evidence, external platforms |

Owner acceptance and publication are separate future decisions.

## Implementation status

The authenticated GitHub CLI located the existing private repository.
The feature branch includes its original MIT license and baseline files.
The package, adapters, reports, CLI, examples, browser check, coverage gate,
benchmarks, artifact rehearsal and Windows acceptance are implemented.
The CPU matrix has passed locally. Recheck the final commit, hosted jobs,
GPU runtime and build hashes for handoff. Keep binary evidence outside Git.
Owner acceptance and explicit release approval remain pending.
