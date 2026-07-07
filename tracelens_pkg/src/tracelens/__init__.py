"""TraceLens: the most developer-friendly runtime debugging library for Python.

Three functions cover almost everyone's needs::

    from tracelens import protect
    protect()                     # auto-analyze every uncaught exception

    from tracelens import explain
    explain(exc)                  # analyze one exception you already caught

    from tracelens import report
    report()                      # get a report of everything seen so far

Everything else — analyzers, the CLI, framework integrations, plugins — is
built on top of these three entry points and the ``AnalysisResult`` model.
"""

from __future__ import annotations

from tracelens.analyzers.registry import plugin
from tracelens.core.config import TraceLensConfig
from tracelens.core.engine import analyze_exception
from tracelens.core.interceptor import (
    _record,
    get_history,
    is_protected,
    protect,
    unprotect,
)
from tracelens.models import AnalysisResult
from tracelens.traceback_tools import render

__version__ = "0.1.0"

__all__ = [
    "protect",
    "unprotect",
    "is_protected",
    "explain",
    "report",
    "plugin",
    "AnalysisResult",
    "TraceLensConfig",
    "analyze_exception",
    "get_history",
    "__version__",
]


def explain(exc: BaseException | None = None, *, print_result: bool = True) -> AnalysisResult:
    """Analyze a single exception and return (and optionally print) the result.

    Use this inside an ``except`` block for exceptions you're already
    catching and handling yourself, without installing the global hook.

    Example
    -------
    >>> try:
    ...     risky_call()
    ... except Exception as e:
    ...     tracelens.explain(e)
    ...     raise
    """
    if exc is None:
        import sys

        _, exc_value, _ = sys.exc_info()
        if exc_value is None:
            raise RuntimeError(
                "explain() called with no exception argument and no active "
                "exception being handled. Pass the exception explicitly: "
                "explain(e)."
            )
        exc = exc_value

    result = analyze_exception(exc)
    _record(result)
    if print_result:
        render(result)
    return result


def report(fmt: str = "markdown", path: str | None = None) -> str:
    """Return (and optionally write) a report covering every exception seen
    so far in this process, via ``protect()`` and/or ``explain()``.

    ``fmt`` is one of "markdown", "json", "html".
    """
    from tracelens.reports import to_html, to_json, to_markdown

    history = get_history()
    writers = {"markdown": to_markdown, "json": to_json, "html": to_html}
    if fmt not in writers:
        raise ValueError(f"Unknown format {fmt!r}; choose from {list(writers)}.")
    content = writers[fmt](history)
    if path:
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
    return content
