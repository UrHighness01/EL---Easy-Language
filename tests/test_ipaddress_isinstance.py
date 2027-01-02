"""Regression test: isinstance(ip, ipaddress.IPv4Address) raised
"isinstance() arg 2 must be a class or tuple of classes".

ipaddress.IPv4Address/IPv6Address/IPv4Network/IPv6Network/IPv4Interface/
IPv6Interface are plain EL function factories (PythonFunction-wrapped),
not the real type itself, so they need the same `_python_type` tagging
el/stdlib/datetime.py's date/datetime already use. But tagging alone
wasn't enough: `_unwrap_type`'s `cls._python_type` attribute access goes
through PythonFunction.__getattr__, which re-wraps the real type (since
a type is itself callable) in *another* PythonFunction instead of
returning it raw - the exact same double-wrapping the interpreter's own
builtin-type attribute-access path already unwraps one extra level for,
but `_unwrap_type` (used by isinstance()/issubclass()) didn't.
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code, monkeypatch):
    monkeypatch.delenv("EL_PURE_STDLIB", raising=False)
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_isinstance_matches_ip_address_factory_result(monkeypatch):
    env = run("""
import ipaddress
ip = ipaddress.ip_address("1.2.3.4")
r = isinstance(ip, ipaddress.IPv4Address)
""", monkeypatch)
    assert env["r"] is True


def test_isinstance_rejects_wrong_ip_version(monkeypatch):
    env = run("""
import ipaddress
ip = ipaddress.ip_address("1.2.3.4")
r = isinstance(ip, ipaddress.IPv6Address)
""", monkeypatch)
    assert env["r"] is False


def test_isinstance_matches_ip_network(monkeypatch):
    env = run("""
import ipaddress
net = ipaddress.ip_network("1.2.3.0/24")
r = isinstance(net, ipaddress.IPv4Network)
""", monkeypatch)
    assert env["r"] is True


def test_isinstance_matches_ip_interface(monkeypatch):
    env = run("""
import ipaddress
iface = ipaddress.ip_interface("1.2.3.4/24")
r = isinstance(iface, ipaddress.IPv4Interface)
""", monkeypatch)
    assert env["r"] is True


def test_datetime_date_isinstance_still_works(monkeypatch):
    # Same _unwrap_type code path, already relied on by datetime.py's
    # own _python_type tagging - must keep working after the fix.
    env = run("""
import datetime
d = datetime.date(2024, 1, 1)
r = isinstance(d, datetime.date)
""", monkeypatch)
    assert env["r"] is True
