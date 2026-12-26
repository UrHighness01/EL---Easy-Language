"""Regression test: hashlib.sha256() (and friends) required a `data`
argument, so the common incremental-hashing use case - create with no
data, call .update() per chunk, then .hexdigest() - wasn't reachable at
all ("sha256() missing 1 required positional argument: 'data'"). Calling
with data still returns the hexdigest string directly, unchanged, for
backward compatibility with existing callers.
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


def test_incremental_update_matches_one_shot(capsys):
    code = """
import hashlib

h = hashlib.sha256()
h.update(b"hello ")
h.update(b"world")
print(h.hexdigest())
print(h.hexdigest() == hashlib.sha256("hello world"))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == [
        "b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9",
        "True",
    ]


def test_missing_hashlib_algorithms_and_kdf_fns():
    """hashlib.sha224/sha384/sha3_224/sha3_384/sha3_512/shake_128/
    shake_256/algorithms_guaranteed/pbkdf2_hmac/scrypt were all missing
    from the EL hashlib wrapper ("Attribute ... not found")."""
    code = """
import hashlib
a224 = hashlib.sha224(b"abc")
a384 = hashlib.sha384(b"abc")
a3_224 = hashlib.sha3_224(b"abc")
a3_384 = hashlib.sha3_384(b"abc")
a3_512 = hashlib.sha3_512(b"abc")
shake = hashlib.shake_128(b"abc", 16)
h = hashlib.shake_256(b"abc")
shake2 = h.hexdigest(8)
guaranteed = "sha256" in hashlib.algorithms_guaranteed
dk = hashlib.pbkdf2_hmac("sha256", b"password", b"salt", 1000)
sk = hashlib.scrypt(b"password", b"salt", 16, 8, 1)
"""
    interp = run_code(code)
    env = interp.env.values
    import hashlib as _h
    assert env["a224"] == _h.sha224(b"abc").hexdigest()
    assert env["a384"] == _h.sha384(b"abc").hexdigest()
    assert env["a3_224"] == _h.sha3_224(b"abc").hexdigest()
    assert env["a3_384"] == _h.sha3_384(b"abc").hexdigest()
    assert env["a3_512"] == _h.sha3_512(b"abc").hexdigest()
    assert env["shake"] == _h.shake_128(b"abc").hexdigest(16)
    assert env["shake2"] == _h.shake_256(b"abc").hexdigest(8)
    assert env["guaranteed"] is True
    assert env["dk"] == _h.pbkdf2_hmac("sha256", b"password", b"salt", 1000)
    assert len(env["sk"]) == 64
