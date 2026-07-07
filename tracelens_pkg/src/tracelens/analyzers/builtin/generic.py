from __future__ import annotations

from traceback import TracebackException

from tracelens.analyzers.base import BaseAnalyzer
from tracelens.ast_tools import get_source_line
from tracelens.models import AnalysisResult, Confidence, RootCause, Suggestion

# Short, specific advice for exception types that don't need a full dedicated
# analyzer but still benefit from a pointed suggestion instead of nothing.
_HINTS: dict[str, str] = {
    "ZeroDivisionError": "Guard the division with `if denominator != 0:` or use a safe-divide helper.",
    "FileNotFoundError": "Check the path is correct and relative to the process's actual working "
    "directory, not the script's directory — use `Path(__file__).parent / ...` if it should be.",
    "PermissionError": "Check file/directory permissions and that the process user has the "
    "required access. On managed hosting, this is often a read-only filesystem.",
    "ConnectionError": "The remote host was unreachable or refused the connection — check the "
    "URL/port, network policy, and whether the service is actually running.",
    "AssertionError": "The asserted condition was False at runtime. Log the values involved just "
    "before the assertion to see what diverged from the expectation.",
    "RuntimeError": "This is a generic runtime failure — read the message closely, it usually "
    "names the specific invariant that was violated.",
    "NameError": "A name was used before it was defined/imported in this scope — check for a "
    "missing import, a typo, or a variable defined only inside a conditional branch.",
    "ValueError": "A value had the right type but an invalid value — check the exact value being "
    "passed at the failing line against what the function expects.",
}


class GenericAnalyzer(BaseAnalyzer):
    """Fallback for any built-in exception without a dedicated analyzer.
    Ensures TraceLens always returns *something* useful, never a blank result.
    """

    handles = (Exception,)
    name = "generic"

    def analyze(self, exc: BaseException, tb_exc: TracebackException) -> AnalysisResult:
        exc_type = type(exc).__name__
        message = str(exc)
        frame = tb_exc.stack[-1] if tb_exc.stack else None
        filename = frame.filename if frame else "<unknown>"
        lineno = frame.lineno if frame and frame.lineno else 0
        code_line = (frame.line or get_source_line(filename, lineno)) if frame else ""

        summary = (
            f"{exc_type} raised on line {lineno}: {message}" if lineno else f"{exc_type}: {message}"
        )

        suggestions = []
        if hint := _HINTS.get(exc_type):
            suggestions.append(
                Suggestion(title="Likely fix", explanation=hint, confidence=Confidence.MEDIUM)
            )
        suggestions.append(
            Suggestion(
                title="Add a plugin for this pattern",
                explanation=(
                    f"TraceLens doesn't have a specialized analyzer for {exc_type} yet — "
                    "write one with @tracelens.plugin and it'll be picked up automatically "
                    "for everyone who installs it."
                ),
                confidence=Confidence.LOW,
            )
        )

        return AnalysisResult(
            exception_type=exc_type,
            exception_message=message,
            analyzer_name=self.name,
            root_cause=RootCause(
                summary=summary,
                failing_line=lineno or None,
                failing_file=filename if lineno else None,
                propagation_chain=[f"Line {lineno}: {code_line}"] if code_line else [],
            ),
            suggestions=suggestions,
            confidence=Confidence.LOW,
        )
