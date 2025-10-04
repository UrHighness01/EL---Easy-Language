import textwrap
from el.linter import lint_source


def test_warn_on_empty_elif_block():
    src = textwrap.dedent(
        """
        if a:
            do()
        elif b:
            pass
        else:
            do2()
        """
    )
    diags = lint_source(src, filename="t.el")
    codes = [d.code for d in diags]
    assert "L3037" in codes


def test_no_warn_when_elif_has_real_stmt():
    src = textwrap.dedent(
        """
        if a:
            do()
        elif b:
            pass
            do3()
        """
    )
    diags = lint_source(src, filename="t.el")
    codes = [d.code for d in diags]
    assert "L3037" not in codes
