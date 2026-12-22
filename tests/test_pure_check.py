"""Tests for pure EL check module (pure_stdlib/check.el) - assertion helpers."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer(code); tokens = lexer.lex()
    parser = Parser(tokens); ast = parser.parse()
    interp = Interpreter(); interp.exec(ast)
    return interp.env.values


def test_equal_passes_and_fails(monkeypatch):
    env = run("""import check
check.equal(1, 1)
passed = true
try:
    check.equal(1, 2)
    failed = false
except e:
    failed = true
    msg = e
""", monkeypatch)
    assert env["passed"] is True
    assert env["failed"] is True
    assert "1" in env["msg"] and "2" in env["msg"]


def test_equal_custom_message(monkeypatch):
    env = run("""import check
try:
    check.equal(1, 2, "nope")
except e:
    msg = e
""", monkeypatch)
    assert env["msg"] == "AssertionError: nope"


def test_not_equal_passes_and_fails(monkeypatch):
    env = run("""import check
check.not_equal(1, 2)
passed = true
try:
    check.not_equal(1, 1)
    failed = false
except e:
    failed = true
""", monkeypatch)
    assert env["passed"] is True
    assert env["failed"] is True


def test_ok_passes_and_fails(monkeypatch):
    env = run("""import check
check.ok(true)
passed = true
try:
    check.ok(false)
    failed = false
except e:
    failed = true
""", monkeypatch)
    assert env["passed"] is True
    assert env["failed"] is True


def test_not_ok_passes_and_fails(monkeypatch):
    env = run("""import check
check.not_ok(false)
passed = true
try:
    check.not_ok(true)
    failed = false
except e:
    failed = true
""", monkeypatch)
    assert env["passed"] is True
    assert env["failed"] is True


def test_is_none_passes_and_fails(monkeypatch):
    env = run("""import check
check.is_none(null)
passed = true
try:
    check.is_none(1)
    failed = false
except e:
    failed = true
""", monkeypatch)
    assert env["passed"] is True
    assert env["failed"] is True


def test_is_not_none_passes_and_fails(monkeypatch):
    env = run("""import check
check.is_not_none(1)
passed = true
try:
    check.is_not_none(null)
    failed = false
except e:
    failed = true
""", monkeypatch)
    assert env["passed"] is True
    assert env["failed"] is True


def test_greater_passes_and_fails(monkeypatch):
    env = run("""import check
check.greater(5, 3)
passed = true
try:
    check.greater(3, 5)
    failed = false
except e:
    failed = true
try:
    check.greater(3, 3)
    eq_failed = false
except e:
    eq_failed = true
""", monkeypatch)
    assert env["passed"] is True
    assert env["failed"] is True
    assert env["eq_failed"] is True


def test_less_passes_and_fails(monkeypatch):
    env = run("""import check
check.less(3, 5)
passed = true
try:
    check.less(5, 3)
    failed = false
except e:
    failed = true
try:
    check.less(3, 3)
    eq_failed = false
except e:
    eq_failed = true
""", monkeypatch)
    assert env["passed"] is True
    assert env["failed"] is True
    assert env["eq_failed"] is True


def test_near_passes_and_fails(monkeypatch):
    env = run("""import check
check.near(1.0001, 1.0)
passed = true
try:
    check.near(1.5, 1.0)
    failed = false
except e:
    failed = true
""", monkeypatch)
    assert env["passed"] is True
    assert env["failed"] is True


def test_near_custom_epsilon(monkeypatch):
    env = run("""import check
check.near(1.05, 1.0, 0.1)
passed = true
try:
    check.near(1.05, 1.0, 0.01)
    failed = false
except e:
    failed = true
""", monkeypatch)
    assert env["passed"] is True
    assert env["failed"] is True


def test_in_list_passes_and_fails(monkeypatch):
    env = run("""import check
check.in_list(2, [1, 2, 3])
passed = true
try:
    check.in_list(99, [1, 2, 3])
    failed = false
except e:
    failed = true
""", monkeypatch)
    assert env["passed"] is True
    assert env["failed"] is True


def test_in_list_empty_list(monkeypatch):
    env = run("""import check
try:
    check.in_list(1, [])
    failed = false
except e:
    failed = true
""", monkeypatch)
    assert env["failed"] is True
