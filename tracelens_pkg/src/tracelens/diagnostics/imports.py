"""Standalone import/dependency diagnostics, usable outside exception handling.

This powers ``tracelens inspect app.py`` and ``tracelens analyze`` for
import-shaped problems: it can check a file's imports against what's
actually installed without needing to run the file (or trigger the error)
at all.
"""

from __future__ import annotations

import importlib.util
import sys
from dataclasses import dataclass

from tracelens.ast_tools import inspect_file


@dataclass
class ImportIssue:
    module: str
    reason: str
    suggestion: str


def check_imports(filename: str) -> list[ImportIssue]:
    """Statically check every import in a file and report which are missing."""
    inspection = inspect_file(filename)
    issues: list[ImportIssue] = []
    seen: set[str] = set()

    for module_name in inspection.imports:
        top_level = module_name.split(".")[0]
        if top_level in seen:
            continue
        seen.add(top_level)

        if top_level in sys.stdlib_module_names if hasattr(sys, "stdlib_module_names") else False:
            continue

        try:
            spec = importlib.util.find_spec(top_level)
        except (ImportError, ModuleNotFoundError, ValueError):
            spec = None

        if spec is None:
            issues.append(
                ImportIssue(
                    module=top_level,
                    reason="not installed in the current environment",
                    suggestion=f"pip install {top_level}",
                )
            )
    return issues
