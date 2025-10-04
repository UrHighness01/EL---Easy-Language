from el.linter import lint_source


def only_codes(diags):
    return {d.code for d in diags}


def test_try_else_handlers_consistent_returns_no_warning():
    src = """
    def f(x):
        try:
            if x:
                return 1
        except ValueError as e:
            return 2
        except RuntimeError as e:
            return 3
        else:
            return 4
    """
    diags = lint_source(src, "<mem>")
    # All normal paths (try may return OR else returns) and all handlers return
    assert 'L3007' not in only_codes(diags)


def test_try_no_handlers_else_returns_normal_but_exceptions_propagate_ok():
    src = """
    def g(x):
        try:
            if x:
                return 1
        else:
            return 2
        finally:
            pass
    """
    diags = lint_source(src, "<mem>")
    # No except handlers; normal paths return via try-or-else; exceptions propagate and don't count against always-return
    assert 'L3007' not in only_codes(diags)


def test_try_handlers_one_nonreturning_triggers_inconsistent():
    src = """
    def h(x):
        try:
            if x:
                return 1
        except ValueError as e:
            a = 1  # no return here
        else:
            return 2
    """
    diags = lint_source(src, "<mem>")
    assert 'L3007' in only_codes(diags)
