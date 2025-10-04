from el.optimizer import optimize_block
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter
import textwrap


def run_el(src: str):
    # Normalize indentation like other tests do, to avoid stray INDENT tokens
    src = textwrap.dedent(src).lstrip("\n")
    tokens = Lexer(src).lex()
    program = Parser(tokens).parse()
    optimized = optimize_block(program)
    interp = Interpreter()
    interp.exec(optimized)
    return interp


def test_constant_folding_arithmetic():
    src = """
    x = 2 + 3 * 4
    y = (1 + 2) * (3 + 4)
    """
    interp = run_el(src)
    assert interp.env.get('x') == 14
    assert interp.env.get('y') == 21


def test_interpolated_string_fold():
    src = 's = $"hello {" ".strip()}world"\n'
    interp = run_el(src)
    assert interp.env.get('s') == 'hello world'


def test_constant_condition_if_and_while_folding():
    src = """
    x = 0
    if true:
        x = 10
    else:
        x = 20
    while false:
        x = x + 1
    """
    import textwrap
    src = textwrap.dedent(src).lstrip("\n")
    tokens = Lexer(src).lex()
    program = Parser(tokens).parse()
    optimized = optimize_block(program)
    interp = Interpreter()
    interp.exec(optimized)
    assert interp.env.get('x') == 10


def test_not_on_boolean_literal_folds():
    src = """
    a = not true
    b = not false
    """
    interp = run_el(src)
    assert interp.env.get('a') is False
    assert interp.env.get('b') is True


def test_adjacent_string_literal_concat_folds():
    src = 's = "hello" + " " + "world"\n'
    interp = run_el(src)
    assert interp.env.get('s') == 'hello world'


def test_string_replication_folds_with_guardrail():
    src = 'a = "ab" * 3\nb = 2 * "xy"\n'
    interp = run_el(src)
    assert interp.env.get('a') == 'ababab'
    assert interp.env.get('b') == 'xyxy'


def test_sequence_replication_folds_with_guardrail():
    src = (
        'xs = [1, 2] * 3\n'
        'ys = 2 * ("a", "b")\n'
    )
    interp = run_el(src)
    assert interp.env.get('xs') == [1, 2, 1, 2, 1, 2]
    assert interp.env.get('ys') == ('a', 'b', 'a', 'b')


def test_sequence_concatenation_folds_with_guardrail():
    src = (
        'xs = [1, 2] + [3]\n'
        'ys = ("a",) + ("b", "c")\n'
    )
    interp = run_el(src)
    assert interp.env.get('xs') == [1, 2, 3]
    assert interp.env.get('ys') == ('a', 'b', 'c')


def test_len_on_literal_sets_and_dicts_folds():
    src = (
        'a = len({1, 2, 3})\n'
        'b = len({"x": 1, "y": 2})\n'
    )
    interp = run_el(src)
    assert interp.env.get('a') == 3
    assert interp.env.get('b') == 2


def test_literal_slicing_folds_for_string_and_list_and_tuple():
    src = (
        's = "abcdef"[1:4]\n'
        'xs = [1, 2, 3, 4, 5][1:4:2]\n'
        't = (10, 20, 30, 40)[::2]\n'
    )
    interp = run_el(src)
    assert interp.env.get('s') == 'bcd'
    assert interp.env.get('xs') == [2, 4]
    assert interp.env.get('t') == (10, 30)


def test_membership_folding_with_literal_collections_under_guardrails():
    src = (
        'a = (1 in [1, 2, 3])\n'
        'b = ("x" in ("x", "y"))\n'
        'c = (2 in {1, 2, 3})\n'
        'd = ("k" in {"k": 1, "v": 2})\n'
    )
    interp = run_el(src)
    assert interp.env.get('a') is True
    assert interp.env.get('b') is True
    assert interp.env.get('c') is True
    assert interp.env.get('d') is True


def test_literal_slicing_negative_step_and_bounds():
    src = (
        's1 = "abcdef"[4:1:-1]\n'   # e d c
        's2 = "abcdef"[::-2]\n'      # f d b
        'xs = [0,1,2,3,4,5][5:1:-2]\n'  # 5,3
    't = (9,8,7,6,5,4)[:3:-2]\n'    # 4 (stop is exclusive with negative step)
    )
    interp = run_el(src)
    assert interp.env.get('s1') == 'edc'
    assert interp.env.get('s2') == 'fdb'
    assert interp.env.get('xs') == [5, 3]
    assert interp.env.get('t') == (4,)


def test_startswith_endswith_folding_literal_calls_and_builtins():
    src = (
        'a = "hello".startswith("he")\n'
        'b = "world".endswith("ld")\n'
        'c = startswith("alpha", "al")\n'
        'd = endswith("beta", "ta")\n'
    )
    interp = run_el(src)
    assert interp.env.get('a') is True
    assert interp.env.get('b') is True
    assert interp.env.get('c') is True
    assert interp.env.get('d') is True


def test_sum_folding_over_literal_sequences_with_optional_start():
    src = (
        'a = sum([1,2,3])\n'
        'b = sum((4,5), 1)\n'
    )
    interp = run_el(src)
    assert interp.env.get('a') == 6
    assert interp.env.get('b') == 10


def test_any_all_folding_over_literal_sequences():
    src = (
        'a = any([false, 0, ""])\n'
        'b = any([0, 1, 0])\n'
        'c = all([1, true, "x"])\n'
        'd = all([1, 0, 2])\n'
    )
    interp = run_el(src)
    assert interp.env.get('a') is False
    assert interp.env.get('b') is True
    assert interp.env.get('c') is True
    assert interp.env.get('d') is False


def test_min_max_folding_over_literals_and_sequences():
    src = (
        'a = min([3, 1, 2])\n'
        'b = max((4, 5, 1))\n'
        'c = min(10, 7, 9)\n'
        'd = max("a", "b", "ab")\n'
    )
    interp = run_el(src)
    assert interp.env.get('a') == 1
    assert interp.env.get('b') == 5
    assert interp.env.get('c') == 7
    assert interp.env.get('d') == 'b'
