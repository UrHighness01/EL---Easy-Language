from el.linter import lint_source


def test_multiple_values_user_function():
    src = """
    def f(a, b, c=1):
        return a
    f(1, a=2)
    f(1, 2, b=3)
    """
    diags = lint_source(src, filename="<test>")
    msgs = [d.message for d in diags if d.code == 'L3017']
    assert any("'a'" in m for m in msgs)
    assert any("'b'" in m for m in msgs)


def test_multiple_values_builtin_sorted():
    src = """
    keyfn = 0
    sorted([1,2,3], key=keyfn, reverse=True)
    sorted([1,2,3], 0, reverse=True)
    sorted([1,2,3], 0, True, reverse=True)
    """
    diags = lint_source(src, filename="<test>")
    # Only the third call should trigger multiple values for 'reverse'
    msgs = [d.message for d in diags if d.code == 'L3017']
    assert any("'reverse'" in m for m in msgs)
