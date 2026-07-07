"""Django integration: middleware that analyzes unhandled view exceptions.

Usage
-----
    # settings.py
    MIDDLEWARE = [
        ...,
        "tracelens.integrations.django.TraceLensMiddleware",
    ]
"""

from __future__ import annotations

from typing import Any, Callable

from tracelens.core.engine import analyze_exception
from tracelens.traceback_tools import render


class TraceLensMiddleware:
    def __init__(self, get_response: Callable[[Any], Any]) -> None:
        self.get_response = get_response

    def __call__(self, request: Any) -> Any:
        return self.get_response(request)

    def process_exception(self, request: Any, exception: Exception) -> None:
        result = analyze_exception(exception)
        render(result)
        return None  # let Django continue its normal exception handling
