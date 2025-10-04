from el.linter import lint_source


def test_unreachable_elif_and_else_after_constant_true():
    src = """
    if true:
        x = 1
    elif false:
        x = 2
    else:
        x = 3
    """
    diags = lint_source(src, "<mem>")
    # Expect L3003 for constant condition plus L3005 for unreachable elif/else
    assert any(d.code == 'L3003' for d in diags)
    assert any(d.code == 'L3005' and 'elif' in d.message for d in diags)
    assert any(d.code == 'L3005' and 'else' in d.message for d in diags)


def test_duplicate_literals_in_or_pattern():
    src = """
    match x:
        case 1 | 2 | 1:
            a = 1
        case _:
            b = 2
    """
    diags = lint_source(src, "<mem>")
    assert any(d.code == 'L3006' for d in diags)


def test_zero_slice_step_lints_as_error():
    src = """
    s = "abcdef"[::0]
    xs = [1,2,3][1:3:0]
    """
    diags = lint_source(src, "<mem>")
    codes = {d.code for d in diags}
    assert 'L3009' in codes
    assert any(d.level == 'error' and d.code == 'L3009' for d in diags)


def test_unused_comprehension_variable_list_dict_set_and_multiclause():
    src = """
    xs = [1 for x in range(3)]
    ys = {k: 1 for k in range(2)}
    zs = {1 for z in range(2)}
    ws = [a+b for a in range(2) for b in range(2)]
    us = [1 for _u in range(2)]  # underscore-prefixed should be ignored
    """
    diags = lint_source(src, "<mem>")
    unused_comp = [d for d in diags if d.code == 'L2010']
    msgs = "\n".join(d.message for d in unused_comp)
    # Expect L2010 for x and z; k is used as dict key and should not be flagged.
    assert "'x'" in msgs
    assert "'z'" in msgs
    assert "'k'" not in msgs
