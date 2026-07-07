"""Turn one or more AnalysisResults into a shareable report."""

from __future__ import annotations

import json
from html import escape

from tracelens.models import AnalysisResult

_HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>TraceLens Report</title>
<style>
  body {{ font-family: -apple-system, Segoe UI, sans-serif; max-width: 900px; margin: 2rem auto; color: #1a1a1a; }}
  .result {{ border: 1px solid #e0e0e0; border-radius: 8px; padding: 1.25rem; margin-bottom: 1.25rem; }}
  .exc {{ color: #c0392b; font-weight: 600; font-size: 1.1rem; }}
  .label {{ font-weight: 600; color: #444; margin-top: .75rem; display: block; }}
  .suggestion {{ background: #f7f9fb; border-radius: 6px; padding: .5rem .75rem; margin-top: .5rem; }}
  code, pre {{ background: #f2f2f2; border-radius: 4px; padding: 2px 4px; }}
  pre {{ padding: .75rem; overflow-x: auto; }}
  .confidence-high {{ color: #1e8e3e; }}
  .confidence-medium {{ color: #b8860b; }}
  .confidence-low {{ color: #999; }}
</style>
</head>
<body>
<h1>TraceLens Debug Report</h1>
{body}
</body>
</html>"""


def to_json(results: list[AnalysisResult]) -> str:
    return json.dumps([r.model_dump(mode="json") for r in results], indent=2, default=str)


def to_markdown(results: list[AnalysisResult]) -> str:
    return "\n\n---\n\n".join(r.to_markdown() for r in results)


def to_html(results: list[AnalysisResult]) -> str:
    blocks = []
    for r in results:
        suggestions_html = "".join(
            f'<div class="suggestion"><strong>{escape(s.title)}</strong> '
            f'<span class="confidence-{s.confidence.value}">({s.confidence.value})</span>'
            f"<p>{escape(s.explanation)}</p>"
            + (f"<pre>{escape(s.code_patch)}</pre>" if s.code_patch else "")
            + "</div>"
            for s in r.suggestions
        )
        location = ""
        if r.root_cause.failing_file and r.root_cause.failing_line:
            location = (
                f'<span class="label">Location</span>'
                f"<code>{escape(r.root_cause.failing_file)}:{r.root_cause.failing_line}</code>"
            )
        blocks.append(
            f'<div class="result">'
            f'<div class="exc">{escape(r.exception_type)}: {escape(r.exception_message)}</div>'
            f'<span class="label">Root Cause</span><p>{escape(r.root_cause.summary)}</p>'
            f"{location}"
            f'<span class="label">Suggested Fixes</span>{suggestions_html}'
            f"</div>"
        )
    return _HTML_TEMPLATE.format(body="\n".join(blocks))


def write_report(results: list[AnalysisResult], path: str, fmt: str = "markdown") -> None:
    """Write a report to disk. ``fmt`` is one of markdown, json, html."""
    writers = {"markdown": to_markdown, "json": to_json, "html": to_html}
    if fmt not in writers:
        raise ValueError(f"Unknown report format: {fmt!r}. Choose from {list(writers)}.")
    content = writers[fmt](results)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
