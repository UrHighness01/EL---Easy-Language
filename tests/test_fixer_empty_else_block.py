import textwrap
from el.fixer import apply_fixes

def test_remove_else_pass_single():
    src = textwrap.dedent(
        """
        if cond:
            x = 1
        else:
            pass
        y = 2
        """
    )
    out, changed = apply_fixes(src, rules={"L3033"})
    assert changed
    assert "else" not in out
    assert "pass" not in out
    assert out.strip().startswith("if cond:")


def test_keep_else_when_not_only_pass():
    src = textwrap.dedent(
        """
        if cond:
            x = 1
        else:
            pass
            y = 3
        """
    )
    out, changed = apply_fixes(src, rules={"L3033"})
    assert not changed
    assert out == src


def test_remove_else_with_multiple_pass_and_comments():
    src = textwrap.dedent(
        """
        if cond:
            do()
        else:  # comment
            # inner comment
            pass
            
            # another
            pass  # trailing
        done()
        """
    )
    out, changed = apply_fixes(src, rules={"L3033"})
    assert changed
    assert "else:" not in out
    assert "pass" not in out
    assert "inner comment" not in out  # comments in empty else are removed too
