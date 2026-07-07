from __future__ import annotations

from traceback import TracebackException
from typing import Callable


def raise_and_capture(fn: Callable[[], None]) -> tuple[BaseException, TracebackException]:
    """Run ``fn`` (expected to raise) and return (exception, TracebackException)
    with a real, live traceback — mirroring how analyzers are actually invoked.
    """
    try:
        fn()
    except BaseException as exc:  # noqa: BLE001
        return exc, TracebackException.from_exception(exc)
    raise AssertionError("Expected fn() to raise, but it didn't.")
