from __future__ import annotations

import difflib
import re
import sys
from importlib.metadata import distributions
from traceback import TracebackException

from tracelens.analyzers.base import BaseAnalyzer
from tracelens.models import AnalysisResult, Confidence, RootCause, Suggestion

_MODULE_RE = re.compile(r"No module named '(?P<name>[\w.]+)'")

# Common PyPI-name vs import-name mismatches that trip up beginners.
_KNOWN_ALIASES = {
    "cv2": "opencv-python",
    "sklearn": "scikit-learn",
    "yaml": "PyYAML",
    "bs4": "beautifulsoup4",
    "PIL": "Pillow",
    "dotenv": "python-dotenv",
    "jwt": "PyJWT",
    "attr": "attrs",
}


class ImportErrorAnalyzer(BaseAnalyzer):
    """Explains ImportError/ModuleNotFoundError: distinguishes 'not installed'
    from 'installed under a different PyPI name' from 'likely a typo' from
    'circular import'.
    """

    handles = (ImportError, ModuleNotFoundError)
    name = "import-error"

    def analyze(self, exc: BaseException, tb_exc: TracebackException) -> AnalysisResult:
        message = str(exc)
        match = _MODULE_RE.search(message)
        module_name = match.group("name") if match else getattr(exc, "name", None) or "?"
        top_level = module_name.split(".")[0]

        suggestions: list[Suggestion] = []

        if top_level in _KNOWN_ALIASES:
            pip_name = _KNOWN_ALIASES[top_level]
            summary = (
                f'"{top_level}" is not installed under that import name — '
                f'it is the PyPI package "{pip_name}".'
            )
            suggestions.append(
                Suggestion(
                    title=f"Install the correct package: {pip_name}",
                    explanation=f"pip install {pip_name}",
                    confidence=Confidence.HIGH,
                )
            )
            confidence = Confidence.HIGH
        elif self._looks_like_circular_import(tb_exc):
            summary = (
                f'Importing "{module_name}" triggered a circular import: two modules '
                "are importing each other during initialization."
            )
            suggestions.append(
                Suggestion(
                    title="Break the cycle",
                    explanation=(
                        "Move the shared import inside a function (a local/deferred "
                        "import), or extract the shared code into a third module that "
                        "both sides import from instead of importing each other."
                    ),
                    confidence=Confidence.MEDIUM,
                )
            )
            confidence = Confidence.MEDIUM
        else:
            installed = _installed_top_level_names()
            close = difflib.get_close_matches(top_level, installed, n=1, cutoff=0.75)
            if close:
                summary = f'"{module_name}" is not installed, but "{close[0]}" is — possible typo.'
                suggestions.append(
                    Suggestion(
                        title=f"Did you mean '{close[0]}'?",
                        explanation=f"pip install {close[0]}  # if this is actually what you need",
                        confidence=Confidence.MEDIUM,
                    )
                )
                confidence = Confidence.MEDIUM
            else:
                summary = f'"{module_name}" is not installed in the current environment.'
                suggestions.append(
                    Suggestion(
                        title=f"Install {top_level}",
                        explanation=(
                            f"pip install {top_level}\n"
                            "If it's a local module, confirm it's on sys.path and the "
                            "filename/package name matches exactly (case-sensitive)."
                        ),
                        confidence=Confidence.MEDIUM,
                    )
                )
                confidence = Confidence.LOW

        return AnalysisResult(
            exception_type=type(exc).__name__,
            exception_message=message,
            analyzer_name=self.name,
            root_cause=RootCause(summary=summary, source_variable=module_name),
            suggestions=suggestions,
            confidence=confidence,
        )

    @staticmethod
    def _looks_like_circular_import(tb_exc: TracebackException) -> bool:
        import_frames = [
            f for f in tb_exc.stack if f.name == "<module>" or "import" in (f.line or "")
        ]
        files = [f.filename for f in import_frames]
        return len(files) != len(set(files)) and len(files) > 1


def _installed_top_level_names() -> list[str]:
    names: set[str] = set(sys.stdlib_module_names) if hasattr(sys, "stdlib_module_names") else set()
    try:
        for dist in distributions():
            name = dist.name
            if name:
                names.add(name.replace("-", "_"))
    except Exception:  # noqa: BLE001
        pass
    return list(names)
