from el.linter import lint_source


def test_unnecessary_else_after_return_warns():
    src = """
    def f(x):
        if x:
            return 1
        else:
            a = 2
            return a
    """
    diags = lint_source(src, filename="<test>")
    assert any(d.code == 'L3021' for d in diags)


def test_else_not_warned_when_then_branch_not_terminator():
    src = """
    def g(x):
        if x:
            a = 1
        else:
            return 2
    """
    diags = lint_source(src, filename="<test>")
    assert not any(d.code == 'L3021' for d in diags)
