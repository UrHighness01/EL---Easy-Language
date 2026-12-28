"""Tests for pure EL unittest module (pure_stdlib/unittest.el)."""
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


# ── TestCase creation ─────────────────────────────────────────────────────────

def test_testcase_creation(monkeypatch):
    env = run("""
import unittest
tc = unittest.TestCase("test_add")
name = tc["name"]
""", monkeypatch)
    assert env["name"] == "test_add"


def test_testcase_has_fields(monkeypatch):
    env = run("""
import unittest
tc = unittest.TestCase("test_foo")
has_name = "name" in tc
has_passed = "passed" in tc
has_failed = "failed" in tc
has_errors = "errors" in tc
""", monkeypatch)
    assert env["has_name"] is True
    assert env["has_passed"] is True
    assert env["has_failed"] is True
    assert env["has_errors"] is True


# ── assertEqual / assertNotEqual ──────────────────────────────────────────────

def test_assert_equal_passes(monkeypatch):
    env = run("""
import unittest
result = unittest.assertEqual(42, 42, null)
""", monkeypatch)
    assert env["result"] is None


def test_assert_equal_fails(monkeypatch):
    env = run("""
import unittest
error = null
try:
    unittest.assertEqual(42, 43, "not equal")
except e:
    error = e
""", monkeypatch)
    assert env["error"] is not None


def test_assert_not_equal_passes(monkeypatch):
    env = run("""
import unittest
result = unittest.assertNotEqual(42, 43, null)
""", monkeypatch)
    assert env["result"] is None


def test_assert_not_equal_fails(monkeypatch):
    env = run("""
import unittest
error = null
try:
    unittest.assertNotEqual(42, 42, "equal")
except e:
    error = e
""", monkeypatch)
    assert env["error"] is not None


def test_assert_equal_strings(monkeypatch):
    env = run("""
import unittest
unittest.assertEqual("hello", "hello", null)
""", monkeypatch)
    assert True


def test_assert_equal_lists(monkeypatch):
    env = run("""
import unittest
unittest.assertEqual([1, 2, 3], [1, 2, 3], null)
""", monkeypatch)
    assert True


def test_assert_equal_dicts(monkeypatch):
    env = run("""
import unittest
unittest.assertEqual({"a": 1}, {"a": 1}, null)
""", monkeypatch)
    assert True


# ── assertTrue / assertFalse ──────────────────────────────────────────────────

def test_assert_true_passes(monkeypatch):
    env = run("""
import unittest
unittest.assertTrue(true, null)
""", monkeypatch)
    assert True


def test_assert_true_fails(monkeypatch):
    env = run("""
import unittest
error = null
try:
    unittest.assertTrue(false, "not true")
except e:
    error = e
""", monkeypatch)
    assert env["error"] is not None


def test_assert_false_passes(monkeypatch):
    env = run("""
import unittest
unittest.assertFalse(false, null)
""", monkeypatch)
    assert True


def test_assert_false_fails(monkeypatch):
    env = run("""
import unittest
error = null
try:
    unittest.assertFalse(true, "not false")
except e:
    error = e
""", monkeypatch)
    assert env["error"] is not None


# ── assertIn / assertNotIn ────────────────────────────────────────────────────

def test_assert_in_passes(monkeypatch):
    env = run("""
import unittest
unittest.assertIn(2, [1, 2, 3], null)
""", monkeypatch)
    assert True


def test_assert_in_fails(monkeypatch):
    env = run("""
import unittest
error = null
try:
    unittest.assertIn(99, [1, 2, 3], "not found")
except e:
    error = e
""", monkeypatch)
    assert env["error"] is not None


def test_assert_not_in_passes(monkeypatch):
    env = run("""
import unittest
unittest.assertNotIn(99, [1, 2, 3], null)
""", monkeypatch)
    assert True


def test_assert_in_string(monkeypatch):
    env = run("""
import unittest
unittest.assertIn("lo", "hello", null)
""", monkeypatch)
    assert True


# ── assertAlmostEqual ─────────────────────────────────────────────────────────

def test_assert_almost_equal_passes(monkeypatch):
    env = run("""
import unittest
unittest.assertAlmostEqual(3.14159, 3.1416, 3, null)
""", monkeypatch)
    assert True


def test_assert_almost_equal_fails(monkeypatch):
    env = run("""
import unittest
error = null
try:
    unittest.assertAlmostEqual(3.14, 3.2, 1, "too different")
except e:
    error = e
""", monkeypatch)
    assert env["error"] is not None


# ── assertRaises ──────────────────────────────────────────────────────────────

def test_assert_raises_passes(monkeypatch):
    env = run("""
import unittest
def raise_err():
    raise "error!"
result = unittest.assertRaises(null, raise_err, [])
""", monkeypatch)
    assert env["result"] is None


def test_assert_raises_no_exception(monkeypatch):
    env = run("""
import unittest
def noop():
    pass
error = null
try:
    unittest.assertRaises(null, noop, [])
except e:
    error = e
""", monkeypatch)
    assert env["error"] is not None


