import textwrap
from el.fixer import apply_fixes


def test_remove_empty_except_when_another_handler_exists():
    src = textwrap.dedent(
        """
        try:
            do()
        except A:
            pass
        except B:
            handle()
        after()
        """
    )
    out, changed = apply_fixes(src, rules={"L3034"})
    assert changed
    assert "except A:" not in out
    assert "pass" not in out
    assert "except B:" in out


def test_keep_only_empty_except_when_single_and_no_finally():
    src = textwrap.dedent(
        """
        try:
            do()
        except:
            pass
        """
    )
    out, changed = apply_fixes(src, rules={"L3034"})
    # Unsafe to remove the only handler; leave unchanged
    assert not changed
    assert out == src


def test_remove_empty_except_when_finally_present():
    src = textwrap.dedent(
        """
        try:
            do()
        except:
            pass
        finally:
            cleanup()
        """
    )
    out, changed = apply_fixes(src, rules={"L3034"})
    assert changed
    assert "except" not in out
    assert "pass" not in out
    assert "finally:" in out
