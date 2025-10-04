from el.linter import lint_source

def test_duplicate_within_kwargs_mapping():
    src = """
    f(a=1, **{"k": 2, "k": 3})
    """
    diags = lint_source(src, filename="<test>")
    codes = [d.code for d in diags]
    assert 'L3011' in codes


def test_conflict_between_kw_and_kwargs():
    src = """
    f(a=1, **{"a": 2, "b": 3})
    """
    diags = lint_source(src, filename="<test>")
    codes = [d.code for d in diags]
    assert 'L3012' in codes


def test_conflict_across_multiple_kwargs_mappings():
    src = """
    f(**{"a": 1}, **{"a": 2, "b": 3})
    """
    diags = lint_source(src, filename="<test>")
    codes = [d.code for d in diags]
    assert 'L3012' in codes
