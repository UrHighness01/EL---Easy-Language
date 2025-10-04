from el.linter import lint_source


def errs(diags):
    return [d for d in diags if d.level == 'error']


def test_function_with_vararg_allows_extra_positionals_but_still_requires_first_param():
    src = """
    def f(a, *rest):
        pass
    f(1, 2, 3)    # ok: extra positionals captured by *rest
    f()           # error: missing required 'a'
    """
    diags = lint_source(src, filename="<test>")
    msgs = [d.message for d in errs(diags)]
    # No 'too many positional' error
    assert not any('Too many positional' in m for m in msgs)
    # Missing required 'a' should be reported
    assert any("Missing required" in m and "'a'" in m for m in msgs)


def test_function_with_kwvar_accepts_unknown_keywords_but_still_checks_missing_required_and_duplicates():
    src = """
    def g(a, **kw):
        pass
    g(b=1)        # error: missing required 'a' (but no unexpected keyword for 'b')
    g(1, a=2)     # error: multiple values for argument 'a'
    """
    diags = lint_source(src, filename="<test>")
    msgs = [d.message for d in errs(diags)]
    # Missing required 'a'
    assert any('Missing required' in m and "'a'" in m for m in msgs)
    # No unexpected keyword for 'b' due to **kw
    assert not any('Unexpected keyword' in m and "'b'" in m for m in msgs)
    # Multiple values for 'a'
    assert any("Multiple values for argument 'a'" in m for m in msgs)


def test_method_with_vararg_and_kwvar_rules_apply():
    src = """
    class C:
        def m(a, *r, **k):
            pass
    c = C()
    c.m()        # error: missing required 'a'
    c.m(1, 2, 3) # ok: extra positionals allowed via *r
    c.m(1, a=2)  # error: multiple values for argument 'a'
    c.m(x=1)     # ok: **k accepts unknown keywords; but still missing required 'a'
    """
    diags = lint_source(src, filename="<test>")
    codes = [d.code for d in errs(diags)]
    messages = [d.message for d in errs(diags)]
    # Missing required
    assert any(c == 'L3015' and "Missing required" in m for c, m in zip(codes, messages))
    # Multiple values
    assert any(c == 'L3017' and "Multiple values" in m for c, m in zip(codes, messages))
    # No unexpected keyword for x due to **k
    assert not any(c == 'L3016' and "'x'" in m for c, m in zip(codes, messages))
