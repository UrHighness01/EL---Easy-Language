from el.linter import lint_source


def test_unreachable_match_case_literal_overlap():
    src = """
    match x:
        case 1 | 2:
            a = 1
        case 2:
            b = 2
        case 3:
            c = 3
    """
    diags = lint_source(src, "<mem>")
    # The 'case 2' is fully covered by '1 | 2', thus unreachable
    assert any(d.code == 'L3002' for d in diags)


def test_unreachable_after_wildcard():
    src = """
    match x:
        case 1:
            a = 1
        case _:
            b = 2
        case 2:
            c = 3
    """
    diags = lint_source(src, "<mem>")
    # The final case is unreachable because wildcard covers remaining
    assert any(d.code == 'L3002' for d in diags)


def test_guarded_cases_not_flagged():
    src = """
    match x:
        case 1 if cond:
            a = 1
        case 1:
            b = 2
    """
    diags = lint_source(src, "<mem>")
    # Guarded case prevents us from marking literal 1 as fully covered at compile time
    assert not any(d.code == 'L3002' for d in diags)


def test_duplicate_literals_across_cases_warning():
    src = """
    match x:
        case 1 | 2:
            pass
        case 2 | 3:
            pass
    """
    diags = lint_source(src, "<mem>")
    assert any(d.code == 'L3008' for d in diags)
