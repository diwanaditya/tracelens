from __future__ import annotations

from tests.helpers import raise_and_capture
from tracelens.analyzers.builtin.attribute_error import AttributeErrorAnalyzer
from tracelens.models import Confidence


def _trigger_none_attribute_error() -> None:
    def get_user():
        return None

    user = get_user()
    print(user.name)  # noqa: T201


def test_detects_none_attribute_access():
    exc, tb_exc = raise_and_capture(_trigger_none_attribute_error)
    analyzer = AttributeErrorAnalyzer()

    assert analyzer.can_handle(exc, tb_exc)
    result = analyzer.analyze(exc, tb_exc)

    assert result.exception_type == "AttributeError"
    assert "user" in result.root_cause.summary
    assert "None" in result.root_cause.summary
    assert result.root_cause.failing_line is not None
    assert result.confidence in (Confidence.HIGH, Confidence.MEDIUM)
    assert any("None" in s.explanation or "check" in s.title.lower() for s in result.suggestions)


def _trigger_generic_attribute_error() -> None:
    class Foo:
        pass

    Foo().bar  # noqa: B018


def test_generic_attribute_error_still_produces_result():
    exc, tb_exc = raise_and_capture(_trigger_generic_attribute_error)
    analyzer = AttributeErrorAnalyzer()
    result = analyzer.analyze(exc, tb_exc)

    assert result.exception_type == "AttributeError"
    assert "bar" in result.root_cause.summary
    assert len(result.suggestions) >= 1


def test_can_handle_rejects_other_exceptions():
    analyzer = AttributeErrorAnalyzer()

    def trigger():
        raise ValueError("nope")

    exc, tb_exc = raise_and_capture(trigger)
    assert analyzer.can_handle(exc, tb_exc) is False
