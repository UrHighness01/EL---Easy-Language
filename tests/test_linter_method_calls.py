import textwrap
from el.linter import lint_source


def diags(src, rules=None):
    d = lint_source(textwrap.dedent(src).lstrip("\n"), filename="<t>", rules=rules)
    return sorted([(x.code, x.line, x.message) for x in d])


def only_codes(src):
    return [c for (c, _l, _m) in diags(src)]


def test_unknown_method_on_known_class():
    src = """
    class C:
        def foo():
            return 1
    x = C()
    x.bar()
    """
    out = only_codes(src)
    assert 'L3018' in out


def test_method_signature_positional():
    src = """
    class C:
        def foo(a, b, c):
            return 1
    x = C()
    x.foo(1)
    x.foo(1,2,3,4)
    """
    d = diags(src)
    # Missing required (b,c) for first call, too many positionals for second
    codes = [c for c, *_ in d]
    assert 'L3015' in codes
    assert 'L3014' in codes


def test_method_signature_keywords_and_multi_values():
    src = """
    class C:
        def foo(a, b, c):
            return 1
    x = C()
    x.foo(1, b=2, c=3)
    x.foo(1, 2, b=3)  # multiple values for b
    x.foo(1, 2, 3, d=4)  # unexpected kw
    """
    d = diags(src)
    msgs = {m for (_c,_l,m) in d}
    codes = {c for (c,_l,_m) in d}
    assert 'L3017' in codes
    assert 'L3016' in codes


def test_self_method_resolution_inside_class():
    src = """
    class C:
        def foo():
            return 1
        def g():
            self.foo()
    """
    # No error: self resolves to current class and method exists
    assert diags(src) == []


def test_constructor_inference_through_assignment():
    src = """
    class D:
        def ping(x):
            return x
    d = D()
    d.ping()
    """
    # Missing required argument 'x'
    out = diags(src)
    codes = [c for (c,_l,_m) in out]
    assert 'L3015' in codes
