"""AST-based source code inspection.

This module answers questions like: "where was this variable last assigned
before line N?" and "what does this line of code actually look like?" using
static analysis rather than guesswork. It's the mechanism that lets
TraceLens say *"user became None on line 42"* instead of just repeating the
traceback.
"""

from __future__ import annotations

import ast
import linecache
from dataclasses import dataclass, field
from functools import lru_cache


@dataclass
class Assignment:
    variable: str
    lineno: int
    source: str


@dataclass
class SourceInspection:
    """Structural facts about a source file, extracted once and cached."""

    filename: str
    tree: ast.AST | None
    functions: list[str] = field(default_factory=list)
    imports: list[str] = field(default_factory=list)
    assignments: list[Assignment] = field(default_factory=list)


@lru_cache(maxsize=256)
def _parse_file(filename: str) -> ast.AST | None:
    try:
        source = "".join(linecache.getlines(filename))
        if not source:
            return None
        return ast.parse(source, filename=filename)
    except (SyntaxError, ValueError, OSError):
        return None


def get_source_line(filename: str, lineno: int) -> str:
    """Return the stripped source text for a given line, or "" if unavailable."""
    line = linecache.getline(filename, lineno)
    return line.strip()


def inspect_file(filename: str) -> SourceInspection:
    """Parse a file once and extract functions, imports, and assignments."""
    tree = _parse_file(filename)
    inspection = SourceInspection(filename=filename, tree=tree)
    if tree is None:
        return inspection

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            inspection.functions.append(node.name)
        elif isinstance(node, ast.Import):
            inspection.imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            inspection.imports.append(node.module)
        elif isinstance(node, ast.Assign):
            source_line = get_source_line(filename, node.lineno)
            for target in node.targets:
                if isinstance(target, ast.Name):
                    inspection.assignments.append(
                        Assignment(variable=target.id, lineno=node.lineno, source=source_line)
                    )
    return inspection


def find_last_assignment(filename: str, variable: str, before_line: int) -> Assignment | None:
    """Find the most recent assignment of ``variable`` before ``before_line``.

    This is what powers messages like "user became None on line 42 and was
    accessed on line 51" — we walk backward through known assignments in the
    same file until we find the closest one.
    """
    inspection = inspect_file(filename)
    candidates = [
        a for a in inspection.assignments if a.variable == variable and a.lineno < before_line
    ]
    if not candidates:
        return None
    return max(candidates, key=lambda a: a.lineno)


def get_context_lines(filename: str, lineno: int, radius: int = 2) -> list[tuple[int, str]]:
    """Return (line_number, text) pairs surrounding a given line, for display."""
    linecache.checkcache(filename)
    result = []
    for i in range(max(1, lineno - radius), lineno + radius + 1):
        text = linecache.getline(filename, i)
        if text:
            result.append((i, text.rstrip("\n")))
    return result


def extract_attribute_chain(filename: str, lineno: int) -> str | None:
    """Given a line like ``user.profile.name``, return the base variable name.

    Used by the AttributeError analyzer to identify which variable in a
    chained attribute access was actually None/missing.
    """
    tree = _parse_file(filename)
    if tree is None:
        return None
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.lineno == lineno:
            base: ast.expr = node
            while isinstance(base, ast.Attribute):
                base = base.value
            if isinstance(base, ast.Name):
                return base.id
    return None
