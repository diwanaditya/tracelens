from __future__ import annotations

import sys

import pytest

from tracelens.core import interceptor


@pytest.fixture(autouse=True)
def _reset_excepthook():
    """Ensure tests never leak a modified sys.excepthook into other tests."""
    original = sys.excepthook
    yield
    sys.excepthook = original
    interceptor._installed = False
