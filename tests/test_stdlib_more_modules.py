"""Regression test: hmac, struct, ipaddress, numbers, and graphlib
weren't implemented at all ("Module '...' not found"). Also covers the
underlying FFI bug found via numbers.Integral: a real Python class/type
exposed as a module attribute (e.g. an ABCMeta-based abstract class)
got wrapped as an opaque PythonFunction instead of passing through as a
usable type, since every class is itself callable and so was caught by
python_to_el's generic "wrap callables" branch before ever reaching the
"pass real types through" case - breaking isinstance(x, numbers.Integral)
with "isinstance() arg 2 must be a class or tuple of classes".
"""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_hmac_hexdigest(monkeypatch):
    env = run("""
import hmac
r = hmac.new(b"key", b"message", "sha256").hexdigest()
""", monkeypatch)
    assert isinstance(env["r"], str) and len(env["r"]) == 64


def test_struct_pack_unpack_roundtrip(monkeypatch):
    env = run("""
import struct
packed = struct.pack("i", 42)
r = struct.unpack("i", packed)
""", monkeypatch)
    assert env["r"] == (42,)


def test_ipaddress_basic(monkeypatch):
    env = run("""
import ipaddress
addr = ipaddress.ip_address("192.168.1.1")
r_str = str(addr)
r_in = addr in ipaddress.ip_network("192.168.1.0/24")
""", monkeypatch)
    assert env["r_str"] == "192.168.1.1"
    assert env["r_in"] is True


def test_numbers_isinstance_integral(monkeypatch):
    env = run("""
import numbers
r_int = isinstance(5, numbers.Integral)
r_float = isinstance(5.0, numbers.Real)
r_not = isinstance("x", numbers.Integral)
""", monkeypatch)
    assert env["r_int"] is True
    assert env["r_float"] is True
    assert env["r_not"] is False


def test_graphlib_topological_sort(monkeypatch):
    env = run("""
import graphlib
ts = graphlib.TopologicalSorter({"b": {"a"}, "c": {"b"}})
r = list(ts.static_order())
""", monkeypatch)
    assert env["r"] == ["a", "b", "c"]


def test_real_class_passes_through_ffi_for_isinstance(monkeypatch):
    # Direct regression for the FFI ordering bug itself, independent of
    # which stdlib module exposes the class.
    env = run("""
from decimal import Decimal
r = isinstance(Decimal("1"), Decimal)
""", monkeypatch)
    assert env["r"] is True
