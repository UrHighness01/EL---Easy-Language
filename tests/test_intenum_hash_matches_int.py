"""Regression test: IntEnum/IntFlag members must hash equal to their
underlying int value, since real Python's IntEnum/IntFlag are genuine
int subclasses that compare equal to plain ints (`Color.RED == 1`).
Python requires equal objects to have equal hashes, so dict/set
lookups mixing a member and its bare int value must agree -
`d[Color.RED] = "x"` then `d[1]` (or `1 in d`) must find it. Plain
Enum/Flag members (not int-mixed-in) must keep hashing by
(class, name) as before, since they are NOT int-equal.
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


def test_intenum_hash_matches_plain_int(capsys):
    code = """
import enum

class Color(enum.IntEnum):
    RED = 1
    GREEN = 2

print(hash(Color.RED) == hash(1))

d = {}
d[Color.RED] = "red"
print(d[1])
print(1 in d)
print(Color.RED in d)
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["True", "red", "True", "True"]


def test_intflag_hash_matches_plain_int(capsys):
    code = """
import enum

class IF(enum.IntFlag):
    A = 1
    B = 2

print(hash(IF.A) == hash(1))

d = {}
d[IF.A] = "a"
print(1 in d)
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["True", "True"]


def test_plain_enum_hash_not_forced_to_int(capsys):
    code = """
import enum

class Color(enum.Enum):
    RED = 1
    GREEN = 2

d = {}
d[Color.RED] = "red"
print(1 in d)
print(Color.RED in d)
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["False", "True"]
