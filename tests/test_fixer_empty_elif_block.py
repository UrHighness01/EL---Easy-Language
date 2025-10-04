import textwrap
from el.fixer import apply_fixes


def test_remove_empty_elif_block():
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
    out, changed = apply_fixes(src, rules={"L3037"})
    assert changed
    # The elif should be removed; else remains
    assert "elif" not in out
    assert "else:" in out


ess_case = """
if cond:
    do()
elif x:
    # comment
    pass
else:
    do2()
"""


def test_remove_empty_elif_with_comment():
    out, changed = apply_fixes(ess_case, rules={"L3037"})
    assert changed
    assert "elif" not in out
