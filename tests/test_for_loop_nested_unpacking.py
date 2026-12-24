"""Regression test: `for a, (b, c) in pairs:` (a nested tuple sub-
pattern inside a for-loop's target) raised a parse error ("Expected
variable name") - the for-loop target parser only ever accepted a flat
list of plain names/star-patterns, never a parenthesized sub-pattern.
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


def test_for_loop_one_level_nested_tuple_target(capsys):
    run_code("""
pairs = [(1, (2, 3)), (4, (5, 6))]
for a, (b, c) in pairs:
    print(a, b, c)
""")
    assert capsys.readouterr().out.strip().splitlines() == ["1 2 3", "4 5 6"]


def test_for_loop_nested_tuple_target_at_start(capsys):
    run_code("""
data = [((1, 2), 3)]
for (a, b), c in data:
    print(a, b, c)
""")
    assert capsys.readouterr().out.strip() == "1 2 3"


def test_for_loop_deeply_nested_tuple_target(capsys):
    run_code("""
data = [(1, (2, (3, 4)))]
for a, (b, (c, d)) in data:
    print(a, b, c, d)
""")
    assert capsys.readouterr().out.strip() == "1 2 3 4"


def test_for_loop_plain_and_star_targets_unaffected(capsys):
    run_code("""
for x in [1, 2]:
    print(x)
for a, b in [(1, 2), (3, 4)]:
    print(a, b)
for first, *rest in [[1, 2, 3]]:
    print(first, rest)
""")
    assert capsys.readouterr().out.strip().splitlines() == [
        "1", "2", "1 2", "3 4", "1 [2, 3]",
    ]
