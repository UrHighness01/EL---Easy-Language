import textwrap
from el.linter import lint_source


def test_warn_on_empty_try_else_block():
    src = textwrap.dedent(
        """
        try:
            do()
        except E:
            handle()
        else:
            pass
        """
    )
    diags = lint_source(src, filename="t.el")
    codes = [d.code for d in diags]
    assert "L3036" in codes


def test_no_warn_try_else_with_real_stmt():
    src = textwrap.dedent(
        """
        try:
            do()
        except E:
            handle()
        else:
            pass
            do2()
        """
    )
    diags = lint_source(src, filename="t.el")
    codes = [d.code for d in diags]
    assert "L3036" not in codes
