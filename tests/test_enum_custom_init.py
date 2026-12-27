"""Regression test: a user-defined __init__ in an Enum subclass body must
run against each member (bound as self), like real Python's Enum.

Real Python commonly attaches extra per-member data via a custom
__init__, e.g.:

    class Color(Enum):
        RED = 1
        GREEN = 2
        def __init__(value):
            self.extra = value * 10

el/pure_stdlib/enum.el's _build_enum_members previously only ever
called the built-in _EnumMember.__init__(owner, name, value) and never
looked for/invoked a user-defined __init__ living in the subclass's own
__dict__, so `self.extra` was silently never set (AttributeError on
access). When the member's value is a tuple, it must be unpacked as
that __init__'s positional args (Python's own multi-value convention).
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


def test_custom_init_sets_extra_attribute(capsys):
    code = """
import enum

class Color(enum.Enum):
    RED = 1
    GREEN = 2
    def __init__(value):
        self.extra = value * 10

print(Color.RED.extra)
print(Color.GREEN.extra)
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["10", "20"]


def test_custom_init_unpacks_tuple_value(capsys):
    code = """
import enum

class Planet(enum.Enum):
    MERCURY = (3.3e23, 2.4e6)
    def __init__(mass, radius):
        self.mass = mass
        self.radius = radius

print(Planet.MERCURY.mass)
print(Planet.MERCURY.radius)
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["3.3e+23", "2400000.0"]


def test_enum_without_custom_init_still_works(capsys):
    code = """
import enum

class Color(enum.Enum):
    RED = 1
    GREEN = 2

print(Color.RED.value)
print(Color.RED.name)
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["1", "RED"]
