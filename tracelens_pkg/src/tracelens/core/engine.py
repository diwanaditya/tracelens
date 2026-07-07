"""The engine that turns a raw exception into an AnalysisResult.

This is the single place that ties together: analyzer selection (registry),
runtime capture (snapshot), and the result model. Everything else — the
excepthook, the CLI, framework middlewares — is a thin wrapper around
``analyze_exception``.
"""

from __future__ import annotations

from traceback import TracebackException

from tracelens.analyzers import registry
from tracelens.models import AnalysisResult
from tracelens.runtime import capture_snapshot


def analyze_exception(exc: BaseException, capture_runtime: bool = True) -> AnalysisResult:
    """Run TraceLens's full analysis pipeline against a live exception.

    ``exc`` must still have its ``__traceback__`` attached (i.e. this should
    be called from inside an ``except`` block, or from ``sys.excepthook``
    before the traceback is discarded).
    """
    tb_exc = TracebackException.from_exception(exc)
    analyzer = registry.find_analyzer(exc, tb_exc)

    if analyzer is None:
        # Should not happen — GenericAnalyzer.handles == (Exception,) covers
        # everything — but never let analysis itself raise.
        from tracelens.analyzers.builtin.generic import GenericAnalyzer

        analyzer = GenericAnalyzer()

    result = analyzer.analyze(exc, tb_exc)

    if capture_runtime:
        try:
            result.snapshot = capture_snapshot(exc, tb_exc)
        except Exception:  # noqa: BLE001 - diagnostics must never crash the host app
            pass

    return result
