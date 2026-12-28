"""Regression test: hmac.new(key, msg, digestmod) crashed whenever
digestmod was an EL-FFI-wrapped callable (e.g. hashlib.sha256, the
common case) - el/stdlib/hmac.py passed it straight through to real
Python's hmac.new(), which calls it bare internally
(`self.digest_cons()`), but the wrapped PythonFunction only supports
EL's own (interp, args) calling convention, raising "PythonFunction.
__call__() missing 2 required positional arguments: 'interp' and
'args'" instead of actually hashing.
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


def test_hmac_new_with_hashlib_digestmod():
    code = """
import hmac
import hashlib
h = hmac.new(b"key", b"message", hashlib.sha256)
r = h.hexdigest()
"""
    interp = run_code(code)
    import hmac as _real_hmac
    import hashlib as _real_hashlib
    expected = _real_hmac.new(b"key", b"message", _real_hashlib.sha256).hexdigest()
    assert interp.env.get('r') == expected


def test_hmac_digest_with_hashlib_digestmod():
    code = """
import hmac
import hashlib
r = hmac.digest(b"key", b"message", hashlib.sha256)
"""
    interp = run_code(code)
    import hmac as _real_hmac
    import hashlib as _real_hashlib
    expected = _real_hmac.digest(b"key", b"message", _real_hashlib.sha256)
    assert interp.env.get('r') == expected


def test_hmac_new_with_python_method_digestmod():
    """A callable attribute reached via a PythonObject (e.g. a Python
    module returned by importlib.import_module) is wrapped as a
    PythonMethod rather than PythonFunction; hmac.new/digest must
    unwrap it too instead of crashing with a missing-interp/args error."""
    code = """
import hmac
import importlib
hm = importlib.import_module("hashlib")
h = hmac.new(b"key", b"message", hm.sha256)
r = h.hexdigest()
d = hmac.digest(b"key", b"message", hm.sha256)
"""
    interp = run_code(code)
    import hmac as _real_hmac
    import hashlib as _real_hashlib
    expected = _real_hmac.new(b"key", b"message", _real_hashlib.sha256).hexdigest()
    assert interp.env.get('r') == expected
    assert interp.env.get('d') == _real_hmac.digest(
        b"key", b"message", _real_hashlib.sha256)


def test_hmac_new_with_string_digestmod_still_works():
    code = """
import hmac
h = hmac.new(b"key", b"message", "sha256")
r = h.hexdigest()
"""
    interp = run_code(code)
    import hmac as _real_hmac
    expected = _real_hmac.new(b"key", b"message", "sha256").hexdigest()
    assert interp.env.get('r') == expected
