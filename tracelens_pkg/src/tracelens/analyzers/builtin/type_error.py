from __future__ import annotations

import re
from traceback import TracebackException

from tracelens.analyzers.base import BaseAnalyzer
from tracelens.ast_tools import get_source_line
from tracelens.models import AnalysisResult, Confidence, RootCause, Suggestion

_ARG_COUNT_RE = re.compile(r"(?P<func>\w+)\(\) (takes|missing) (?P<detail>.+)")
_NONE_CALL_RE = re.compile(r"'NoneType' object is not (?P<kind>callable|subscriptable|iterable)")
_UNSUPPORTED_OP_RE = re.compile(
    r"unsupported operand type\(s\) for (?P<op>\S+): '(?P<a>\w+)' and '(?P<b>\w+)'"
)


class TypeErrorAnalyzer(BaseAnalyzer):
    """Explains TypeError across its most common shapes: wrong argument
    counts, calling/subscripting None, and incompatible operand types.
    """

    handles = (TypeError,)
    name = "type-error"

    def analyze(self, exc: BaseException, tb_exc: TracebackException) -> AnalysisResult:
        message = str(exc)
        frame = tb_exc.stack[-1] if tb_exc.stack else None
        filename = frame.filename if frame else "<unknown>"
        lineno = frame.lineno if frame and frame.lineno else 0
        code_line = (frame.line or get_source_line(filename, lineno)) if frame else ""

        if match := _NONE_CALL_RE.search(message):
            kind = match.group("kind")
            summary = (
                f"A value that is None was used as if it were {kind} on line {lineno}. "
                "This is usually a function that returned None implicitly, or a "
                "variable never assigned before use."
            )
            suggestions = [
                Suggestion(
                    title="Confirm the value isn't None before this operation",
                    explanation=(
                        f"Add a None check, or trace back to why the value that should be "
                        f"{'a callable' if kind == 'callable' else 'a container'} is None."
                    ),
                    confidence=Confidence.HIGH,
                )
            ]
            confidence = Confidence.HIGH
        elif match := _UNSUPPORTED_OP_RE.search(message):
            op, a, b = match.group("op"), match.group("a"), match.group("b")
            summary = (
                f"Tried to use `{op}` between a `{a}` and a `{b}` on line {lineno} — "
                "these types don't support that operation."
            )
            suggestions = [
                Suggestion(
                    title=f"Convert one side to match ({a} <-> {b})",
                    explanation=(
                        f"Explicitly cast, e.g. `{a}(value)` or `{b}(value)`, or check "
                        "upstream why the types differ from what's expected (a common "
                        "cause: reading a number from a form/env var as a string)."
                    ),
                    confidence=Confidence.HIGH,
                )
            ]
            confidence = Confidence.HIGH
        elif match := _ARG_COUNT_RE.search(message):
            func = match.group("func")
            summary = f"`{func}()` was called with the wrong number of arguments on line {lineno}."
            suggestions = [
                Suggestion(
                    title=f"Check {func}()'s signature",
                    explanation=(
                        "Compare the call site against the function definition — a "
                        "common cause is a missing/extra positional argument, or a "
                        "`self`/`cls` mismatch on a method called as a plain function."
                    ),
                    confidence=Confidence.HIGH,
                )
            ]
            confidence = Confidence.HIGH
        else:
            summary = f"A type mismatch occurred on line {lineno}: {message}"
            suggestions = [
                Suggestion(
                    title="Inspect the values involved",
                    explanation=(
                        "Print or log the type() of each operand at this line to confirm "
                        "what's actually being passed in versus what's expected."
                    ),
                    confidence=Confidence.LOW,
                )
            ]
            confidence = Confidence.LOW

        return AnalysisResult(
            exception_type=type(exc).__name__,
            exception_message=message,
            analyzer_name=self.name,
            root_cause=RootCause(
                summary=summary,
                failing_line=lineno,
                failing_file=filename,
                propagation_chain=[f"Line {lineno}: {code_line}"] if code_line else [],
            ),
            suggestions=suggestions,
            confidence=confidence,
        )
