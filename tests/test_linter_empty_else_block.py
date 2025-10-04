import textwrap
from el.linter import lint_source


def test_warn_on_empty_else_block_simple():
    src = textwrap.dedent(
        """
        if cond:
            x = 1
        else:
            pass
        """
    )
    diags = lint_source(src, filename="t.el")
    codes = [d.code for d in diags]
    assert "L3033" in codes


def test_warn_on_else_with_only_pass_and_comments():
    src = textwrap.dedent(
        """
        if cond:
            x = 1
        else:
            pass  # trailing
            # comment
        """
    )
    diags = lint_source(src, filename="t.el")
    codes = [d.code for d in diags]
    assert "L3033" in codes


def test_no_warn_when_else_has_real_statement():
    src = textwrap.dedent(
        """
        if cond:
            x = 1
        else:
            pass
            y = 2
        """
    )
    diags = lint_source(src, filename="t.el")
    codes = [d.code for d in diags]
    assert "L3033" not in codes
