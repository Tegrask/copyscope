from collections.abc import Iterator
from contextlib import contextmanager

from .trace import Report, trace


class BudgetExceeded(RuntimeError):
    """Confirmed destination bytes exceeded the inclusive limit."""


def validate(limit: int | None) -> None:
    if limit is not None and (type(limit) is not int or limit < 0):
        raise ValueError("max_copied_bytes must be a nonnegative integer")


def check(report: Report, limit: int | None) -> None:
    if limit is not None and report.copied_bytes > limit:
        raise BudgetExceeded(f"Budget exceeded ({report.copied_bytes} > {limit} logical bytes)")


@contextmanager
def budget(*, max_copied_bytes: int | None = None, strict: bool = False) -> Iterator[Report]:
    validate(max_copied_bytes)
    with trace(strict=strict) as report:
        yield report
    check(report, max_copied_bytes)
