from el.linter import lint_source


def test_inconsistent_returns_through_try_except_finally_detected():
    src = """
    def f(x):
        try:
            if x:
                return 1
        except ValueError as e:
            return 2
        finally:
            pass
    """
    diags = lint_source(src, "<mem>")
    # There is a return with value in try/except paths, but function may fall through (no return) if x is falsy and no exception
    assert any(d.code == 'L3007' for d in diags)


def test_consistent_returns_with_finally_always_return_counts_as_always():
    src = """
    def g(x):
        try:
            if x:
                return 1
            else:
                return 2
        except ValueError as e:
            return 3
        else:
            return 4
        finally:
            return 5
    """
    diags = lint_source(src, "<mem>")
    # finally always returns; should not flag inconsistent returns
    assert not any(d.code == 'L3007' for d in diags)


def test_match_duplicate_literals_reports_first_seen_line_hints():
    src = """
    match v:
        case 1 | 2:
            a = 1
        case 2 | 3:
            b = 2
        case 4:
            c = 3
        case 1:
            d = 4
    """
    diags = lint_source(src, "<mem>")
    msgs = "\n".join(f"{d.code}: {d.message}" for d in diags)
    # Expect L3008 and include the first seen line hint at least for one duplicate
    assert 'L3008' in msgs
    assert 'first seen at line' in msgs


def test_match_with_constant_guards_reachability():
    src = """
    match v:
        case 1 if false:
            x = 1
        case 1 | 2 if true:
            y = 2
        case _:
            z = 3
    """
    diags = lint_source(src, "<mem>")
    texts = [f"{d.code}:{d.message}" for d in diags]
    # The first case is unreachable due to constant-false guard
    assert any('L3002' in t and 'guard is constant-false' in t for t in texts)
    # The second case covers literals 1 and 2; wildcard follows but is reachable (no prior wildcard), no L3002 for wildcard
    assert not any('Unreachable match case (previous wildcard case covers all)' in t for t in texts)


def test_while_true_with_always_returning_body_counts_as_always():
    src = """
    def f():
        while true:
            return 1
    """
    diags = lint_source(src, "<mem>")
    # Body always returns and while is constant true; no inconsistent return warning
    assert not any(d.code == 'L3007' for d in diags)


def test_for_over_non_empty_literal_with_always_returning_body_counts_as_always():
    src = """
    def g():
        for x in [1]:
            return x
    """
    diags = lint_source(src, "<mem>")
    assert not any(d.code == 'L3007' for d in diags)


def test_for_over_possibly_empty_runtime_iterable_is_conservative():
    src = """
    def h(xs):
        for x in xs:
            return x
    """
    diags = lint_source(src, "<mem>")
    # May fall through if xs is empty; mixed paths => inconsistent returns
    assert any(d.code == 'L3007' for d in diags)


def test_while_true_with_break_path_is_not_always_returning():
    src = """
    def k(flag):
        while true:
            if flag:
                break
            else:
                return 1
    """
    diags = lint_source(src, "<mem>")
    # Might break without returning; inconsistent returns should be flagged
    assert any(d.code == 'L3007' for d in diags)


def test_nested_break_in_loop_body_blocks_always_returning():
    src = """
    def m(flag):
        while true:
            if not flag:
                if true:
                    break
            return 1
    """
    diags = lint_source(src, "<mem>")
    assert any(d.code == 'L3007' for d in diags)


def test_many_duplicate_literals_across_cases_show_and_more():
    src = """
    match x:
        case 1 | 2 | 3 | 4 | 5 | 6:
            a = 1
        case 3 | 4 | 5 | 6 | 7 | 8:
            b = 2
        case 6 | 7 | 8:
            c = 3
    """
    diags = lint_source(src, "<mem>")
    msgs = "\n".join(d.message for d in diags if d.code == 'L3008')
    # Overlap has more than 3 duplicates at least once; expect the 'and N more' suffix
    assert 'and ' in msgs and ' more' in msgs
