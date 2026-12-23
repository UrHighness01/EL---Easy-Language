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
