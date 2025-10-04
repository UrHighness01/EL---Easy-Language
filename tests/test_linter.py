from el.linter import lint_source


def test_lint_undefined_name_error():
    src = """
print(x)
"""
    diags = lint_source(src, "<mem>")
    # At least one undefined name error for x
    assert any(d.code == 'L1001' and d.level == 'error' for d in diags)


def test_lint_unused_local_warning():
    src = """
 def f(a):
     b = 1
     return a
"""
    diags = lint_source(src, "<mem>")
    # b is unused
    assert any(d.code == 'L2001' and d.level == 'warning' for d in diags)
