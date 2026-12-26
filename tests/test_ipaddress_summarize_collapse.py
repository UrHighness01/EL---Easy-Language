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


def test_ipv4_interface_and_error_classes_exposed():
    """IPv4Interface/IPv6Interface, AddressValueError/NetmaskValueError
    and IPV4LENGTH/IPV6LENGTH were missing from el/stdlib/ipaddress.py."""
    code = """
import ipaddress
i = ipaddress.IPv4Interface("192.168.1.1/24")
ip_str = str(i.ip)
net_str = str(i.network)
i6 = ipaddress.IPv6Interface("2001:db8::1/64")
v6ip = str(i6.ip)
lens = (ipaddress.IPV4LENGTH, ipaddress.IPV6LENGTH)
caught = false
try:
    ipaddress.IPv4Address("999.1.1.1")
except ipaddress.AddressValueError:
    caught = true
"""
    interp = run_code(code)
    env = interp.env.values
    assert env["ip_str"] == "192.168.1.1"
    assert env["net_str"] == "192.168.1.0/24"
    assert env["v6ip"] == "2001:db8::1"
    assert env["lens"] == (32, 128)
    assert env["caught"] is True
