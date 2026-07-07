from __future__ import annotations

import textwrap

from tracelens.ast_tools import find_last_assignment, inspect_file
from tracelens.diagnostics import check_imports


def test_inspect_file_finds_assignments_and_imports(tmp_path):
    source = textwrap.dedent("""
        import os
        from collections import OrderedDict

        def get_user():
            return None

        user = get_user()
        print(user)
        """)
    f = tmp_path / "sample.py"
    f.write_text(source)

    inspection = inspect_file(str(f))
    assert "os" in inspection.imports
    assert "collections" in inspection.imports
    assert "get_user" in inspection.functions
    assert any(a.variable == "user" for a in inspection.assignments)


def test_find_last_assignment_locates_correct_line(tmp_path):
    source = textwrap.dedent("""
        user = None
        user = get_user()
        print(user.name)
        """)
    f = tmp_path / "sample2.py"
    f.write_text(source)

    assignment = find_last_assignment(str(f), "user", before_line=4)
    assert assignment is not None
    assert assignment.lineno == 3


def test_check_imports_flags_missing_module(tmp_path):
    f = tmp_path / "bad_imports.py"
    f.write_text("import totally_fake_module_xyz\n")

    issues = check_imports(str(f))
    assert len(issues) == 1
    assert issues[0].module == "totally_fake_module_xyz"
    assert "pip install" in issues[0].suggestion


def test_check_imports_clean_file(tmp_path):
    f = tmp_path / "good_imports.py"
    f.write_text("import os\nimport sys\n")

    issues = check_imports(str(f))
    assert issues == []
