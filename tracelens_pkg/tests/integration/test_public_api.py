from __future__ import annotations

import json
import subprocess
import sys

from tracelens import explain, get_history, is_protected, protect, report, unprotect
from tracelens.core import interceptor


def test_explain_without_protect():
    try:
        raise KeyError("missing")
    except KeyError as exc:
        result = explain(exc, print_result=False)
    assert result.exception_type == "KeyError"
    assert "missing" in result.root_cause.summary


def test_explain_populates_history():
    interceptor._history.clear()
    try:
        raise ValueError("oops")
    except ValueError as exc:
        explain(exc, print_result=False)
    history = get_history()
    assert len(history) >= 1
    assert history[-1].exception_type == "ValueError"


def test_protect_installs_and_uninstalls_excepthook():
    assert is_protected() is False
    protect(use_rich=False)
    assert is_protected() is True
    unprotect()
    assert is_protected() is False


def test_report_json_is_valid_json():
    interceptor._history.clear()
    try:
        raise TypeError("bad type")
    except TypeError as exc:
        explain(exc, print_result=False)
    output = report(fmt="json")
    parsed = json.loads(output)
    assert isinstance(parsed, list)
    assert parsed[-1]["exception_type"] == "TypeError"


def test_report_rejects_unknown_format():
    import pytest

    with pytest.raises(ValueError):
        report(fmt="yaml")


def test_protect_end_to_end_subprocess():
    """Full integration test: run a real script with protect() enabled in a
    subprocess and confirm TraceLens output appears alongside the original
    traceback, and the process still exits non-zero.
    """
    script = (
        "import sys; sys.path.insert(0, %r)\n"
        "from tracelens import protect\n"
        "protect(use_rich=False)\n"
        "d = {}\n"
        "print(d['missing'])\n"
    ) % "src"
    result = subprocess.run(
        [sys.executable, "-c", script],
        capture_output=True,
        text=True,
        cwd="/home/claude/tracelens_pkg",
    )
    assert result.returncode == 1
    assert "TraceLens" in result.stderr
    assert "KeyError" in result.stderr
    assert "Traceback (most recent call last)" in result.stderr
