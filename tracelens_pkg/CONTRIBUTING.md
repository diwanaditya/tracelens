# Contributing to TraceLens

TraceLens grows almost entirely through new **analyzers** — small classes
that know how to explain one specific failure pattern. If you've ever spent
20 minutes figuring out why a Django queryset raised `DoesNotExist`, or why
a specific library raises a cryptic error in a specific situation, that's a
perfect first contribution.

## Setup

```bash
git clone https://github.com/tracelens/tracelens.git
cd tracelens
pip install -e ".[dev]"
pytest
```

## Adding an analyzer (the most valuable contribution)

1. Create a file under `src/tracelens/analyzers/builtin/` (or, for
   library-specific analyzers like "SQLAlchemy session errors", consider a
   standalone plugin package instead — see `docs/PLUGIN_SDK.md`).
2. Subclass `BaseAnalyzer`:

   ```python
   from tracelens.analyzers.base import BaseAnalyzer
   from tracelens.models import AnalysisResult, RootCause, Suggestion

   class MyAnalyzer(BaseAnalyzer):
       handles = (SomeExceptionType,)
       name = "my-analyzer"

       def analyze(self, exc, tb_exc) -> AnalysisResult:
           ...
   ```
3. Register it in `src/tracelens/analyzers/builtin/__init__.py`'s
   `BUILTIN_ANALYZERS` list.
4. Add tests under `tests/unit/analyzers/test_my_analyzer.py` — at minimum,
   trigger the real exception (don't just construct one by hand) and assert
   on the resulting `AnalysisResult`.
5. Run `ruff check .`, `black --check .`, `mypy src`, and `pytest` before
   opening a PR.

## What makes a good analyzer

- **Specific over generic.** "KeyError in a dict" is already covered;
  "KeyError from a Django `request.POST`" with a tailored suggestion is a
  great new analyzer.
- **Confidence-honest.** Use `Confidence.HIGH` only when you're pattern
  matching something unambiguous (a specific message shape); use `MEDIUM`/
  `LOW` for best-guess heuristics.
- **Never crash the host app.** Analyzers run inside exception handling
  paths — wrap anything that could itself raise (parsing, introspection) in
  a `try/except` that degrades gracefully.
- **No network calls, no required LLM.** Keep the core deterministic and
  instant. LLM-powered extensions are welcome as separate opt-in plugins.

## Code style

- Python 3.9+ compatible, fully type-hinted.
- Formatted with `black`, linted with `ruff`, type-checked with `mypy --strict`.
- Public functions get a docstring explaining *why*, not just *what*.

## Reporting bugs / requesting analyzers

Open an issue with the exception type, a minimal repro, and (if you know it)
what root cause/fix you'd want TraceLens to surface. "Here's the traceback I
wish TraceLens explained" issues are extremely useful even without a PR.
