"""Regression test: range() bounds/step must follow the __index__
protocol instead of plain int() coercion.

Plain int() silently truncated floats and parsed numeric strings:
range(2.9) returned [0, 1], range("3") returned [0, 1, 2], and
range(1, 5, 1.5) returned [1, 2, 3, 4], where real Python raises
TypeError for every one of those. The custom-int-like ELInstance
__index__/__int__ dispatch range already supported must keep working.
"""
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


def run_expr(expr: str):
    return run(f"__result__ = {expr}")["__result__"]


def catches_type_error(expr: str) -> bool:
    env = run(f"""
caught = false
try:
    r = {expr}
except TypeError:
    caught = true
""")
    return env["caught"] is True


def test_range_valid_ints_unchanged():
    assert run_expr("range(3)") == [0, 1, 2]
    assert run_expr("range(1, 6, 2)") == [1, 3, 5]
    assert run_expr("range(5, 0, -2)") == [5, 3, 1]
    assert run_expr("range(0)") == []
    # bool is an int subclass in Python too, so range(True) is allowed.
    assert run_expr("range(true)") == [0]


def test_range_rejects_non_integer_bounds():
    for expr in (
        "range(2.9)",
        "range(0, 2.9)",
        "range(1, 5, 1.5)",
        'range("3")',
        'range(1, "3")',
        'range("1", "5", "2")',
    ):
        assert catches_type_error(expr), expr


def test_range_still_dispatches_dunder_index():
    env = run("""
class MyInt:
    def __init__(v):
        self.v = v
    def __index__():
        return self.v

result = range(MyInt(1), MyInt(4))
""")
    assert env["result"] == [1, 2, 3]
