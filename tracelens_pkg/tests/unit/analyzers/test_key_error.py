from __future__ import annotations

from tests.helpers import raise_and_capture
from tracelens.analyzers.builtin.key_error import KeyErrorAnalyzer, suggest_similar_key


def _trigger_key_error() -> None:
    data = {"username": "bob"}
    print(data["password"])  # noqa: T201


def test_detects_missing_key():
    exc, tb_exc = raise_and_capture(_trigger_key_error)
    analyzer = KeyErrorAnalyzer()

    assert analyzer.can_handle(exc, tb_exc)
    result = analyzer.analyze(exc, tb_exc)

    assert result.exception_type == "KeyError"
    assert "password" in result.root_cause.summary
    assert result.root_cause.failing_line is not None
    assert any(".get(" in (s.explanation or "") for s in result.suggestions)


def test_suggest_similar_key_finds_typo():
    assert suggest_similar_key("usernme", ["username", "email"]) == "username"


def test_suggest_similar_key_returns_none_when_no_match():
    assert suggest_similar_key("zzz", ["username", "email"]) is None
