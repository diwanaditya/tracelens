"""Generate unified diffs for suggested fixes.

Analyzers already produce ad-hoc patches inline; this module exists so the
CLI's ``inspect``/``analyze`` commands and third-party fixers can turn any
before/after source pair into a consistent, standard unified diff instead of
each analyzer hand-rolling its own diff format.
"""

from __future__ import annotations

import difflib


def generate_patch(
    original: str,
    modified: str,
    filename: str = "file.py",
) -> str:
    """Return a unified diff string between two versions of a source snippet."""
    original_lines = original.splitlines(keepends=True)
    modified_lines = modified.splitlines(keepends=True)
    diff = difflib.unified_diff(
        original_lines,
        modified_lines,
        fromfile=f"a/{filename}",
        tofile=f"b/{filename}",
    )
    return "".join(diff)
