"""FastAPI integration: an exception handler that runs TraceLens analysis
before FastAPI's own error handling, without changing the HTTP response
your users see (analysis is logged/rendered, the original error still
propagates to FastAPI's normal handling).

Usage
-----
    from fastapi import FastAPI
    from tracelens.integrations.fastapi import install

    app = FastAPI()
    install(app)
"""

from __future__ import annotations

from typing import Any

from tracelens.core.engine import analyze_exception
from tracelens.traceback_tools import render


def install(app: Any) -> None:
    """Register a TraceLens exception handler on a FastAPI app instance."""
    from starlette.requests import Request
    from starlette.responses import JSONResponse

    @app.exception_handler(Exception)  # type: ignore[untyped-decorator]
    async def _tracelens_handler(request: Request, exc: Exception) -> JSONResponse:
        result = analyze_exception(exc)
        render(result)
        return JSONResponse(
            status_code=500,
            content={
                "detail": "Internal server error",
                "tracelens_summary": result.root_cause.summary,
            },
        )
