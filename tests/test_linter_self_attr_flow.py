from el.linter import lint_source


def only_errors(diags):
    return [d for d in diags if d.level == 'error']


def test_self_attr_type_merged_when_all_branches_assign_same_type():
    src = """
    class C:
        def m(a, b):
            pass

    class D:
        def f():
            if true:
                self.x = C()
            else:
                self.x = C()
            self.x.m(1)  # missing 'b'
    d = D()
    d.f()
    """
    diags = lint_source(src, filename="<test>")
    codes = [d.code for d in only_errors(diags)]
    assert 'L3015' in codes  # missing required argument for method call


def test_self_attr_promoted_from_else_after_terminating_then_branch():
    src = """
    class C:
        def m(a, b):
            pass

    class D:
        def f(p):
            if p:
                return 0
            else:
                self.y = C()
            self.y.m()  # missing 'a' and 'b'
    d = D()
    d.f(false)
    """
    diags = lint_source(src, filename="<test>")
    codes = [d.code for d in only_errors(diags)]
    assert 'L3015' in codes
