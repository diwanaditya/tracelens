"""Render enhanced, human-readable tracebacks to the terminal.

Uses ``rich`` when available for syntax highlighting and panels; falls back
to a clean plain-text rendering if rich isn't installed. Nothing in
TraceLens's core logic depends on rich being present — it's purely a
presentation layer.
"""

from __future__ import annotations

from tracelens.models import AnalysisResult

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.syntax import Syntax
    from rich.text import Text

    _HAS_RICH = True
except ImportError:  # pragma: no cover - exercised in envs without rich
    _HAS_RICH = False


def render(result: AnalysisResult, use_rich: bool = True) -> None:
    """Print an AnalysisResult to the terminal, prettified if rich is available."""
    if use_rich and _HAS_RICH:
        _render_rich(result)
    else:
        import sys

        print(_render_plain(result), file=sys.stderr)


def _render_rich(result: AnalysisResult) -> None:
    console = Console(stderr=True)
    header = Text(f"{result.exception_type}", style="bold red")
    header.append(f": {result.exception_message}", style="red")

    body = Text()
    body.append("Root Cause\n", style="bold yellow")
    body.append(f"{result.root_cause.summary}\n\n")

    if result.root_cause.failing_file and result.root_cause.failing_line:
        body.append(
            f"Location: {result.root_cause.failing_file}:{result.root_cause.failing_line}\n\n",
            style="dim",
        )

    if result.suggestions:
        body.append("Suggested Fixes\n", style="bold green")
        for i, s in enumerate(result.suggestions, 1):
            body.append(f"{i}. ", style="bold")
            body.append(f"{s.title}", style="bold cyan")
            body.append(f"  ({s.confidence.value} confidence)\n", style="dim")
            body.append(f"   {s.explanation}\n")

    console.print(Panel(body, title=header, border_style="red", expand=False))

    for s in result.suggestions:
        if s.code_patch:
            console.print(Syntax(s.code_patch, "diff", theme="ansi_dark", word_wrap=True))


def _render_plain(result: AnalysisResult) -> str:
    lines = [
        f"TraceLens: {result.exception_type}: {result.exception_message}",
        "-" * 60,
        "Root Cause:",
        f"  {result.root_cause.summary}",
    ]
    if result.root_cause.failing_file and result.root_cause.failing_line:
        lines.append(
            f"  Location: {result.root_cause.failing_file}:{result.root_cause.failing_line}"
        )
    if result.suggestions:
        lines.append("\nSuggested Fixes:")
        for i, s in enumerate(result.suggestions, 1):
            lines.append(f"  {i}. {s.title} ({s.confidence.value} confidence)")
            lines.append(f"     {s.explanation}")
            if s.code_patch:
                lines.append(f"     Patch:\n{s.code_patch}")
    lines.append("-" * 60)
    return "\n".join(lines)
