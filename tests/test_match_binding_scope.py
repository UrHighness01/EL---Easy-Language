"""Regression tests for match-statement capture bindings.

Two related divergences from Python:

1. A case pattern that fails partway through (e.g. the first element
   matches a capture variable, a later one doesn't) used to leave those
   partial captures behind in the environment, even overwriting an
   existing variable. In Python, a pattern's captures are only bound if
   the whole pattern matches (a *guard* failure still keeps them, since
   the pattern itself matched).
2. Capture bindings used Env.define into whatever env match happened to
   run in, so a match inside a for-loop bound its variables in the
   transient loop block scope and they vanished after the loop. Python
   binds them like a normal assignment (function/global scope, honoring
   global/nonlocal declarations).
"""
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str):
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp


def test_failed_pattern_does_not_leak_partial_bindings():
    interp = run("""
match (1, 2):
    case (a, 3):
        r = "first"
    case (_, b):
        r = "second"
""")
    assert interp.env.get('r') == "second"
    assert 'a' not in interp.env.values
    assert interp.env.get('b') == 2


def test_failed_pattern_does_not_overwrite_existing_variable():
    interp = run("""
a = "old"
match (1, 2):
    case (a, 3):
        r = "first"
    case _:
        r = "second"
""")
    assert interp.env.get('a') == "old"


def test_or_pattern_failed_alternative_does_not_leak_bindings():
    interp = run("""
match (1, 2):
    case (x, 3) | (x, 4):
        r = "matched"
    case _:
        r = "fallthrough"
""")
    assert interp.env.get('r') == "fallthrough"
    assert 'x' not in interp.env.values


def test_guard_failure_retains_pattern_bindings_like_python():
    interp = run("""
match 5:
    case g if g > 10:
        r = "big"
    case _:
        r = "small"
""")
    assert interp.env.get('r') == "small"
    assert interp.env.get('g') == 5


def test_match_bindings_inside_for_loop_escape_loop_scope():
    interp = run("""
for i in [1]:
    match 5:
        case v:
            pass
""")
    assert interp.env.get('v') == 5


def test_match_bindings_inside_function_loop_are_function_local():
    interp = run("""
def f():
    for i in [1]:
        match 5:
            case v:
                pass
    return v
r = f()
""")
    assert interp.env.get('r') == 5


def test_match_capture_respects_global_declaration():
    interp = run("""
x = "old"
def f():
    global x
    match 9:
        case x:
            pass
f()
""")
    assert interp.env.get('x') == 9
