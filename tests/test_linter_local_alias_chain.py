import textwrap
from el.linter import lint_source


def test_local_alias_chain_from_self_attribute():
    src = textwrap.dedent(
        """
        class C:
            def m(self, x):
                pass
        class D:
            def f(self):
                self.c = C()
                y = self.c
                z = y
                z.m()
        """
    ).lstrip("\n")
    diags = lint_source(src, filename="<t>")
    codes = {d.code for d in diags}
    # Should complain about missing required arg, not unknown method
    assert 'L3015' in codes
    assert 'L3018' not in codes
