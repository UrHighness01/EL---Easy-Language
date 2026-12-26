"""Regression test: int()/float() on a PythonObject (an FFI-wrapped real
Python object, e.g. ipaddress.IPv4Address) raised "int() argument must be
a string, a bytes-like object or a real number, not 'PythonObject'" -
PythonObject had no __int__/__index__/__float__ delegation to the real
wrapped object's own dunders, even though attribute access and arithmetic
operators were already delegated.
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


def test_int_on_wrapped_ip_address():
    code = """
import ipaddress
a = ipaddress.ip_address("192.168.1.1")
r = int(a)
"""
    interp = run_code(code)
    assert interp.env.get('r') == 3232235777


def test_ip_network_contains_and_num_addresses():
    code = """
import ipaddress
n = ipaddress.ip_network("192.168.1.0/24")
a = ipaddress.ip_address("192.168.1.1")
num = n.num_addresses
contained = a in n
"""
    interp = run_code(code)
    assert interp.env.get('num') == 256
    assert interp.env.get('contained') is True
