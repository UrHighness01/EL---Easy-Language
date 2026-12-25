"""Regression test: adjacent string/bytes literals must concatenate at
parse time, matching Python's implicit string-literal concatenation
(e.g. "a" "b" == "ab") - previously the parser only ever consumed a
single STRING/BYTES token in primary(), silently discarding every
literal after the first, so `print("a" "b")` crashed with "Expected
')'" (the leftover literal confused the surrounding call's argument
parsing) and `x = "a" "b"` silently assigned just "a".
"""
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_adjacent_string_literals_on_same_line_concatenate():
    interp = run('x = "a" "b" "c"')
    assert interp.env.get('x') == "abc"


def test_adjacent_string_literals_inside_call_concatenate():
    interp = run('''
y = len("multi" "line")
''')
    assert interp.env.get('y') == len("multiline")


def test_adjacent_string_literals_across_line_break_inside_parens():
    interp = run('''
x = ("multi"
     "line")
''')
    assert interp.env.get('x') == "multiline"


def test_adjacent_byte_literals_concatenate():
    interp = run('x = b"a" b"b"')
    assert interp.env.get('x') == b"ab"
