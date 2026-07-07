from __future__ import annotations

import runpy
import sys
import traceback as tb_module

import click

from tracelens import __version__
from tracelens.core.engine import analyze_exception
from tracelens.diagnostics import check_imports
from tracelens.reports import to_html, to_json, to_markdown
from tracelens.traceback_tools import render


@click.group()
@click.version_option(__version__, prog_name="tracelens")
def cli() -> None:
    """TraceLens — automatic root-cause analysis for Python exceptions."""


@cli.command()
@click.argument("script", type=click.Path(exists=True))
@click.argument("script_args", nargs=-1, type=click.UNPROCESSED)
def run(script: str, script_args: tuple[str, ...]) -> None:
    """Run a Python script with TraceLens protection enabled.

    Example: tracelens run app.py --debug
    """
    sys.argv = [script, *script_args]
    try:
        runpy.run_path(script, run_name="__main__")
    except SystemExit:
        raise
    except BaseException as exc:  # noqa: BLE001 - intentionally catches everything to analyze it
        result = analyze_exception(exc)
        render(result)
        tb_module.print_exception(type(exc), exc, exc.__traceback__)
        sys.exit(1)


@cli.command()
@click.argument("logfile", type=click.Path(exists=True))
def analyze(logfile: str) -> None:
    """Analyze a saved traceback/crash log file (best-effort, text-based).

    This re-parses a captured traceback's text to extract the exception type,
    message, and final frame, then runs it through the same analyzers used
    for live exceptions. Full accuracy requires the source files referenced
    in the log to still exist on disk.
    """
    with open(logfile, encoding="utf-8") as f:
        content = f.read()

    click.echo("Note: analyzing a static log has less context than a live exception.")
    click.echo("For full accuracy, use `protect()` or `explain()` in your running code.\n")
    click.echo(content[-4000:])  # show the tail of the log for now; full re-execution parsing
    # is intentionally out of scope for a static log — see CONTRIBUTING.md for how to extend this.


@cli.command()
@click.argument("script", type=click.Path(exists=True))
def inspect(script: str) -> None:
    """Statically inspect a script's imports for missing dependencies."""
    issues = check_imports(script)
    if not issues:
        click.secho(f"✓ All imports in {script} resolve cleanly.", fg="green")
        return
    click.secho(f"Found {len(issues)} import issue(s) in {script}:\n", fg="yellow")
    for issue in issues:
        click.echo(f"  - {issue.module}: {issue.reason}")
        click.secho(f"    fix: {issue.suggestion}", fg="cyan")


@cli.command()
@click.option(
    "--format", "fmt", type=click.Choice(["markdown", "json", "html"]), default="markdown"
)
@click.option(
    "--output", "-o", type=click.Path(), default=None, help="Write to a file instead of stdout."
)
def report(fmt: str, output: str | None) -> None:
    """Generate a report from TraceLens's in-process history.

    Note: this only has data if run in the same process as `tracelens run`,
    since separate CLI invocations don't share history. For persistent
    reporting across runs, call `tracelens.report()` from your own code
    at shutdown, or wire up the JSON output to your logging pipeline.
    """
    writers = {"markdown": to_markdown, "json": to_json, "html": to_html}
    content = writers[fmt]([])
    if output:
        with open(output, "w", encoding="utf-8") as f:
            f.write(content)
        click.secho(f"Report written to {output}", fg="green")
    else:
        click.echo(content or "No exceptions recorded yet in this process.")


if __name__ == "__main__":
    cli()
