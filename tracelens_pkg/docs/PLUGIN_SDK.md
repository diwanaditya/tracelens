# TraceLens Plugin SDK

TraceLens's entire feature set — every built-in analyzer included — is built
on one interface: `BaseAnalyzer`. This document covers both ways to extend it.

## The interface

```python
from abc import ABC, abstractmethod
from traceback import TracebackException
from tracelens.models import AnalysisResult

class BaseAnalyzer(ABC):
    handles: tuple[type[BaseException], ...] = (Exception,)
    name: str = "base"

    def can_handle(self, exc: BaseException, tb_exc: TracebackException) -> bool:
        return isinstance(exc, self.handles)

    @abstractmethod
    def analyze(self, exc: BaseException, tb_exc: TracebackException) -> AnalysisResult:
        ...
```

- `handles` is a fast default filter; override `can_handle` for anything
  more specific (matching on message content, on a specific library's
  exception subclass, on frame contents, etc).
- `analyze` must return an `AnalysisResult` — see `tracelens.models` for the
  full shape (`RootCause`, `Suggestion`, `Confidence`).
- Analyzers **must not raise**. The registry catches exceptions defensively,
  but a well-behaved analyzer degrades to a generic message rather than
  propagating an internal error.

## Option A: register in-process with `@tracelens.plugin`

Good for app-specific or quick, local analyzers:

```python
import tracelens
from tracelens.analyzers.base import BaseAnalyzer
from tracelens.models import AnalysisResult, RootCause, Suggestion

@tracelens.plugin
class RedisConnectionAnalyzer(BaseAnalyzer):
    handles = (ConnectionError,)
    name = "redis-connection"

    def can_handle(self, exc, tb_exc) -> bool:
        return "redis" in str(exc).lower()

    def analyze(self, exc, tb_exc) -> AnalysisResult:
        return AnalysisResult(
            exception_type=type(exc).__name__,
            exception_message=str(exc),
            analyzer_name=self.name,
            root_cause=RootCause(summary="Could not reach the Redis server."),
            suggestions=[
                Suggestion(
                    title="Check REDIS_URL and that the service is running",
                    explanation="Confirm host/port/auth and that Redis is reachable from this network.",
                )
            ],
        )
```

Call this anywhere before the exception occurs (module import time is fine).
Analyzers registered later are checked first, so you can override built-in
behavior for your app's specific needs.

## Option B: publish an installable plugin package

Good for sharing an analyzer with the community (e.g. "SQLAlchemy session
errors", "Celery task retries", "boto3 credential errors").

1. In your package's `pyproject.toml`, declare an entry point:

   ```toml
   [project.entry-points."tracelens.plugins"]
   sqlalchemy-analyzer = "tracelens_sqlalchemy.analyzers:SessionErrorAnalyzer"
   ```

2. `SessionErrorAnalyzer` is a normal `BaseAnalyzer` subclass — no special
   base class or registration call needed. TraceLens discovers it via
   `importlib.metadata.entry_points(group="tracelens.plugins")` the first
   time analysis runs.

3. Users install it alongside TraceLens:

   ```bash
   pip install tracelens tracelens-sqlalchemy
   ```

   and it's active automatically — no code changes needed on their end.
   This is the zero-configuration promise extending to the ecosystem, not
   just the core.

## Testing your analyzer

Always trigger the *real* exception rather than constructing one by hand —
`TracebackException.from_exception` needs a live traceback to extract frame
info, and hand-built exceptions won't have one attached correctly:

```python
from traceback import TracebackException

def test_my_analyzer():
    try:
        raise MyLibraryError("something specific")
    except MyLibraryError as exc:
        tb_exc = TracebackException.from_exception(exc)
        result = MyAnalyzer().analyze(exc, tb_exc)
        assert "expected phrase" in result.root_cause.summary
```
