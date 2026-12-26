"""Regression tests:
1. `member in EnumClass` ("Membership error: argument of type 'ELClass'
   is not a container or iterable") wasn't supported - the `in` operator
   only fell back to __iter__ for an ELInstance right-hand side, not an
   ELClass itself (e.g. the Enum class, which supports __iter__ over its
   members the same way `list(Color)` already worked, but has no
   __contains__ of its own).
2. IntEnum members didn't compare equal to plain ints (IntColor.RED ==
   1 was False), despite real Python's IntEnum being a genuine int
   subclass - StrEnum already had the equivalent str-comparison special
   case, but IntEnum was missing its own `_is_int_enum` marker entirely.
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


def test_member_in_enum_class(capsys):
    code = """
import enum

class Color(enum.Enum):
    RED = 1
    GREEN = 2

print(Color.RED in Color)
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["True"]


def test_intenum_equals_plain_int(capsys):
    code = """
import enum

class IntColor(enum.IntEnum):
    RED = 1

print(IntColor.RED == 1)
print(IntColor.RED + 1)
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["True", "2"]
