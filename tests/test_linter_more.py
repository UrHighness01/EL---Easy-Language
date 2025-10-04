from el.linter import lint_source


def test_duplicate_dict_keys_warning():
    src = """
    d = {"a": 1, "b": 2, "a": 3}
    """
    diags = lint_source(src, "<mem>")
    assert any(d.code == 'L3001' and d.level == 'warning' for d in diags)


esshadow = """
 x = 1
 def f(x):
     return x
 def g():
     x = 2
     for x in [3]:
         pass
     (x, y) = (1, 2)
     return x
"""


def test_shadowed_variables_warning():
    diags = lint_source(esshadow, "<mem>")
    # We expect at least one shadowing warning
    assert any(d.code == 'L2002' and d.level == 'warning' for d in diags)


def test_constant_condition_and_unreachable_code():
    src = """
    if true:
        x = 1
    else:
        x = 2
        x = 3
    def f():
        return 1
        x = 5
    while "":
        break
    """
    diags = lint_source(src, "<mem>")
    assert any(d.code == 'L3003' for d in diags)  # constant conditions
    assert any(d.code == 'L3004' for d in diags)  # unreachable code


def test_builtin_shadowing_warning():
    src = """
    len = 5
    def f(print):
        pass
    class str:
        pass
    from x import range as range
    with 1 as sum:
        pass
    """
    diags = lint_source(src, "<mem>")
    assert any(d.code == 'L2005' and d.level == 'warning' for d in diags)


def test_unused_import_warning():
    src = """
    import pkg.mod
    from x import y as z
    def f():
        return 1
    """
    diags = lint_source(src, "<mem>")
    assert any(d.code == 'L2006' and d.level == 'warning' for d in diags)


def test_inline_suppression_disable_and_disable_next():
    src = """
    import x  # ellint: disable=L2006
    # ellint: disable-next=L1001
    print(y)
    def f(a):  # ellint: disable=L2001
        b = 1
        return a
    """
    diags = lint_source(src, "<mem>")
    # Unused import suppressed, undefined name suppressed on next line, unused local in function suppressed.
    assert not any(d.code == 'L2006' for d in diags)
    assert not any(d.code == 'L1001' for d in diags)
    assert not any(d.code == 'L2001' for d in diags)


def test_per_rule_disable_via_argument():
    src = """
    len = 5
    import z
    """
    # Disable L2005 and L2006 via API
    diags = lint_source(src, "<mem>", rules={'L2005': False, 'L2006': False})
    assert not any(d.code in ('L2005', 'L2006') for d in diags)


def test_redefine_imported_name_warning():
    src = """
    from m import a
    a = 2
    def a():
        pass
    class a:
        pass
    for a in [1]:
        pass
    with 1 as a:
        pass
    """
    diags = lint_source(src, "<mem>")
    assert any(d.code == 'L2007' for d in diags)


def test_shadow_imported_name_in_inner_scope_warning():
    src = """
    import m
    def f():
        m = 1
        return m
    class C:
        pass
    def g(m):
        return m
    for m in [1]:
        pass
    with 1 as m:
        pass
    (m, n) = (1, 2)
    """
    diags = lint_source(src, "<mem>")
    assert any(d.code == 'L2008' for d in diags)


def test_unused_param_with_underscore_is_suppressed():
    src = """
    def f(_x, y):
        return y
    """
    diags = lint_source(src, "<mem>")
    # No L2001 for _x
    assert not any(d.code == 'L2001' for d in diags)


def test_file_level_suppression_disables_rule_for_entire_file():
    src = """
    # ellint: file-disable=L2009
    x = 1
    """
    diags = lint_source(src, "<mem>")
    assert not any(d.code == 'L2009' for d in diags)


def test_inconsistent_returns_warning():
    src = """
    def f(a):
        if a:
            return 1
        else:
            return
    def g(a):
        if a:
            return 1
        x = 2  # fallthrough path without return
    """
    diags = lint_source(src, "<mem>")
    assert any(d.code == 'L3007' for d in diags)


def test_unused_module_level_variable_warning():
    src = """
    x = 1
    _y = 2
    __version__ = "0.0"
    def use():
        return 0
    """
    diags = lint_source(src, "<mem>")
    # x should be flagged, _y and __version__ should be ignored by convention
    assert any(d.code == 'L2009' and "x" in d.message for d in diags)
    assert not any(d.code == 'L2009' and "_y" in d.message for d in diags)
    assert not any(d.code == 'L2009' and "__version__" in d.message for d in diags)
