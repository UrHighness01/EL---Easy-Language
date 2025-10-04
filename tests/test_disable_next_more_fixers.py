from el.fixer import apply_fixes


def test_disable_next_blocks_redundant_pass():
    src = (
        '# ellint: disable-next=L3032\n'
        'pass\n'
    )
    out, changed = apply_fixes(src, rules={"L3032"})
    assert out == src and not changed


def test_disable_next_blocks_empty_else():
    src = (
        'if x:\n'
        '    pass\n'
        '# ellint: disable-next=L3033\n'
        'else:\n'
        '    pass\n'
    )
    out, changed = apply_fixes(src, rules={"L3033"})
    assert out == src and not changed


essrc = (
    'try:\n'
    '    do()\n'
    '# ellint: disable-next=L3034\n'
    'except E:\n'
    '    pass\n'
    'except F:\n'
    '    handle()\n'
)

def test_disable_next_blocks_empty_except_handler():
    out, changed = apply_fixes(essrc, rules={"L3034"})
    # The suppressed empty handler should remain; no change needed overall
    assert out == essrc and not changed


def test_disable_next_blocks_finally_and_try_else(tmp_path):
    src = (
        'try:\n'
        '    do()\n'
        '# ellint: disable-next=L3036\n'
        'else:\n'
        '    pass\n'
        'except E:\n'
        '    handle()\n'
    )
    out, changed = apply_fixes(src, rules={"L3036"})
    assert out == src and not changed
