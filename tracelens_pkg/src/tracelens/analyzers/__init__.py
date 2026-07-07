from tracelens.analyzers.base import BaseAnalyzer
from tracelens.analyzers.registry import AnalyzerRegistry, plugin, registry

__all__ = ["BaseAnalyzer", "AnalyzerRegistry", "plugin", "registry"]


def _bootstrap() -> None:
    """Register built-in analyzers and discover third-party plugins."""
    from tracelens.analyzers.builtin import BUILTIN_ANALYZERS

    if not registry.all():
        for cls in BUILTIN_ANALYZERS:
            registry.register(cls())  # type: ignore[abstract]
        registry.load_entry_points()


_bootstrap()
