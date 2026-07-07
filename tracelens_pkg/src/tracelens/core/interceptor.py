"""Installs TraceLens as the process's exception handler.

``protect()`` replaces ``sys.excepthook`` so *any* uncaught exception in the
program gets analyzed automatically — this is what makes zero-config usage
possible. It also keeps an in-memory history so ``report()`` and the CLI's
``tracelens report`` can work without any extra setup.
"""

from __future__ import annotations

import sys
from collections import deque
from types import TracebackType

from tracelens.core.config import current_config
from tracelens.core.engine import analyze_exception
from tracelens.models import AnalysisResult
from tracelens.traceback_tools import render

_original_excepthook = sys.excepthook
_installed = False
_history: deque[AnalysisResult] = deque(maxlen=50)


def _excepthook(
    exc_type: type[BaseException], exc_value: BaseException, tb: TracebackType | None
) -> None:
    try:
        result = analyze_exception(exc_value, capture_runtime=current_config.capture_runtime)
        _history.append(result)
        render(result, use_rich=current_config.use_rich)
    except Exception:  # noqa: BLE001 - TraceLens must never hide the real error
        pass
    finally:
        # Always show the original traceback too — TraceLens augments, never hides.
        _original_excepthook(exc_type, exc_value, tb)


def protect(
    *,
    capture_runtime: bool = True,
    use_rich: bool = True,
    history_size: int = 50,
) -> None:
    """Install TraceLens as the global exception handler. Call once, at startup.

    Example
    -------
    >>> from tracelens import protect
    >>> protect()
    """
    global _installed, _history
    current_config.capture_runtime = capture_runtime
    current_config.use_rich = use_rich
    current_config.history_size = history_size
    _history = deque(_history, maxlen=history_size)

    if not _installed:
        sys.excepthook = _excepthook
        _installed = True


def unprotect() -> None:
    """Restore the original ``sys.excepthook``. Mostly useful for tests."""
    global _installed
    sys.excepthook = _original_excepthook
    _installed = False


def is_protected() -> bool:
    return _installed


def get_history() -> list[AnalysisResult]:
    """Return every AnalysisResult captured so far, oldest first."""
    return list(_history)


def _record(result: AnalysisResult) -> None:
    """Internal: used by explain() to also feed the history/report system."""
    _history.append(result)
