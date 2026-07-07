from __future__ import annotations

import re
from traceback import TracebackException

from tracelens.analyzers.base import BaseAnalyzer
from tracelens.ast_tools import extract_attribute_chain, find_last_assignment, get_source_line
from tracelens.models import AnalysisResult, Confidence, RootCause, Suggestion

_NONE_ATTR_RE = re.compile(r"'NoneType' object has no attribute '(?P<attr>\w+)'")
_GENERIC_ATTR_RE = re.compile(r"'(?P<type>\w+)' object has no attribute '(?P<attr>\w+)'")


class AttributeErrorAnalyzer(BaseAnalyzer):
    """Explains AttributeError, with special-cased handling for the classic
    'NoneType has no attribute X' failure — usually a value that was expected
    to be an object but is actually None (a failed lookup, an unreturned
    function, or a default value that was never overridden).
    """

    handles = (AttributeError,)
    name = "attribute-error"

    def analyze(self, exc: BaseException, tb_exc: TracebackException) -> AnalysisResult:
        message = str(exc)
        frame = tb_exc.stack[-1] if tb_exc.stack else None
        filename = frame.filename if frame else "<unknown>"
        lineno = frame.lineno if frame and frame.lineno else 0
        code_line = (frame.line or get_source_line(filename, lineno)) if frame else ""

        none_match = _NONE_ATTR_RE.search(message)
        variable = extract_attribute_chain(filename, lineno) if lineno else None

        if none_match:
            attr = none_match.group("attr")
            assignment = find_last_assignment(filename, variable, lineno) if variable else None

            if assignment:
                summary = (
                    f'Variable "{variable}" became None on line {assignment.lineno} '
                    f"and its attribute `.{attr}` was accessed on line {lineno}."
                )
                chain = [
                    f"Line {assignment.lineno}: {assignment.source}",
                    f"Line {lineno}: {code_line}",
                ]
            else:
                summary = (
                    f'"{variable or "a value"}" is None where an object with '
                    f"a `.{attr}` attribute was expected, at line {lineno}."
                )
                chain = [f"Line {lineno}: {code_line}"] if code_line else []

            suggestions = [
                Suggestion(
                    title="Add a None-check before attribute access",
                    explanation=(
                        f"Guard the access so the code short-circuits or supplies a "
                        f"default when `{variable or 'the value'}` is None."
                    ),
                    code_patch=(
                        (
                            f"- {code_line.strip()}\n"
                            f"+ if {variable or 'value'} is not None:\n"
                            f"+     {code_line.strip()}"
                        )
                        if code_line
                        else None
                    ),
                    confidence=Confidence.HIGH,
                ),
                Suggestion(
                    title="Trace why the value is None",
                    explanation=(
                        f'Check the function or lookup that produced "{variable}" — a '
                        "common cause is a dict.get(), a query that returned no rows, "
                        "or a function with an implicit `return None`."
                    ),
                    confidence=Confidence.MEDIUM,
                ),
            ]
            confidence = Confidence.HIGH if assignment else Confidence.MEDIUM
        else:
            generic_match = _GENERIC_ATTR_RE.search(message)
            attr = generic_match.group("attr") if generic_match else "?"
            obj_type = generic_match.group("type") if generic_match else "object"
            summary = (
                f"A `{obj_type}` object was accessed with `.{attr}`, which it doesn't "
                f"define, at line {lineno}."
            )
            chain = [f"Line {lineno}: {code_line}"] if code_line else []
            suggestions = [
                Suggestion(
                    title=f"Check the `{obj_type}` type's actual interface",
                    explanation=(
                        f"`{obj_type}` has no `.{attr}` attribute. This is often a typo, "
                        "or the wrong object was passed in (e.g. a class instance instead "
                        "of a dict, or the un-awaited return value of an async function)."
                    ),
                    confidence=Confidence.MEDIUM,
                )
            ]
            confidence = Confidence.MEDIUM

        return AnalysisResult(
            exception_type=type(exc).__name__,
            exception_message=message,
            analyzer_name=self.name,
            root_cause=RootCause(
                summary=summary,
                failing_line=lineno,
                failing_file=filename,
                source_variable=variable,
                propagation_chain=chain,
            ),
            suggestions=suggestions,
            confidence=confidence,
        )
