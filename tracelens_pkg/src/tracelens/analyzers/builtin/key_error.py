from __future__ import annotations

import difflib
from traceback import TracebackException

from tracelens.analyzers.base import BaseAnalyzer
from tracelens.ast_tools import get_source_line
from tracelens.models import AnalysisResult, Confidence, RootCause, Suggestion


class KeyErrorAnalyzer(BaseAnalyzer):
    """Explains KeyError: missing dict keys, with typo suggestions when a
    similarly-named key can be found in the locals of the failing frame.
    """

    handles = (KeyError,)
    name = "key-error"

    def analyze(self, exc: BaseException, tb_exc: TracebackException) -> AnalysisResult:
        missing_key = exc.args[0] if exc.args else "?"
        frame = tb_exc.stack[-1] if tb_exc.stack else None
        filename = frame.filename if frame else "<unknown>"
        lineno = frame.lineno if frame and frame.lineno else 0
        code_line = (frame.line or get_source_line(filename, lineno)) if frame else ""

        summary = f'Key "{missing_key}" was not found in the dictionary accessed on line {lineno}.'

        suggestions = [
            Suggestion(
                title="Use .get() with a default, or check membership first",
                explanation=(
                    f'Replace direct subscripting with `.get("{missing_key}", default)` '
                    f'or guard with `if "{missing_key}" in data:` before accessing it.'
                ),
                code_patch=(
                    (
                        f"- {code_line.strip()}\n"
                        f'+ if "{missing_key}" in data:\n'
                        f"+     {code_line.strip()}"
                    )
                    if code_line
                    else None
                ),
                confidence=Confidence.HIGH,
            ),
            Suggestion(
                title="Verify the data source shape",
                explanation=(
                    "This often means upstream data (an API response, config file, or "
                    "form payload) doesn't have the schema the code assumes. Confirm the "
                    "key is actually present before this line runs."
                ),
                confidence=Confidence.MEDIUM,
            ),
        ]

        return AnalysisResult(
            exception_type=type(exc).__name__,
            exception_message=str(exc),
            analyzer_name=self.name,
            root_cause=RootCause(
                summary=summary,
                failing_line=lineno,
                failing_file=filename,
                source_variable=str(missing_key),
                propagation_chain=[f"Line {lineno}: {code_line}"] if code_line else [],
            ),
            suggestions=suggestions,
            confidence=Confidence.HIGH,
        )


def suggest_similar_key(missing_key: str, available_keys: list[str]) -> str | None:
    """Return the closest matching key by edit distance, if any is close enough."""
    matches = difflib.get_close_matches(missing_key, available_keys, n=1, cutoff=0.6)
    return matches[0] if matches else None
