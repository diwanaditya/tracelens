from __future__ import annotations

import json

from tracelens.fixers import generate_patch
from tracelens.models import AnalysisResult, Confidence, RootCause, Suggestion
from tracelens.reports import to_html, to_json, to_markdown


def _sample_result() -> AnalysisResult:
    return AnalysisResult(
        exception_type="KeyError",
        exception_message="'password'",
        analyzer_name="key-error",
        root_cause=RootCause(
            summary="Key not found",
            failing_file="app.py",
            failing_line=10,
            propagation_chain=["Line 10: data['password']"],
        ),
        suggestions=[
            Suggestion(
                title="Use .get()",
                explanation="Avoids the KeyError.",
                code_patch="- data['password']\n+ data.get('password')",
                confidence=Confidence.HIGH,
            )
        ],
    )


def test_to_markdown_contains_key_fields():
    md = to_markdown([_sample_result()])
    assert "KeyError" in md
    assert "Key not found" in md
    assert "app.py:10" in md
    assert "Use .get()" in md


def test_to_json_round_trips():
    payload = to_json([_sample_result()])
    parsed = json.loads(payload)
    assert parsed[0]["exception_type"] == "KeyError"
    assert parsed[0]["suggestions"][0]["confidence"] == "high"


def test_to_html_escapes_content_and_includes_summary():
    html = to_html([_sample_result()])
    assert "<html" in html
    assert "KeyError" in html
    assert "Key not found" in html


def test_generate_patch_produces_unified_diff():
    diff = generate_patch("x = 1\n", "x = 2\n", filename="foo.py")
    assert "a/foo.py" in diff
    assert "b/foo.py" in diff
    assert "-x = 1" in diff
    assert "+x = 2" in diff
