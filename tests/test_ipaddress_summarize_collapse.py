"""Regression test: ipaddress.summarize_address_range() and
collapse_addresses() were entirely missing from el/stdlib/ipaddress.py's
FFI wrapper - only the basic constructors were exposed.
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


def test_summarize_address_range():
    code = """
import ipaddress
r = ipaddress.summarize_address_range(ipaddress.ip_address("192.0.2.0"), ipaddress.ip_address("192.0.2.130"))
strs = []
for net in r:
    strs.append(str(net))
"""
    interp = run_code(code)
    assert interp.env.get('strs') == ["192.0.2.0/25", "192.0.2.128/31", "192.0.2.130/32"]


def test_collapse_addresses():
    code = """
import ipaddress
r = ipaddress.collapse_addresses([ipaddress.ip_network("192.0.2.0/25"), ipaddress.ip_network("192.0.2.128/25")])
strs = []
for net in r:
    strs.append(str(net))
"""
    interp = run_code(code)
    assert interp.env.get('strs') == ["192.0.2.0/24"]
