import textwrap
from el.linter import lint_source


def test_warn_on_empty_except_block_simple():
    src = textwrap.dedent(
        """
        try:
            do()
        except:
            pass
        """
    )
    diags = lint_source(src, filename="t.el")
    codes = [d.code for d in diags]
    assert "L3034" in codes


def test_warn_on_empty_typed_except_block():
    src = textwrap.dedent(
        """
        try:
            do()
        except E:
            pass
        """
    )
    diags = lint_source(src, filename="t.el")
    codes = [d.code for d in diags]
    assert "L3034" in codes


def test_no_warn_when_except_has_real_stmt():
    src = textwrap.dedent(
        """
        try:
            do()
        except E:
            pass
            handle()
        """
    )
    diags = lint_source(src, filename="t.el")
    codes = [d.code for d in diags]
    assert "L3034" not in codes


def test_multiple_handlers_only_empty_one_warns():
    src = textwrap.dedent(
        """
        try:
            do()
        except A:
            pass
        except B:
            handle()
        """
    )
    diags = lint_source(src, filename="t.el")
    codes = [d.code for d in diags]
    assert codes.count("L3034") == 1
