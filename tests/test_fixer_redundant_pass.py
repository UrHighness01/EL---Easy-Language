import textwrap
from el.fixer import apply_fixes


def test_fix_redundant_pass_removed_when_block_has_other_statements():
    src = textwrap.dedent(
        """
        if cond:
            x = 1
            pass
            y = 2
        """
    )
    out, changed = apply_fixes(src)
    assert changed
    assert "pass" not in out
    assert "x = 1" in out and "y = 2" in out


def test_fix_does_not_remove_only_pass_in_block():
    src = textwrap.dedent(
        """
        if cond:
            pass
        """
    )
    out, changed = apply_fixes(src)
    # no changes expected, the pass is the only statement
    assert out.strip() == src.strip()
