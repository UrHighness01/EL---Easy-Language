from el.linter import lint_source

def test_positional_after_keyword_argument_is_flagged():
    src = """
    def f(a, b, c):
        return a
    f(a=1, 2, c=3)
    """
    diags = lint_source(src, filename="<test>")
    codes = [d.code for d in diags]
    assert 'L3013' in codes
