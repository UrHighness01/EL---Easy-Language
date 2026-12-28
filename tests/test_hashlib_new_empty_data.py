"""Regression test: hashlib.new(name, data) used a truthiness check on
`data`, so passing empty data ("" or b"") skipped hashing and returned
the raw hash object instead of the hexdigest string - inconsistent with
hashlib.new(name, "abc") and with hashlib.sha256("").
"""
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_new_with_empty_str_returns_empty_hexdigest():
    env = run_code("""
import hashlib
h = hashlib.new("sha256", "")
is_str = type(h).__name__ == "str"
""")
    assert env["h"] == (
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    )
    assert env["is_str"] is True


def test_new_with_empty_bytes_returns_empty_hexdigest():
    env = run_code("""
import hashlib
h = hashlib.new("sha256", b"")
""")
    assert env["h"] == (
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    )


def test_new_with_data_matches_python():
    env = run_code("""
import hashlib
s = hashlib.new("sha256", "abc")
b = hashlib.new("md5", b"hello")
""")
    import hashlib as _h
    assert env["s"] == _h.new("sha256", b"abc").hexdigest()
    assert env["b"] == _h.new("md5", b"hello").hexdigest()


def test_new_without_data_still_returns_incremental_hash_object():
    env = run_code("""
import hashlib
h = hashlib.new("sha256")
h.update(b"hello")
d = h.hexdigest()
""")
    assert env["d"] == (
        "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824"
    )
