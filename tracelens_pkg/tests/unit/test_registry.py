from __future__ import annotations

from traceback import TracebackException

from tracelens.analyzers.base import BaseAnalyzer
from tracelens.analyzers.registry import AnalyzerRegistry
from tracelens.models import AnalysisResult, RootCause


class _AlwaysHandlesValueError(BaseAnalyzer):
    handles = (ValueError,)
    name = "test-value-error"

    def analyze(self, exc, tb_exc) -> AnalysisResult:
        return AnalysisResult(
            exception_type="ValueError",
            exception_message=str(exc),
            analyzer_name=self.name,
            root_cause=RootCause(summary="test"),
        )


class _BrokenAnalyzer(BaseAnalyzer):
    handles = (ValueError,)
    name = "broken"

    def can_handle(self, exc, tb_exc) -> bool:
        raise RuntimeError("boom")

    def analyze(self, exc, tb_exc) -> AnalysisResult:
        raise RuntimeError("should never be called")


def _make_value_error() -> tuple[BaseException, TracebackException]:
    try:
        raise ValueError("bad value")
    except ValueError as exc:
        return exc, TracebackException.from_exception(exc)


def test_registry_finds_matching_analyzer():
    registry = AnalyzerRegistry()
    registry.register(_AlwaysHandlesValueError())

    exc, tb_exc = _make_value_error()
    analyzer = registry.find_analyzer(exc, tb_exc)

    assert analyzer is not None
    assert analyzer.name == "test-value-error"


def test_registry_returns_none_when_nothing_matches():
    registry = AnalyzerRegistry()
    exc, tb_exc = _make_value_error()
    assert registry.find_analyzer(exc, tb_exc) is None


def test_registry_prefers_later_registered_analyzer():
    registry = AnalyzerRegistry()
    registry.register(_AlwaysHandlesValueError())

    class _Override(BaseAnalyzer):
        handles = (ValueError,)
        name = "override"

        def analyze(self, exc, tb_exc) -> AnalysisResult:
            return AnalysisResult(
                exception_type="ValueError",
                exception_message=str(exc),
                analyzer_name=self.name,
                root_cause=RootCause(summary="overridden"),
            )

    registry.register(_Override())
    exc, tb_exc = _make_value_error()
    analyzer = registry.find_analyzer(exc, tb_exc)
    assert analyzer.name == "override"


def test_registry_survives_broken_analyzer():
    """A plugin whose can_handle() raises must never break other analyzers."""
    registry = AnalyzerRegistry()
    registry.register(_AlwaysHandlesValueError())
    registry.register(_BrokenAnalyzer())

    exc, tb_exc = _make_value_error()
    analyzer = registry.find_analyzer(exc, tb_exc)

    assert analyzer is not None
    assert analyzer.name == "test-value-error"


def test_plugin_decorator_registers_class():
    import tracelens
    from tracelens.analyzers.registry import registry as global_registry

    before = len(global_registry.all())

    @tracelens.plugin
    class MyPlugin(BaseAnalyzer):
        handles = (KeyError,)
        name = "my-plugin"

        def analyze(self, exc, tb_exc) -> AnalysisResult:
            return AnalysisResult(
                exception_type="KeyError",
                exception_message=str(exc),
                analyzer_name=self.name,
                root_cause=RootCause(summary="from plugin"),
            )

    assert len(global_registry.all()) == before + 1
