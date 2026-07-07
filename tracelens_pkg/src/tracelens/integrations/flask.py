"""Flask integration.

Usage
-----
    from flask import Flask
    from tracelens.integrations.flask import install

    app = Flask(__name__)
    install(app)
"""

from __future__ import annotations

from typing import Any

from tracelens.core.engine import analyze_exception
from tracelens.traceback_tools import render


def install(app: Any) -> None:
    """Register a TraceLens error handler on a Flask app instance."""

    @app.errorhandler(Exception)  # type: ignore[untyped-decorator]
    def _tracelens_handler(exc: Exception):  # type: ignore[no-untyped-def]
        result = analyze_exception(exc)
        render(result)
        raise exc
