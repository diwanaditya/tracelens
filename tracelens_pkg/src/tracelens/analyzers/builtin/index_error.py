from __future__ import annotations

from traceback import TracebackException

from tracelens.analyzers.base import BaseAnalyzer
from tracelens.ast_tools import get_source_line
from tracelens.models import AnalysisResult, Confidence, RootCause, Suggestion


class IndexErrorAnalyzer(BaseAnalyzer):
    """Explains IndexError: out-of-range list/tuple access, most often an
    off-by-one, an empty-sequence assumption, or a loop bound mismatch.
    """

    handles = (IndexError,)
    name = "index-error"

    def analyze(self, exc: BaseException, tb_exc: TracebackException) -> AnalysisResult:
        frame = tb_exc.stack[-1] if tb_exc.stack else None
        filename = frame.filename if frame else "<unknown>"
        lineno = frame.lineno if frame and frame.lineno else 0
        code_line = (frame.line or get_source_line(filename, lineno)) if frame else ""

        summary = (
            f"A sequence was indexed out of range on line {lineno} — most likely "
            "the sequence was empty or shorter than the code assumed."
        )

        suggestions = [
            Suggestion(
                title="Check the sequence length before indexing",
                explanation=(
                    "Guard with `if len(seq) > index:` or use slicing (`seq[index:index+1]`), "
                    "which returns an empty list instead of raising."
                ),
                code_patch=(
                    (
                        f"- {code_line.strip()}\n"
                        f"+ if len(seq) > index:\n"
                        f"+     {code_line.strip()}"
                    )
                    if code_line
                    else None
                ),
                confidence=Confidence.MEDIUM,
            ),
            Suggestion(
                title="Trace where the sequence is populated",
                explanation=(
                    "If this is inside a loop, check the loop bounds against the actual "
                    "collection size — a common cause is using a stale length or a "
                    "hardcoded constant."
                ),
                confidence=Confidence.LOW,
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
                propagation_chain=[f"Line {lineno}: {code_line}"] if code_line else [],
            ),
            suggestions=suggestions,
            confidence=Confidence.MEDIUM,
        )
