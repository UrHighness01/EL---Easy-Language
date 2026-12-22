"""Tests for pure EL hash module (pure_stdlib/hashes.el).

Expected values are computed from independent Python re-implementations of
each algorithm's documented formula (not derived from the EL code itself),
so these tests catch divergence between the spec and the implementation.
"""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer(code); tokens = lexer.lex()
    parser = Parser(tokens); ast = parser.parse()
    interp = Interpreter(); interp.exec(ast)
    return interp.env.values


def ref_djb2(s):
    h = 5381
    for c in s:
        h = ((h << 5) + h) + ord(c)
        h = h % 2147483648
    return h


def ref_sdbm(s):
    h = 0
    for c in s:
        h = ord(c) + (h << 6) + (h << 16) - h
        h = h % 2147483648
    return h


def ref_fnv1a(s):
    h = 2166136261
    for c in s:
        h = (h ^ ord(c)) * 16777619
        h = h % 4294967296
    return h


def ref_crc8(s):
    h = 0
    for c in s:
        h = (h ^ ord(c)) % 256
        h = ((h << 1) ^ (h >> 7) * 0x07) % 256
    return h % 256


def ref_sum32(s):
    return sum(ord(c) for c in s) % 4294967296


def ref_hex(n):
    if n == 0:
        return "0"
    digits = "0123456789abcdef"
    result = ""
    while n > 0:
        result = digits[n % 16] + result
        n //= 16
    return result


SAMPLES = ["", "a", "hello", "EL language", "The quick brown fox", "aaaaaaaaaa"]


def _check(monkeypatch, fn_name, ref_fn):
    for s in SAMPLES:
        env = run(f"""import hashes
r = hashes.{fn_name}({s!r})
""", monkeypatch)
        assert env["r"] == ref_fn(s), f"{fn_name}({s!r})"


def test_djb2(monkeypatch):
    _check(monkeypatch, "djb2", ref_djb2)


def test_sdbm(monkeypatch):
    _check(monkeypatch, "sdbm", ref_sdbm)


def test_fnv1a(monkeypatch):
    _check(monkeypatch, "fnv1a", ref_fnv1a)


def test_crc8(monkeypatch):
    _check(monkeypatch, "crc8", ref_crc8)


def test_sum32(monkeypatch):
    _check(monkeypatch, "sum32", ref_sum32)


def test_hex(monkeypatch):
    for n in [0, 1, 15, 16, 255, 4096, 261238937]:
        env = run(f"import hashes\nr = hashes.hex({n})", monkeypatch)
        assert env["r"] == ref_hex(n)


def test_hash_str_is_hex_of_djb2(monkeypatch):
    for s in SAMPLES:
        env = run(f"""import hashes
r = hashes.hash_str({s!r})
""", monkeypatch)
        assert env["r"] == ref_hex(ref_djb2(s))


def test_crc8_is_byte_ranged(monkeypatch):
    for s in SAMPLES:
        env = run(f"""import hashes
r = hashes.crc8({s!r})
""", monkeypatch)
        assert 0 <= env["r"] <= 255


def test_different_inputs_usually_differ(monkeypatch):
    env = run("""import hashes
a = hashes.djb2("hello")
b = hashes.djb2("world")
""", monkeypatch)
    assert env["a"] != env["b"]


def test_deterministic(monkeypatch):
    env = run("""import hashes
a = hashes.fnv1a("repeatme")
b = hashes.fnv1a("repeatme")
""", monkeypatch)
    assert env["a"] == env["b"]


def test_fnv1a_non_ascii_matches_spec_over_utf8_bytes(monkeypatch):
    # djb2/sdbm/fnv1a/crc8/sum32 are named after and documented as
    # implementing specific standard byte-oriented algorithms, but used
    # to hash ord(c) (the Unicode codepoint) directly instead of the
    # string's real UTF-8 bytes - correct for ASCII, but wrong for any
    # non-ASCII character, where it diverged from the real algorithm
    # (verified against an independent FNV-1a-over-UTF8-bytes oracle:
    # fnv1a("café") must be 2821410889, not a codepoint-based value).
    env = run('import hashes\nr = hashes.fnv1a("caf\u00e9")', monkeypatch)
    assert env["r"] == 2821410889


def test_djb2_non_ascii_matches_spec_over_utf8_bytes(monkeypatch):
    def djb2_oracle(s):
        h = 5381
        for b in s.encode('utf-8'):
            h = ((h << 5) + h + b) % 2147483648
        return h
    env = run('import hashes\nr = hashes.djb2("caf\u00e9")', monkeypatch)
    assert env["r"] == djb2_oracle("café")
