import textwrap
from el.linter import lint_source


def codes(src: str):
    return [d.code for d in lint_source(textwrap.dedent(src))]


def test_literal_number_exprstmt():
    src = """
    42
    """
    assert 'L3023' in codes(src)


def test_literal_string_exprstmt():
    src = """
    "hello"
    """
    assert 'L3023' in codes(src)


def test_literal_collection_exprstmt():
    src = """
    [1, 2, (3, 4)]
    {"a": 1, "b": 2}
    {1, 2, 3}
    """
    cs = codes(src)
    assert cs.count('L3023') >= 3


def test_interp_literal_parts_only():
    src = """
    $"hi {"world"}"
    """
    assert 'L3023' in codes(src)


def test_interp_with_var_is_not_flagged():
    src = """
    x = "world"
    $"hi {x}"
    """
    assert 'L3023' not in codes(src)


def test_call_exprstmt_not_flagged():
    src = """
    print("hi")
    """
    assert 'L3023' not in codes(src)
