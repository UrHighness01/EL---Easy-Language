from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter, UserExceptionEL, RuntimeErrorEL


def run(code: str):
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp

def test_basic_typed_catch():
    code = """
try:
    raise ValueError("bad")
except ValueError as e:
    msg = e
"""
    interp = run(code)
    assert interp.env.get('msg') == 'bad'

def test_catch_all():
    code = """
try:
    raise ValueError("x")
except BaseException as e:
    got = e
"""
    interp = run(code)
    assert interp.env.get('got') == 'x'

def test_mismatched_type_rethrows():
    code = """
flag = 0
try:
    raise ValueError("x")
except RuntimeError as e:
    flag = 1
"""
    try:
        run(code)
        assert False, 'Expected uncaught'
    except UserExceptionEL as ue:
        # ensure original value preserved
        assert ue.value['value'] == 'x'

def test_reraise():
    code = """
try:
    try:
        raise ValueError("inner")
    except ValueError as e:
        raise
except ValueError as e:
    final = e
"""
    interp = run(code)
    assert interp.env.get('final') == 'inner'


def test_multi_type_except_tuple_matches_first_type():
    code = """
try:
    raise ValueError("bad")
except (ValueError, TypeError) as e:
    msg = e
"""
    interp = run(code)
    assert interp.env.get('msg') == 'bad'


def test_multi_type_except_tuple_matches_second_type():
    code = """
try:
    raise TypeError("nope")
except (ValueError, TypeError) as e:
    msg = e
"""
    interp = run(code)
    assert str(interp.env.get('msg')) == 'nope'


def test_multi_type_except_tuple_falls_through_to_next_handler():
    code = """
try:
    raise KeyError("missing")
except (ValueError, TypeError):
    msg = "wrong"
except KeyError as e:
    msg = e
"""
    interp = run(code)
    assert str(interp.env.get('msg')) == "'missing'"


def test_positional_only_as_keyword_raises_catchable_type_error():
    code = """
def f(a, /, b):
    return a + b
caught = false
try:
    f(a=1, b=2)
except TypeError:
    caught = true
"""
    interp = run(code)
    assert interp.env.get('caught') is True


def test_unexpected_keyword_arg_raises_catchable_type_error():
    code = """
def f(a, b):
    return a + b
caught = false
try:
    f(a=1, b=2, c=3)
except TypeError:
    caught = true
"""
    interp = run(code)
    assert interp.env.get('caught') is True


def test_duplicate_positional_and_keyword_arg_raises_catchable_type_error():
    code = """
def f(a, b):
    return a + b
caught = false
try:
    f(1, 2, a=3)
except TypeError:
    caught = true
"""
    interp = run(code)
    assert interp.env.get('caught') is True
