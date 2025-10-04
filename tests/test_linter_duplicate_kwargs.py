from el.linter import lint_source


def test_duplicate_keyword_arguments_reported():
    src = """
    def f(a, b=1):
        return a
    f(a=1, b=2, b=3)
    """
    diags = lint_source(src, filename="<test>")
    codes = [d.code for d in diags]
    assert 'L3010' in codes
    # Ensure it's flagged as error
    for d in diags:
        if d.code == 'L3010':
            assert d.level == 'error'
