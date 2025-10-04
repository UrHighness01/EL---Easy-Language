import textwrap
from el.linter import lint_source


def test_redundant_pass_warns_when_block_has_other_statements():
    src = textwrap.dedent(
        """
        def f():
            x = 1
            pass
            y = 2
        """
    )
    diags = lint_source(src, filename="t.el")
    codes = [d.code for d in diags]
    assert "L3032" in codes


def test_pass_kept_when_only_statement_in_block():
    src = textwrap.dedent(
        """
        if cond:
            pass
        else:
            pass
        """
    )
    diags = lint_source(src, filename="t.el")
    codes = [d.code for d in diags]
    assert "L3032" not in codes
