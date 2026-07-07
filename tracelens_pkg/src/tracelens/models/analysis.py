"""Core data models used throughout TraceLens.

These models are the shared contract between analyzers, fixers, the CLI,
and report generators. Every analyzer returns an ``AnalysisResult``, which
makes the whole system pluggable: anything downstream only needs to know
about this one shape.
"""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class Confidence(str, Enum):
    """How sure an analyzer is about its diagnosis."""

    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class StackFrameInfo(BaseModel):
    """A single frame in the call stack at the time of failure."""

    filename: str
    lineno: int
    function: str
    code_line: str | None = None
    locals_snapshot: dict[str, str] = Field(default_factory=dict)


class RuntimeSnapshot(BaseModel):
    """Captured runtime context at the moment an exception was raised."""

    frames: list[StackFrameInfo] = Field(default_factory=list)
    exception_type: str = ""
    exception_message: str = ""
    environment: dict[str, str] = Field(default_factory=dict)


class Suggestion(BaseModel):
    """A single ranked fix suggestion."""

    title: str
    explanation: str
    code_patch: str | None = None
    confidence: Confidence = Confidence.MEDIUM


class RootCause(BaseModel):
    """The analyzer's best explanation of *why* the failure happened."""

    summary: str
    failing_line: int | None = None
    failing_file: str | None = None
    source_variable: str | None = None
    propagation_chain: list[str] = Field(default_factory=list)


class AnalysisResult(BaseModel):
    """The full output of running TraceLens against an exception."""

    exception_type: str
    exception_message: str
    analyzer_name: str
    root_cause: RootCause
    suggestions: list[Suggestion] = Field(default_factory=list)
    confidence: Confidence = Confidence.MEDIUM
    snapshot: RuntimeSnapshot | None = None
    extra: dict[str, Any] = Field(default_factory=dict)

    def to_markdown(self) -> str:
        lines = [
            f"## {self.exception_type}: {self.exception_message}",
            "",
            f"**Root Cause:** {self.root_cause.summary}",
            "",
        ]
        if self.root_cause.failing_file:
            lines.append(
                f"**Location:** `{self.root_cause.failing_file}:" f"{self.root_cause.failing_line}`"
            )
        if self.root_cause.propagation_chain:
            lines.append("\n**Propagation chain:**")
            for step in self.root_cause.propagation_chain:
                lines.append(f"- {step}")
        if self.suggestions:
            lines.append("\n**Suggested Fixes:**")
            for i, s in enumerate(self.suggestions, 1):
                lines.append(f"{i}. **{s.title}** ({s.confidence.value} confidence)")
                lines.append(f"   {s.explanation}")
                if s.code_patch:
                    lines.append(f"\n```diff\n{s.code_patch}\n```")
        return "\n".join(lines)
