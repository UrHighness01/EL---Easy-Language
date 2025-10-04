import textwrap
from el.fixer import apply_fixes


def test_remove_finally_pass():
    src = textwrap.dedent(
        """
        try:
            x = 1
        except E:
            handle()
        finally:
            pass
        after()
        """
    )
    out, changed = apply_fixes(src, rules={"L3035"})
    assert changed
    assert "finally:" not in out
    assert "pass" not in out


def test_keep_finally_when_not_only_pass():
    src = textwrap.dedent(
        """
        try:
            x = 1
        finally:
            pass
            y = 2
        """
    )
    out, changed = apply_fixes(src, rules={"L3035"})
    assert not changed
    assert out == src


def test_keep_finally_when_no_except_present():
    # Safety: don't remove a finally (even if empty) when the try has no except handlers.
    src = textwrap.dedent(
        """
        try:
            x = 1
        finally:
            pass
        after()
        """
    )
    out, changed = apply_fixes(src, rules={"L3035"})
    assert not changed
    assert out == src
