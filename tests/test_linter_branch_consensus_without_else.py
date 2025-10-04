import textwrap
from el.linter import lint_source


def test_branch_consensus_without_else_promotes_type():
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
                # No else, but all observed branches assign the same type
                self.x.m()
        """
    ).lstrip("\n")
    diags = lint_source(src, filename="<t>")
    # Expect missing required arg (L3015), not unknown method
    assert any(d.code == 'L3015' for d in diags)
    assert not any(d.code == 'L3018' for d in diags)
