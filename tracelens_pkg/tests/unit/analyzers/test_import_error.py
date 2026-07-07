from __future__ import annotations

from traceback import TracebackException

from tracelens.analyzers.builtin.import_error import ImportErrorAnalyzer


def _module_not_found(name: str) -> tuple[BaseException, TracebackException]:
    try:
        raise ModuleNotFoundError(f"No module named '{name}'", name=name)
    except ModuleNotFoundError as exc:
        return exc, TracebackException.from_exception(exc)


def test_known_alias_suggests_correct_pypi_name():
    exc, tb_exc = _module_not_found("cv2")
    analyzer = ImportErrorAnalyzer()

    assert analyzer.can_handle(exc, tb_exc)
    result = analyzer.analyze(exc, tb_exc)

    assert "opencv-python" in result.root_cause.summary
    assert any("opencv-python" in s.explanation for s in result.suggestions)


def test_unknown_module_falls_back_to_pip_install_suggestion():
    exc, tb_exc = _module_not_found("some_totally_made_up_pkg_xyz")
    analyzer = ImportErrorAnalyzer()
    result = analyzer.analyze(exc, tb_exc)

    assert "some_totally_made_up_pkg_xyz" in result.root_cause.summary
    assert any("pip install" in s.explanation for s in result.suggestions)


def test_handles_import_error_too():
    try:
        raise ImportError("No module named 'yaml'")
    except ImportError as exc:
        tb_exc = TracebackException.from_exception(exc)
        analyzer = ImportErrorAnalyzer()
        assert analyzer.can_handle(exc, tb_exc)