# ── Running tests ─────────────────────────────────────────────────────────────

def test_run_test_pass(monkeypatch):
    env = run("""
import unittest
def my_test(tc):
    unittest.assertEqual(1 + 1, 2, "math works")

result = unittest.run_test("my_test", my_test)
status = result["status"]
""", monkeypatch)
    assert env["status"] == "passed"


def test_run_test_fail(monkeypatch):
    env = run("""
import unittest
def my_test(tc):
    unittest.assertEqual(1, 2, "should fail")

result = unittest.run_test("failing_test", my_test)
status = result["status"]
""", monkeypatch)
    assert env["status"] == "failed"


def test_run_test_error(monkeypatch):
    env = run("""
import unittest
def my_test(tc):
    raise "unexpected error!"

result = unittest.run_test("error_test", my_test)
status = result["status"]
""", monkeypatch)
    # In EL, all exceptions during test execution are caught as "failed"
    assert env["status"] == "failed"


def test_run_test_result_keys(monkeypatch):
    env = run("""
import unittest
def my_test(tc):
    unittest.assertEqual(1, 1, null)

result = unittest.run_test("test_ok", my_test)
has_name = "name" in result
has_status = "status" in result
name = result["name"]
""", monkeypatch)
    assert env["has_name"] is True
    assert env["has_status"] is True
    assert env["name"] == "test_ok"


# ── run_all ───────────────────────────────────────────────────────────────────

def test_run_all_passes(monkeypatch):
    env = run("""
import unittest
def test_a(tc):
    unittest.assertEqual(1, 1, null)
def test_b(tc):
    unittest.assertEqual(2, 2, null)

tc_a = unittest.TestCase("test_a")
tc_b = unittest.TestCase("test_b")
tc_a["fn"] = test_a
tc_b["fn"] = test_b

result = unittest.run_all([tc_a, tc_b])
total = result["total"]
passed = result["passed"]
failed = result["failed"]
""", monkeypatch)
    assert env["total"] == 2
    assert env["passed"] == 2
    assert env["failed"] == 0


def test_run_all_mixed(monkeypatch):
    env = run("""
import unittest
def test_ok(tc):
    unittest.assertEqual(1, 1, null)
def test_bad(tc):
    unittest.assertEqual(1, 2, "oops")

tc1 = unittest.TestCase("test_ok")
tc2 = unittest.TestCase("test_bad")
tc1["fn"] = test_ok
tc2["fn"] = test_bad

result = unittest.run_all([tc1, tc2])
total = result["total"]
passed = result["passed"]
failed = result["failed"]
errors = result["errors"]
""", monkeypatch)
    assert env["total"] == 2
    assert env["passed"] == 1
    assert env["failed"] == 1
    assert env["errors"] == 0


# ── Summary ───────────────────────────────────────────────────────────────────

def test_summary_format(monkeypatch):
    env = run("""
import unittest
results = {"total": 5, "passed": 4, "failed": 1, "errors": 0}
summary = unittest.summary(results)
""", monkeypatch)
    s = env["summary"]
    assert "5" in str(s)
    assert "4" in str(s)
    assert "1" in str(s)


def test_summary_all_pass(monkeypatch):
    env = run("""
import unittest
results = {"total": 3, "passed": 3, "failed": 0, "errors": 0}
summary = unittest.summary(results)
""", monkeypatch)
    s = env["summary"]
    assert "3" in str(s)


# ── Regression: assertAlmostEqual rounding boundary ───────────────────────────

def test_assert_almost_equal_rounding_boundary(monkeypatch):
    # abs(1.0004 - 1.0006) == 0.0002, within 3 places, even though the two
    # values round to different 3-decimal grids independently.
    env = run("""
import unittest
result = unittest.assertAlmostEqual(1.0004, 1.0006, 3, null)
""", monkeypatch)
    assert env["result"] is None


def test_assert_almost_equal_negative_rounding_boundary(monkeypatch):
    env = run("""
import unittest
result = unittest.assertAlmostEqual(-1.0004, -1.0006, 3, null)
""", monkeypatch)
    assert env["result"] is None


# ── Regression: assertRaises forwards all positional args ─────────────────────

def test_assert_raises_forwards_multiple_args(monkeypatch):
    env = run("""
import unittest
def check(a, b):
    if b == 0:
        raise "divzero"
    return a / b

result = unittest.assertRaises(null, check, [1, 0])
""", monkeypatch)
    assert env["result"] is None


def test_assert_raises_multiple_args_no_exception(monkeypatch):
    # check(1, 2) does not raise; assertRaises must fail rather than invoking
    # check with only the first argument and swallowing the arity error.
    env = run("""
import unittest
def check(a, b):
    if b == 0:
        raise "divzero"
    return a / b

error = null
try:
    unittest.assertRaises(null, check, [1, 2])
except e:
    error = e
""", monkeypatch)
    assert env["error"] is not None
