import textwrap
from el.linter import lint_source


def diags(src, rules=None):
    d = lint_source(textwrap.dedent(src).lstrip("\n"), filename="<t>", rules=rules)
    return sorted([(x.code, x.line, x.message) for x in d])


def only_codes(src):
    return [c for (c, _l, _m) in diags(src)]


def test_super_call_signature_and_resolution():
    src = """
    class A:
        def m(a):
            return a
    class B(A):
        def m():
            super().m()      # missing required 'a' on base method
            super().nope()   # unknown base method
    """
    out = diags(src)
    codes = {c for (c,_l,_m) in out}
    assert 'L3015' in codes
    assert 'L3018' in codes


def test_super_builtin_no_args():
    src = """
    class A:
        def m():
            super(1)
    """
    # super() is a builtin that takes no args; providing one should be reported by call validation
    codes = set(only_codes(src))
    assert 'L3014' in codes or 'L3015' in codes  # depending on how it's treated, but should error
