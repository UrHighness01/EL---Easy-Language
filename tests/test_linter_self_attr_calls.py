import textwrap
from el.linter import lint_source


def diags(src, rules=None):
    d = lint_source(textwrap.dedent(src).lstrip("\n"), filename="<t>", rules=rules)
    return sorted([(x.code, x.line, x.message) for x in d])


def only_codes(src):
    return [c for (c, _l, _m) in diags(src)]


def test_self_attr_method_signature_missing_arg():
    src = """
    class D:
        def foo(a):
            return a
    class C:
        def g():
            self.x = D()
            self.x.foo()
    """
    # Missing required argument 'a' for method foo
    codes = set(only_codes(src))
    assert 'L3015' in codes


def test_self_attr_unknown_method():
    src = """
    class D:
        def foo(a):
            return a
    class C:
        def g():
            self.x = D()
            self.x.bar()
    """
    # Unknown method 'bar' on known receiver type D
    codes = set(only_codes(src))
    assert 'L3018' in codes


def test_self_attr_alias_between_attrs():
    src = """
    class D:
        def foo(a):
            return a
    class C:
        def g():
            self.x = D()
            self.y = self.x
            self.y.foo()
    """
    # Missing required argument 'a' still detected through alias
    codes = set(only_codes(src))
    assert 'L3015' in codes
