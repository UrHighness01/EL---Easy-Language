from el.linter import lint_source


def only_errors(diags):
    return [d for d in diags if d.level == 'error']


def test_user_function_missing_and_too_many_args():
    src = """
    def f(a, b, c=1):
        return a
    f(1)
    f(1, 2, 3, 4)
    f(a=1)
    f(1, c=2)
    """
    diags = lint_source(src, filename="<test>")
    codes = [d.code for d in only_errors(diags)]
    # Missing required 'b' when only one positional supplied
    assert 'L3015' in codes
    # Too many positional
    assert 'L3014' in codes
    # Missing required when only kw a=1 provided (b missing)
    assert any(d.code == 'L3015' and 'Missing required' in d.message for d in diags)
    # Supplying c via kw with one positional still misses b
    assert any(d.code == 'L3015' and "'b'" in d.message for d in diags)


def test_user_function_unexpected_keyword():
    src = """
    def g(x, y):
        return x+y
    g(1, z=3)
    """
    diags = lint_source(src, filename="<test>")
    assert any(d.code == 'L3016' and "Unexpected keyword 'z'" in d.message for d in diags)


def test_builtin_signatures_len_range_sorted_keywords():
    src = """
    len()
    len(1, 2)
    range()
    range(1,2,3,4)
    keyfn = 0  # placeholder, EL doesn't support lambdas in this test
    sorted([3,1,2], key=keyfn, reverse=True, foo=1)
    sorted()
    """
    diags = lint_source(src, filename="<test>")
    # len: missing and too many
    assert any(d.code == 'L3015' and "len" in d.message for d in diags)
    assert any(d.code == 'L3014' and "len" in d.message for d in diags)
    # range: missing and too many
    assert any(d.code == 'L3015' and "range" in d.message for d in diags)
    assert any(d.code == 'L3014' and "range" in d.message for d in diags)
    # sorted: unexpected kw and missing required positional (no args)
    assert any(d.code == 'L3016' and "sorted" in d.message for d in diags)
    assert any(d.code == 'L3015' and "sorted" in d.message for d in diags)


def test_more_builtin_signature_strings():
    src = """
    input(1, 2)
    int()
    min()
    max()
    map(1)
    reduce(1)
    set(1,2)
    getenv()
    """
    diags = lint_source(src, filename="<test>")
    # input too many args should reference input([...]) signature
    assert any(d.code == 'L3014' and 'input([' in d.message for d in diags)
    # int missing
    assert any(d.code == 'L3015' and 'int(' in d.message for d in diags)
    # min missing
    assert any(d.code == 'L3015' and 'min(' in d.message for d in diags)
    # max missing
    assert any(d.code == 'L3015' and 'max(' in d.message for d in diags)
    # map missing arg
    assert any(d.code == 'L3015' and 'map(' in d.message for d in diags)
    # reduce missing args
    assert any(d.code == 'L3015' and 'reduce(' in d.message for d in diags)
    # set too many positionals
    assert any(d.code == 'L3014' and 'set(' in d.message for d in diags)
    # getenv missing
    assert any(d.code == 'L3015' and 'getenv(' in d.message for d in diags)


def test_skip_when_star_or_kwstar_present():
    src = """
    def h(a, b):
        return a
    args = [1, 2, 3]
    kwargs = {"a": 1, "b": 2, "c": 3}
    h(*args)
    h(**kwargs)
    """
    diags = lint_source(src, filename="<test>")
    # No signature errors should be reported due to star/kwstar usage
    assert not any(d.code in {'L3014','L3015','L3016'} for d in diags)
