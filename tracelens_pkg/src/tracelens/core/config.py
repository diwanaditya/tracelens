from __future__ import annotations

from pydantic import BaseModel


class TraceLensConfig(BaseModel):
    """Runtime configuration for ``protect()``.

    All fields have sane defaults so zero-config usage (``protect()`` with
    no arguments) just works.
    """

    capture_runtime: bool = True
    use_rich: bool = True
    reraise: bool = True
    """Whether to re-raise the exception after analysis (so the process still
    exits non-zero / the debugger still triggers), or swallow it."""
    history_size: int = 50
    """How many past AnalysisResults to keep in memory for report()/CLI use."""


#: The active, process-wide config, set by protect().
current_config = TraceLensConfig()
