# TraceLens

**The most developer-friendly runtime debugging library for Python.**

TraceLens automatically analyzes exceptions, tracebacks, import failures, and
common coding mistakes, and tells you the *root cause* and a *ranked list of
fixes* — not just the raw traceback you already had.

It is **not** an AI framework. TraceLens works through AST analysis, traceback
inspection, runtime introspection, and pattern matching. It has zero required
external services, zero network calls, and a fast, lightweight core.

```
pip install tracelens
```

## 30-second example

```python
from tracelens import protect

protect()

def get_user(user_id):
    return db.find(user_id)  # returns None if not found

user = get_user(999)
print(user.name)
```

```
TraceLens: AttributeError: 'NoneType' object has no attribute 'name'
------------------------------------------------------------
Root Cause:
  Variable "user" became None on line 7 and its attribute `.name`
  was accessed on line 9.
  Location: app.py:9

Suggested Fixes:
  1. Add a None-check before attribute access (high confidence)
     Guard the access so the code short-circuits or supplies a
     default when `user` is None.
  2. Trace why the value is None (medium confidence)
     Check the function or lookup that produced "user" — a common
     cause is a dict.get(), a query that returned no rows, or a
     function with an implicit `return None`.
------------------------------------------------------------
Traceback (most recent call last):
  ...
AttributeError: 'NoneType' object has no attribute 'name'
```

TraceLens never hides or swallows your original traceback — it prints its
analysis *and* lets Python's normal error handling continue exactly as before.

## Three functions cover almost everyone's needs

```python
from tracelens import protect
protect()                 # auto-analyze every uncaught exception, zero config

from tracelens import explain
explain(exc)               # analyze one exception you already caught

from tracelens import report
report()                   # markdown/json/html report of everything seen so far
```

## CLI

```bash
tracelens run app.py          # run a script with protection enabled
tracelens inspect app.py      # statically check imports for missing deps
tracelens report --format json -o report.json
tracelens analyze crash.log   # best-effort analysis of a saved log
```

## Framework integrations

```python
# FastAPI
from tracelens.integrations.fastapi import install
install(app)

# Flask
from tracelens.integrations.flask import install
install(app)

# Django — settings.py
MIDDLEWARE = [..., "tracelens.integrations.django.TraceLensMiddleware"]
```

## What TraceLens analyzes today

| Exception | What it explains |
|---|---|
| `AttributeError` | Traces which variable became `None` and where, via AST-based assignment tracking |
| `KeyError` | Missing dict keys, with fix suggestions (`.get()`, membership checks) |
| `IndexError` | Out-of-range access, off-by-one hints |
| `TypeError` | None-called/subscripted, operand type mismatches, wrong arg counts |
| `ImportError` / `ModuleNotFoundError` | Not-installed vs. wrong-PyPI-name vs. typo vs. circular import |
| Everything else | A generic analyzer with per-type hints, so you always get *something* useful |

This list is intentionally a starting point, not a ceiling — see
[Writing a plugin](#writing-a-plugin) below.

## Writing a plugin

Every analyzer is a small class with two methods. Anyone can add support for
a new failure pattern without touching TraceLens's source:

```python
import tracelens
from tracelens.analyzers.base import BaseAnalyzer
from tracelens.models import AnalysisResult, RootCause, Suggestion

@tracelens.plugin
class DjangoQuerySetAnalyzer(BaseAnalyzer):
    handles = (Exception,)  # or a specific exception type
    name = "django-queryset-does-not-exist"

    def can_handle(self, exc, tb_exc) -> bool:
        return type(exc).__name__ == "DoesNotExist"

    def analyze(self, exc, tb_exc) -> AnalysisResult:
        return AnalysisResult(
            exception_type=type(exc).__name__,
            exception_message=str(exc),
            analyzer_name=self.name,
            root_cause=RootCause(summary="A Django queryset lookup found no matching row."),
            suggestions=[
                Suggestion(title="Use .filter().first()", explanation="Returns None instead of raising.")
            ],
        )
```

You can also publish an analyzer as an installable package via a
`tracelens.plugins` entry point — see [PLUGIN_SDK.md](docs/PLUGIN_SDK.md).

## Design principles

1. **Zero configuration.** `protect()` with no arguments just works.
2. **Lightweight.** No required network calls, no external services, fast startup.
3. **Framework agnostic.** Plain scripts, FastAPI, Flask, Django, Streamlit, Jupyter, Celery, CLIs.
4. **Never hides your error.** TraceLens augments the traceback; it never swallows it.
5. **Extensible by design.** The analyzer registry is the whole plugin system — no special API to learn.

## Contributing

Contributions are very welcome — new analyzers are the single highest-value
thing this project needs. See [CONTRIBUTING.md](CONTRIBUTING.md) and
[docs/PLUGIN_SDK.md](docs/PLUGIN_SDK.md) to get started; a new analyzer for a
common failure pattern is usually a ~50-line PR.

## License

MIT — see [LICENSE](LICENSE).
