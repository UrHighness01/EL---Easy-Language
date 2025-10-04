from el.linter import lint_source


def test_redundant_boolean_comparisons_warn():
    src = """
    def f(x):
        if x == true:
            return 1
        if false != x:
            return 2
        return 3
    """
    diags = lint_source(src, filename="<test>")
    assert any(d.code == 'L3020' for d in diags)


def test_comparing_two_booleans_is_ignored():
    src = """
    if true == false:
        a = 1
    """
    diags = lint_source(src, filename="<test>")
    # two boolean literals compared: let it pass; other rules may handle constants
    assert not any(d.code == 'L3020' for d in diags)
