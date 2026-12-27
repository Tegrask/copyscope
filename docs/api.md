# Python API

Import the installed package as `import copyscope as cs`.

| Entry | Contract |
| --- | --- |
| cs.trace(*, strict=False) | Context manager returning a new Report. Recording stops at exit. |
| cs.budget(*, max_copied_bytes=None, strict=False) | Same with an inclusive integer ceiling. Negative limits, booleans and non-integers raise ValueError. |
| cs.overlap(left, right) | Compare already existing storage without inferring causality. Returns shared, partial, separate or unknown. |
| report.call(fn, /, *args, **kwargs) | Call once in the active context, preserve result or exception and record a successful conversion. Passing a bound native method includes its receiver. |
| report.events | Completed events in order. Treat this list as read-only. |
| report.copied_bytes | Sum of confirmed logical destination bytes for copies, casts and transfers. Excludes unknown sizes. |
| report.cast_bytes, report.transfer_bytes | Overlapping subsets. A cross-device cast contributes once to the total. |
| report.gaps | Count of observed unknown operations. Also check for an empty event list. |
| report.show() | Compact summary on stderr. |
| report.to_dict() | JSON-compatible report data, including tuples serialized as arrays by JSON. |
| report.write_json(path), report.write_html(path) | Write UTF-8 files. Existing targets are overwritten. |

cs.BudgetExceeded and cs.CoverageError derive from RuntimeError. The latter
indicates a strict trace with unknown operations or no events. Neither masks
an exception leaving the block. The APIs return the original objects and
do not replay a workload. A failed operation produces no destination event.

An event has a trace-local id, API, operation, storage verdict, source and
target descriptions, file basename, line, copied_bytes or None, cast flag,
reason, parent event id or None, and conditional advice. A parent means the
same live object was last observed as that event's result. It does not imply
unchanged contents. No estimates are currently emitted.

For explicit calls pass a recognized function or bound method directly.
Wrapping a pipeline in a lambda hides its internal conversions. Use trace
around the pipeline instead. Native operators and unsupported functions
are only visible when explicitly called and may be reported as unknown.
See [the adapter notes](adapters.md) and [storage evidence](measurement.md).
