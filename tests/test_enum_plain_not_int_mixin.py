"""Regression test: plain Enum/Flag members must NOT behave like ints.

Real Python's IntEnum and IntFlag are genuine int subclasses, so their
members support int(), ordering and int-equality - but plain Enum and
plain Flag are NOT int subclasses, so e.g. `int(Color.RED)` and
`Color.RED < Color.GREEN` raise TypeError, and `Flag.A == 1` is False.

el/pure_stdlib/enum.el previously gated all of int()/ordering/
arithmetic/int-equality on "self.value happens to be an int" (or, for
equality, on `_is_int_enum or _is_flag_enum`), which wrongly gave
plain Enum/Flag members this int-mixin behavior too. IntFlag also had
no `_is_int_enum` marker of its own (only `_is_flag_enum` inherited
from Flag), even though IntFlag is a real int subclass.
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


def test_plain_enum_rejects_int_mixin_behavior(capsys):
    code = """
import enum

class Color(enum.Enum):
    RED = 1
    GREEN = 2

print(Color.RED == 1)

try:
    int(Color.RED)
    print("no error")
except TypeError:
    print("TypeError")

try:
    Color.RED < Color.GREEN
    print("no error")
except TypeError:
    print("TypeError")
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["False", "TypeError", "TypeError"]


def test_plain_flag_rejects_int_equality(capsys):
    code = """
import enum

class F(enum.Flag):
    A = 1
    B = 2

print(F.A == 1)
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["False"]


def test_intflag_keeps_int_mixin_behavior(capsys):
    code = """
import enum

class IF(enum.IntFlag):
    A = 1
    B = 2

print(IF.A == 1)
print(int(IF.A))
print(IF.A < 5)
print(IF.A + 1)
print(IF.A | IF.B)
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    # Since Python 3.11, IntFlag is a real int subclass: str()/print()
    # show the bare int (inherited int.__str__), not the name-based
    # "IF.A|B" format - only repr() still shows names.
    assert out == ["True", "1", "True", "2", "3"]


def test_intenum_still_works(capsys):
    code = """
import enum

class IC(enum.IntEnum):
    RED = 1

print(IC.RED == 1)
print(int(IC.RED))
print(IC.RED < 2)
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["True", "1", "True"]
