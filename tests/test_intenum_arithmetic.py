"""Regression test: IntEnum/IntFlag members must support full int
arithmetic (mul/truediv/floordiv/mod/pow/neg/pos/abs), not just
add/sub, since real Python's IntEnum/IntFlag are genuine int
subclasses and support every int operator. Plain Enum/Flag members
must still reject these (TypeError), same as they already reject
add/sub/int()/ordering.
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


def test_intenum_full_arithmetic(capsys):
    code = """
import enum

class Color(enum.IntEnum):
    RED = 1
    GREEN = 2

print(Color.RED * 3)
print(3 * Color.RED)
print(Color.GREEN / 2)
print(Color.GREEN // 2)
print(7 % Color.GREEN)
print(Color.GREEN ** 3)
print(-Color.RED)
print(+Color.RED)
print(abs(Color.RED))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["3", "3", "1.0", "1", "1", "8", "-1", "1", "1"]


def test_intflag_full_arithmetic(capsys):
    code = """
import enum

class IF(enum.IntFlag):
    A = 1
    B = 2

print(IF.A * 4)
print(IF.B // 2)
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["4", "1"]


def test_plain_enum_rejects_extended_arithmetic(capsys):
    code = """
import enum

class Color(enum.Enum):
    RED = 1
    GREEN = 2

try:
    Color.RED * 3
    print("no error")
except TypeError:
    print("TypeError")

try:
    -Color.RED
    print("no error")
except TypeError:
    print("TypeError")

try:
    abs(Color.RED)
    print("no error")
except TypeError:
    print("TypeError")
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["TypeError", "TypeError", "TypeError"]


def test_plain_flag_rejects_extended_arithmetic(capsys):
    code = """
import enum

class F(enum.Flag):
    A = 1

try:
    F.A * 2
    print("no error")
except TypeError:
    print("TypeError")
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["TypeError"]
