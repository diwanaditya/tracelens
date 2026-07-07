"""The analyzer registry: TraceLens's plugin system.

Third parties add support for new failure patterns without touching
TraceLens's source by either:

1. Decorating a class with ``@tracelens.plugin`` in their own code, or
2. Publishing a package that declares an entry point under the
   ``tracelens.plugins`` group in their ``pyproject.toml``:

   [project.entry-points."tracelens.plugins"]
   my_analyzer = "my_package.analyzers:MyDjangoQuerysetAnalyzer"

Both paths converge on the same ``AnalyzerRegistry``.
"""

from __future__ import annotations

import logging
from importlib.metadata import entry_points
from traceback import TracebackException

from tracelens.analyzers.base import BaseAnalyzer

logger = logging.getLogger("tracelens.plugins")

_ENTRY_POINT_GROUP = "tracelens.plugins"


class AnalyzerRegistry:
    """Holds every known analyzer, built-in and third-party, in priority order."""

    def __init__(self) -> None:
        self._analyzers: list[BaseAnalyzer] = []
        self._loaded_entry_points = False

    def register(self, analyzer: BaseAnalyzer) -> None:
        self._analyzers.append(analyzer)

    def register_class(self, cls: type[BaseAnalyzer]) -> type[BaseAnalyzer]:
        """Instantiate and register an analyzer class. Used as a decorator."""
        try:
            self.register(cls())
        except Exception:  # noqa: BLE001 - a broken plugin must never crash the host app
            logger.exception("Failed to instantiate analyzer %s", cls)
        return cls

    def load_entry_points(self) -> None:
        """Discover and register analyzers published by installed packages."""
        if self._loaded_entry_points:
            return
        self._loaded_entry_points = True
        try:
            eps = entry_points(group=_ENTRY_POINT_GROUP)
        except Exception:  # noqa: BLE001
            logger.exception("Failed to query entry points")
            return
        for ep in eps:
            try:
                analyzer_cls = ep.load()
                self.register(analyzer_cls())
            except Exception:  # noqa: BLE001 - never let a bad plugin break startup
                logger.exception("Failed to load TraceLens plugin '%s'", ep.name)

    def find_analyzer(self, exc: BaseException, tb_exc: TracebackException) -> BaseAnalyzer | None:
        """Return the first (highest priority) analyzer that can handle ``exc``.

        Analyzers registered later (e.g. user plugins) are checked first, so
        third-party analyzers can override built-in behavior.
        """
        for analyzer in reversed(self._analyzers):
            try:
                if analyzer.can_handle(exc, tb_exc):
                    return analyzer
            except Exception:  # noqa: BLE001
                logger.exception("Analyzer %s raised during can_handle", analyzer.name)
        return None

    def all(self) -> list[BaseAnalyzer]:
        return list(self._analyzers)


#: The process-wide registry. Importing this module and calling
#: ``registry.register(...)`` is all a plugin needs to do.
registry = AnalyzerRegistry()


def plugin(cls: type[BaseAnalyzer]) -> type[BaseAnalyzer]:
    """Decorator: ``@tracelens.plugin`` registers a custom analyzer class.

    Example
    -------
    >>> import tracelens
    >>> from tracelens.analyzers.base import BaseAnalyzer
    >>>
    >>> @tracelens.plugin
    ... class MyAnalyzer(BaseAnalyzer):
    ...     handles = (ValueError,)
    ...     name = "my-custom-analyzer"
    ...
    ...     def analyze(self, exc, tb_exc):
    ...         ...
    """
    return registry.register_class(cls)
