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
