import textwrap
from el.linter import lint_source


def test_warn_on_empty_finally_block():
    src = textwrap.dedent(
        """
        try:
            do()
        finally:
            pass
        """
    )
    diags = lint_source(src, filename="t.el")
    codes = [d.code for d in diags]
    assert "L3035" in codes


def test_no_warn_when_finally_has_real_stmt():
    src = textwrap.dedent(
        """
        try:
            do()
        finally:
            pass
            cleanup()
        """
    )
    diags = lint_source(src, filename="t.el")
    codes = [d.code for d in diags]
    assert "L3035" not in codes
