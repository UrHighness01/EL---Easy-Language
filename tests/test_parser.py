from el.lexer import Lexer
from el.parser import Parser
from el.ast_nodes import Block, Assign, Binary, Literal, Var


def parse(src: str) -> Block:
    toks = Lexer(src).lex()
    return Parser(toks).parse()


def test_assign_add():
    ast = parse("x = 1 + 2\n")
    assert isinstance(ast, Block)
    stmt = ast.statements[0]
    assert isinstance(stmt, Assign)
    assert stmt.name == "x"
    assert isinstance(stmt.value, Binary)
    assert stmt.value.op == "+"
    assert isinstance(stmt.value.left, Literal) and stmt.value.left.value == 1
    assert isinstance(stmt.value.right, Literal) and stmt.value.right.value == 2


# ── Trailing commas (Python-compat) ──────────────────────────────────────────

def _run(src: str):
    from el.interpreter import Interpreter
    interp = Interpreter()
    interp.exec(parse(src))
    return interp.env.values


def test_trailing_comma_in_list_literal():
    env = _run("x = [1, 2, 3,]\n")
    assert env["x"] == [1, 2, 3]


def test_trailing_comma_in_multiline_list_literal():
    env = _run("x = [\n    1,\n    2,\n    3,\n]\n")
    assert env["x"] == [1, 2, 3]


def test_trailing_comma_in_tuple_literal():
    env = _run("x = (1, 2, 3,)\n")
    assert env["x"] == (1, 2, 3)


def test_trailing_comma_in_dict_literal():
    env = _run('x = {"a": 1, "b": 2,}\n')
    assert env["x"] == {"a": 1, "b": 2}


def test_trailing_comma_in_set_literal():
    env = _run("x = {1, 2, 3,}\n")
    assert env["x"] == {1, 2, 3}


def test_trailing_comma_in_call_args():
    env = _run("def f(a, b, c):\n    return a + b + c\nx = f(1, 2, 3,)\n")
    assert env["x"] == 6


def test_trailing_comma_in_def_params():
    env = _run("def f(a, b,):\n    return a + b\nx = f(1, 2)\n")
    assert env["x"] == 3


def test_no_trailing_comma_still_works_everywhere():
    env = _run("""
def f(a, b, c):
    return a + b + c
x = [[1, 2, 3], (1, 2, 3), {"a": 1}, {1, 2, 3}, f(1, 2, 3)]
""")
    assert env["x"] == [[1, 2, 3], (1, 2, 3), {"a": 1}, {1, 2, 3}, 6]


# ── Slice assignment / slice deletion ───────────────────────────────────────

def test_slice_assignment_basic():
    env = _run("s = [1, 2, 3, 4, 5]\ns[1:3] = [9, 9]\nx = s\n")
    assert env["x"] == [1, 9, 9, 4, 5]


def test_slice_assignment_with_step():
    env = _run("s = [1, 2, 3, 4, 5]\ns[::2] = [9, 9, 9]\nx = s\n")
    assert env["x"] == [9, 2, 9, 4, 9]


def test_slice_assignment_changes_length():
    env = _run("s = [1, 2, 3, 4, 5]\ns[1:3] = [8, 8, 8, 8]\nx = s\n")
    assert env["x"] == [1, 8, 8, 8, 8, 4, 5]


def test_slice_deletion_basic():
    env = _run("s = [1, 2, 3, 4, 5]\ndel s[1:3]\nx = s\n")
    assert env["x"] == [1, 4, 5]


def test_slice_deletion_with_step():
    env = _run("s = [1, 2, 3, 4, 5, 6]\ndel s[::2]\nx = s\n")
    assert env["x"] == [2, 4, 6]
