"""The analyzer contract.

Every root-cause analyzer — built-in or third-party — implements this
interface. This is intentionally small: two methods. ``can_handle`` decides
whether the analyzer applies, ``analyze`` produces the result. Keeping the
surface area tiny is what makes third-party analyzers easy to write.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from traceback import TracebackException

from tracelens.models import AnalysisResult


class BaseAnalyzer(ABC):
    """Subclass this to add support for a new exception type or pattern."""

    #: Exception types this analyzer knows how to explain. Subclasses should
    #: override this so the registry can route exceptions efficiently.
    handles: tuple[type[BaseException], ...] = (Exception,)

    #: Human-readable name shown in reports.
    name: str = "base"

    def can_handle(self, exc: BaseException, tb_exc: TracebackException) -> bool:
        """Return True if this analyzer should process the given exception.

        Default implementation checks ``handles``; override for custom
        matching logic (e.g. matching on exception message content).
        """
        return isinstance(exc, self.handles)

    @abstractmethod
    def analyze(self, exc: BaseException, tb_exc: TracebackException) -> AnalysisResult:
        """Produce an AnalysisResult explaining the given exception."""
        raise NotImplementedError
