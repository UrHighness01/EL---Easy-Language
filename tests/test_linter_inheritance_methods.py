import textwrap
from el.linter import lint_source


def diags(src, rules=None):
    d = lint_source(textwrap.dedent(src).lstrip("\n"), filename="<t>", rules=rules)
    return sorted([(x.code, x.line, x.message) for x in d])


def only_codes(src):
    return [c for (c, _l, _m) in diags(src)]


def test_inherited_method_resolution():
    src = """
    class Base:
        def ping(x):
            return x
    class Child(Base):
        def foo():
            return 1
    c = Child()
    c.ping()   # missing required x
    c.pang()   # unknown method
    """
    out = diags(src)
    # Expect missing required arg for ping and unknown method pang
    codes = {c for (c,_l,_m) in out}
    assert 'L3015' in codes
    assert 'L3018' in codes


def test_override_still_checked():
    src = """
    class A:
        def m(a):
            return a
    class B(A):
        def m():
            return 1
    b = B()
    b.m(1, 2)  # too many positionals for override
    """
    codes = set(only_codes(src))
    assert 'L3014' in codes
