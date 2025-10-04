from el.linter import lint_source


def test_duplicate_parameter_names_warn():
    src = """
    def f(a, b, a=1):
        return a
    """
    diags = lint_source(src, filename="<test>")
    found = [d for d in diags if d.code == 'L2011']
    assert found, f"Expected L2011, got: {[ (d.code, d.message) for d in diags ]}"