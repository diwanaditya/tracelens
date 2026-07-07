from __future__ import annotations

from tests.helpers import raise_and_capture
from tracelens.analyzers.builtin.index_error import IndexErrorAnalyzer
from tracelens.analyzers.builtin.type_error import TypeErrorAnalyzer


def _trigger_index_error() -> None:
    items: list[int] = []
    print(items[0])  # noqa: T201


def test_index_error_analyzer():
    exc, tb_exc = raise_and_capture(_trigger_index_error)
    analyzer = IndexErrorAnalyzer()
    assert analyzer.can_handle(exc, tb_exc)
    result = analyzer.analyze(exc, tb_exc)
    assert result.exception_type == "IndexError"
    assert result.root_cause.failing_line is not None


def _trigger_none_call() -> None:
    fn = None
    fn()  # type: ignore[misc]


def test_type_error_none_not_callable():
    exc, tb_exc = raise_and_capture(_trigger_none_call)
    analyzer = TypeErrorAnalyzer()
    assert analyzer.can_handle(exc, tb_exc)
    result = analyzer.analyze(exc, tb_exc)
    assert "None" in result.root_cause.summary
    assert result.confidence.value == "high"


def _trigger_unsupported_operand() -> None:
    "5" + 5  # type: ignore[operator]  # noqa: B018


def test_type_error_unsupported_operand():
    exc, tb_exc = raise_and_capture(_trigger_unsupported_operand)
    analyzer = TypeErrorAnalyzer()
    result = analyzer.analyze(exc, tb_exc)
    assert "str" in result.root_cause.summary or "int" in result.root_cause.summary
