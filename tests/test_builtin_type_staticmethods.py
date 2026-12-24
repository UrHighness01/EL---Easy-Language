"""Regression test: `str.maketrans(...)` (and similarly, any other
classmethod/staticmethod on a builtin-type wrapper such as `str`/`int`)
raised "Left side of '.' must be a module, class, or instance" - the
`str` global is a BuiltinFunction wrapper tagged with `_python_type`
(used so isinstance()/issubclass()/repr() see the real type), but
attribute access on it never consulted that tagged type for its own
attributes.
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


def test_str_maketrans_and_translate():
    interp = run_code("""
table = str.maketrans("abc", "xyz")
r = "abcabc".translate(table)
""")
    assert interp.env.get("r") == "xyzxyz"


def test_str_maketrans_delete_chars():
    interp = run_code("""
table = str.maketrans("", "", "aeiou")
r = "hello world".translate(table)
""")
    assert interp.env.get("r") == "hll wrld"


def test_bytes_fromhex():
    # Regression: `bytes`/`bytearray`/`list`/`set`/`tuple`/`frozenset`
    # are deliberately kept as plain bare-callable functions (not
    # BuiltinFunction wrapper instances), so bytes.fromhex(...) still
    # raised "Left side of '.' must be a module, class, or instance"
    # even after the str.maketrans fix above, since that fix only
    # checked isinstance(left_val, BuiltinFunction).
    interp = run_code('r = bytes.fromhex("48656c6c6f")')
    assert interp.env.get("r") == b"Hello"


def test_bytearray_fromhex():
    interp = run_code('r = bytearray.fromhex("48656c6c6f")')
    assert interp.env.get("r") == bytearray(b"Hello")
