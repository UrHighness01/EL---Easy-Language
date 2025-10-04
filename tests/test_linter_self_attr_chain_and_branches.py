import textwrap
from el.linter import lint_source


def test_multi_hop_self_alias_chain_propagates_type():
    src = textwrap.dedent(
        """
        class C:
            def m(self, x):
                pass

        class D:
            def f(self):
                self.c = C()
                self.b = self.c
                self.a = self.b
                # Type flows: self.c -> self.b -> self.a
                self.a.m()  # missing required 'x' should be detected (L3015), not unknown method
        """
    ).lstrip("\n")
    diags = lint_source(src, filename="<t>")
    codes = {d.code for d in diags}
    assert 'L3015' in codes
    assert 'L3018' not in codes


def test_multi_branch_merge_promotes_type_then_check_call():
    src = textwrap.dedent(
        """
        class C:
            def m(self, p):
                pass

        def cond1():
            pass
        def cond2():
            pass

        class D:
            def f(self):
                if cond1():
                    self.x = C()
                elif cond2():
                    self.x = C()
                else:
                    self.x = C()
                # After all branches agree, type should be known
                self.x.m()
        """
    ).lstrip("\n")
    diags = lint_source(src, filename="<t>")
    # Expect a missing required parameter error, not an unknown method
    assert any(d.code == 'L3015' for d in diags)
    assert not any(d.code == 'L3018' for d in diags)
