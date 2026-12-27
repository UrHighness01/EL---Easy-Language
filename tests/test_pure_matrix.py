"""Tests for pure EL matrix module (matrix.el) — linear algebra."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


def test_identity(monkeypatch):
    env = run("""
import matrix
m = matrix.matrix_identity(3)
r00 = matrix.matrix_get(m, 0, 0)
r11 = matrix.matrix_get(m, 1, 1)
r22 = matrix.matrix_get(m, 2, 2)
r01 = matrix.matrix_get(m, 0, 1)
""", monkeypatch)
    assert env["r00"] == 1
    assert env["r11"] == 1
    assert env["r22"] == 1
    assert env["r01"] == 0


def test_zeros(monkeypatch):
    env = run("""
import matrix
m = matrix.matrix_zeros(2, 3)
rows = matrix.matrix_rows(m)
cols = matrix.matrix_cols(m)
v = matrix.matrix_get(m, 1, 2)
""", monkeypatch)
    assert env["rows"] == 2
    assert env["cols"] == 3
    assert env["v"] == 0


def test_add(monkeypatch):
    env = run("""
import matrix
a = [[1, 2], [3, 4]]
b = [[5, 6], [7, 8]]
c = matrix.matrix_add(a, b)
v00 = matrix.matrix_get(c, 0, 0)
v11 = matrix.matrix_get(c, 1, 1)
""", monkeypatch)
    assert env["v00"] == 6
    assert env["v11"] == 12


def test_mul(monkeypatch):
    env = run("""
import matrix
a = [[1, 2], [3, 4]]
b = [[1, 0], [0, 1]]
c = matrix.matrix_mul(a, b)
v00 = matrix.matrix_get(c, 0, 0)
v01 = matrix.matrix_get(c, 0, 1)
""", monkeypatch)
    assert env["v00"] == 1
    assert env["v01"] == 2


def test_transpose(monkeypatch):
    env = run("""
import matrix
a = [[1, 2, 3], [4, 5, 6]]
t = matrix.matrix_transpose(a)
rows = matrix.matrix_rows(t)
cols = matrix.matrix_cols(t)
v = matrix.matrix_get(t, 2, 1)
""", monkeypatch)
    assert env["rows"] == 3
    assert env["cols"] == 2
    assert env["v"] == 6


def test_trace(monkeypatch):
    env = run("""
import matrix
a = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
t = matrix.matrix_trace(a)
""", monkeypatch)
    assert env["t"] == 15


def test_det2x2(monkeypatch):
    env = run("""
import matrix
a = [[1, 2], [3, 4]]
d = matrix.matrix_det2x2(a)
""", monkeypatch)
    assert env["d"] == -2


def test_det3x3(monkeypatch):
    env = run("""
import matrix
a = [[1, 2, 3], [4, 5, 6], [7, 8, 10]]
d = matrix.matrix_det3x3(a)
""", monkeypatch)
    assert env["d"] == -3


def test_inverse2x2(monkeypatch):
    env = run("""
import matrix
a = [[2, 1], [1, 1]]
inv = matrix.matrix_inverse2x2(a)
# Should satisfy A @ A^-1 = I
prod = matrix.matrix_mul(a, inv)
v00 = matrix.matrix_get(prod, 0, 0)
v11 = matrix.matrix_get(prod, 1, 1)
""", monkeypatch)
    assert abs(env["v00"] - 1.0) < 1e-10
    assert abs(env["v11"] - 1.0) < 1e-10


def test_dot_product(monkeypatch):
    env = run("""
import matrix
v1 = [1, 2, 3]
v2 = [4, 5, 6]
d = matrix.matrix_dot(v1, v2)
""", monkeypatch)
    assert env["d"] == 32


def test_vector_cross3(monkeypatch):
    env = run("""
import matrix
v1 = [1, 0, 0]
v2 = [0, 1, 0]
cross = matrix.vector_cross3(v1, v2)
""", monkeypatch)
    assert env["cross"] == [0, 0, 1]


def test_vector_norm(monkeypatch):
    env = run("""
import matrix
v = [3, 4]
n = matrix.vector_norm(v)
""", monkeypatch)
    assert abs(env["n"] - 5.0) < 1e-10


def test_solve(monkeypatch):
    env = run("""
import matrix
A = [[2, 1], [1, 3]]
b = [5, 10]
x = matrix.matrix_solve(A, b)
""", monkeypatch)
    x = env["x"]
    assert abs(x[0] - 1.0) < 1e-8
    assert abs(x[1] - 3.0) < 1e-8


def test_rank(monkeypatch):
    env = run("""
import matrix
a = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
r = matrix.matrix_rank(a)
""", monkeypatch)
    assert env["r"] == 2  # rank-deficient matrix


def test_linspace(monkeypatch):
    env = run("""
import matrix
lst = matrix.linspace(0, 1, 5)
count = len(lst)
first = lst[0]
last = lst[4]
""", monkeypatch)
    assert env["count"] == 5
    assert abs(env["first"] - 0.0) < 1e-10
    assert abs(env["last"] - 1.0) < 1e-10


def test_flatten_reshape(monkeypatch):
    env = run("""
import matrix
m = [[1, 2, 3], [4, 5, 6]]
flat = matrix.matrix_flatten(m)
m2 = matrix.matrix_reshape(flat, 3, 2)
rows = matrix.matrix_rows(m2)
cols = matrix.matrix_cols(m2)
""", monkeypatch)
    assert env["flat"] == [1, 2, 3, 4, 5, 6]
    assert env["rows"] == 3
    assert env["cols"] == 2


def test_hstack(monkeypatch):
    env = run("""
import matrix
a = [[1, 2], [3, 4]]
b = [[5], [6]]
c = matrix.matrix_hstack(a, b)
cols = matrix.matrix_cols(c)
""", monkeypatch)
    assert env["cols"] == 3


def test_is_symmetric(monkeypatch):
    env = run("""
import matrix
a = [[1, 2, 3], [2, 4, 5], [3, 5, 6]]
b = [[1, 2], [3, 4]]
sa = matrix.matrix_is_symmetric(a)
sb = matrix.matrix_is_symmetric(b)
""", monkeypatch)
    assert env["sa"] is True
    assert env["sb"] is False


def test_to_str(monkeypatch):
    # matrix_to_str previously crashed: it called list.join(sep) instead of
    # sep.join(list), and EL's .join is only a string method.
    env = run("""
import matrix
m = [[1, -2], [3, 4]]
s = matrix.matrix_to_str(m)
""", monkeypatch)
    assert env["s"] == "[ 1  -2 ]\n[ 3   4 ]"
