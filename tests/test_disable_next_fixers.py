from el.fixer import apply_fixes


def test_disable_next_blocks_unnecessary_else():
    src = (
        '# ellint: disable-next=L3021\n'
        'if cond:\n'
        '    return 1\n'
        'else:\n'
        '    return 2\n'
    )
    out, changed = apply_fixes(src, rules={"L3021"})
    # Should be unchanged due to disable-next
    assert out == src and not changed


def test_disable_next_blocks_redundant_parens_if():
    src = (
        '# ellint: disable-next=L3026\n'
        'if (x):\n'
        '    pass\n'
    )
    out, changed = apply_fixes(src, rules={"L3026"})
    assert out == src and not changed


def test_disable_next_blocks_return_bool_if():
    src = (
        '# ellint: disable-next=L3024\n'
        'if x:\n'
        '    return true\n'
        'else:\n'
        '    return false\n'
    )
    out, changed = apply_fixes(src, rules={"L3024"})
    assert out == src and not changed
