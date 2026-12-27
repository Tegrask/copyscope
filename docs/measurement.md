# Storage evidence

`overlap(left, right)` compares addressed bytes while both objects are live.
It makes no causal claim. Separate includes empty intersections. Shared means
the byte set of one side is contained in the other. Partial means an intersection
with incomplete or unproven containment. Unknown means unsupported or inconclusive.
These are virtual ranges per device. Independent mappings of the same file may
still affect each other. Object arrays describe reference slots only.

The fast path checks dense intervals including reversed and broadcast strides.
Small irregular cases use exact byte sets. Large NumPy cases use
[np.shares_memory](https://numpy.org/doc/stable/reference/generated/numpy.shares_memory.html)
with a 512-step work budget. Metadata never includes pointer values.

## NumPy tracing

Use `with copyscope.trace() as report:` around the code. Automatic calls are
np.array, asarray, copy, reshape and transpose looked up during tracing.
For native methods use `report.call(x.astype, "float32")` or
`report.call(operator.getitem, x, index)`. Basic indexing can share storage.
Advanced indexing can gather into separate storage. Explicit np.add and
np.multiply are computations. Other arithmetic and source creation such as
arange are outside the hooks. Only ordinary arrays and memmaps are supported.

Report.events contains frozen records in completion order. Identity and parent
links require the same live object, verified with a weak reference. Shape and
strides are in elements and bytes respectively. Offsets are bytes from the
reachable array root. Known conversions require storage evidence. Unknown
events have no invented estimate. Totals sum confirmed logical destination
bytes once, including transfers. Cast and transfer totals can overlap.
These numbers do not measure peak RAM, physical traffic or possible savings.

Hooks temporarily replace module attributes. Earlier aliases, native syntax,
subprocesses and new threads without an active context escape observation.
Async tasks inherit the active context. Nested traces each see a call once.
A call inside another measured conversion belongs to the outer operation.
Code checking function identity, custom array dispatch, compiled graphs,
concurrent module patching and concurrent mutation are unsupported.

## Enforcing budgets

`with cs.budget(max_copied_bytes=4096, strict=True) as report:` accepts equality.
A nonnegative integer sets the inclusive limit. None disables it.
BudgetExceeded follows a successful block only. Strict mode on budget or trace
raises CoverageError for zero events or unknown operations before checking
the limit. Invisible calls cannot be detected by strict mode.

## Reports

report.show() writes the ten largest events and totals to stderr.
report.to_dict(), report.write_json(path) and report.write_html(path) expose
the whole stream. [Schema v1](report.schema.json) distinguishes empty,
incomplete and observed sessions. Empty totals are bookkeeping only.
The offline HTML file uses embedded data, no remote resources and text nodes.
Select a source link to clear filters and jump to the producing event.
Reports include basenames and line numbers. Review filenames before sharing.

Non-native numeric byte order is retained in dtype labels. Structured field
names are suppressed. Structured-to-structured field changes are outside the
dtype breakdown. For empty results there are no addressed bytes to compare.
