"""Capture local/global variable state and environment info at failure time.

Values are repr()'d and truncated defensively — this is diagnostic output
that may end up in logs or shared reports, so we never assume it's safe to
serialize arbitrary objects at full size, and we avoid capturing anything
that looks like a secret.
"""

from __future__ import annotations

import platform
import sys
from traceback import TracebackException

from tracelens.models import RuntimeSnapshot, StackFrameInfo

_MAX_REPR_LENGTH = 200
_SENSITIVE_NAME_HINTS = ("password", "secret", "token", "api_key", "apikey", "auth", "credential")


def _safe_repr(name: str, value: object) -> str:
    lowered = name.lower()
    if any(hint in lowered for hint in _SENSITIVE_NAME_HINTS):
        return "<redacted>"
    try:
        text = repr(value)
    except Exception:  # noqa: BLE001 - a broken __repr__ must not crash diagnostics
        return f"<unreprable {type(value).__name__}>"
    if len(text) > _MAX_REPR_LENGTH:
        text = text[:_MAX_REPR_LENGTH] + "...(truncated)"
    return text


def capture_snapshot(exc: BaseException, tb_exc: TracebackException) -> RuntimeSnapshot:
    """Build a RuntimeSnapshot from a live exception's traceback frames.

    Note: this must be called while the exception's traceback is still
    alive (i.e. inside an ``except`` block or from ``sys.excepthook``),
    since Python discards frame locals once the traceback is garbage
    collected.
    """
    frames: list[StackFrameInfo] = []
    tb = exc.__traceback__
    while tb is not None:
        frame = tb.tb_frame
        local_snapshot = {k: _safe_repr(k, v) for k, v in list(frame.f_locals.items())[:25]}
        frames.append(
            StackFrameInfo(
                filename=frame.f_code.co_filename,
                lineno=tb.tb_lineno,
                function=frame.f_code.co_name,
                locals_snapshot=local_snapshot,
            )
        )
        tb = tb.tb_next

    return RuntimeSnapshot(
        frames=frames,
        exception_type=type(exc).__name__,
        exception_message=str(exc),
        environment={
            "python_version": platform.python_version(),
            "platform": platform.platform(),
            "executable": sys.executable,
        },
    )
