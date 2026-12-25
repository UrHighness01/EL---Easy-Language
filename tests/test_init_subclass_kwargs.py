"""Regression test: `class B(A, tag="x"): pass` always invoked
__init_subclass__ with an empty kwargs dict - a keyword=value class-def
argument (other than `metaclass=`, which EL doesn't support) was
parsed and silently discarded instead of being forwarded, unlike real
Python's `__init_subclass__(cls, **kwargs)` seeing {'tag': 'x'}.
"""

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_class_keyword_args_forwarded_to_init_subclass():
    interp = run_code("""
seen = null

class A:
    def __init_subclass__(**kwargs):
        global seen
        seen = kwargs

class B(A, tag="x", other=5):
    pass
""")
    assert interp.env.values["seen"] == {"tag": "x", "other": 5}


def test_metaclass_kwarg_still_not_forwarded():
    interp = run_code("""
seen = "unset"

class A:
    def __init_subclass__(**kwargs):
        global seen
        seen = kwargs

class B(A, metaclass=null):
    pass
""")
    assert interp.env.values["seen"] == {}
