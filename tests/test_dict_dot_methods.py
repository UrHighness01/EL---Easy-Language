"""Regression test: an EL dict value is represented as a plain Python
dict, the same representation used internally for module namespaces, so
attribute access on it (`d.get(...)`, `d.clear()`) was always treated as
a module-namespace key lookup and raised "Attribute '...' not found" for
any dict method whose name wasn't already a key - even though native list
methods (`l.append(...)`) already worked via dot-call syntax. Fixed by
falling back to the real dict method (by name) when the attribute isn't
present as a key, mirroring how list methods are already dispatched.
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


def test_dict_get_via_dot():
    interp = run_code('d = {"a": 1}\nr = d.get("a")')
    assert interp.env.get("r") == 1


def test_dict_clear_via_dot():
    interp = run_code('d = {"a": 1}\nd.clear()')
    assert interp.env.get("d") == {}


def test_dict_pop_via_dot():
    interp = run_code('d = {"a": 1, "b": 2}\nr = d.pop("a")')
    assert interp.env.get("r") == 1
    assert interp.env.get("d") == {"b": 2}


def test_dict_items_via_dot():
    interp = run_code('d = {"a": 1}\nr = list(d.items())')
    assert interp.env.get("r") == [("a", 1)]


def test_real_key_named_like_a_method_still_wins():
    # If a dict actually has a key with that name, the key lookup takes
    # priority over the native method fallback (matching how module
    # namespaces already behave).
    interp = run_code('d = {"get": 42}\nr = d.get')
    assert interp.env.get("r") == 42
