import textwrap
from el.linter import lint_source


def test_alias_from_self_attribute_propagates_type():
    src = textwrap.dedent(
        """
        class C:
            def m(self):
                pass
        class D:
            def __init__(self):
                self.c = C()
            def f(self):
                y = self.c
                y.m()
        """
    ).lstrip("\n")
    diags = lint_source(src, filename="<t>")
    # No 'unknown method' or call signature errors should be raised for y.m()
    assert not any(d.code in {"L3014","L3015","L3016","L3017","L3018"} for d in diags)
