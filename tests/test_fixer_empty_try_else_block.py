import textwrap
from el.fixer import apply_fixes


def test_remove_empty_try_else_block():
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
    out, changed = apply_fixes(src, rules={"L3036"})
    assert changed
    assert "else:" not in out
    assert "pass" not in out


def test_keep_try_else_when_not_only_pass():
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
    out, changed = apply_fixes(src, rules={"L3036"})
    assert not changed
    assert out == src
