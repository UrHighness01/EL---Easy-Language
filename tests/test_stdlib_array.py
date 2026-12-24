"""Tests for the array stdlib module (el/stdlib/array.py).

Regression coverage: the array module didn't exist at all - 'import array'
always failed.
"""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


def test_array_create_and_index():
    env = run("""
import array
a = array.array('i', [1, 2, 3])
first = a[0]
""")
    assert env["first"] == 1


def test_array_append_and_list():
    env = run("""
import array
a = array.array('i', [1, 2, 3])
a.append(4)
result = list(a)
""")
    assert env["result"] == [1, 2, 3, 4]


def test_array_mutation_and_sum():
    env = run("""
import array
a = array.array('i', [1, 2, 3, 4])
a[1] = 99
total = sum(a)
length = len(a)
""")
    assert env["total"] == 107
    assert env["length"] == 4


def test_array_float_typecode():
    env = run("""
import array
b = array.array('d')
b.append(1.5)
b.append(2.5)
result = list(b)
""")
    assert env["result"] == [1.5, 2.5]
