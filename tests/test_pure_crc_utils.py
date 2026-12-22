"""Tests for pure EL CRC utilities module (pure_stdlib/crc_utils.el).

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


# ── Reference implementations (independent, not derived from EL) ──

def ref_crc8(data: bytes) -> int:
    crc = 0
    for b in data:
        crc = (crc ^ b) & 0xFF
        for _ in range(8):
            if crc & 0x80:
                crc = ((crc << 1) ^ 0x07) & 0xFF
            else:
                crc = (crc << 1) & 0xFF
    return crc


def ref_crc16(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc = (crc ^ b) & 0xFFFF
        for _ in range(8):
            if crc & 0x0001:
                crc = ((crc >> 1) ^ 0xA001) & 0xFFFF
            else:
                crc = (crc >> 1) & 0xFFFF
    return crc


def ref_adler32(data: bytes) -> int:
    MOD = 65521
    a = 1
    b = 0
    for ch in data:
        a = (a + ch) % MOD
        b = (b + a) % MOD
    return (b << 16) | a


# ── Test data ──
# Use ASCII-only strings so we can pass them directly as EL string arguments
# (ord() will produce the correct byte values).
SAMPLES = [
    "",           # empty
    "a",          # single char
    "hello",      # short string
    "CRC",        # 3-char
    "abcdef",     # 6-char
    "123456789",  # standard CRC check value (used in CRC algorithm specs)
    "The quick brown fox jumps",  # longer
    "aaaaaaaaaaa",                # runs of same char
]


def _check_fn(monkeypatch, fn_name, ref_fn):
    for s in SAMPLES:
        env = run(f"""import crc_utils
r = crc_utils.{fn_name}({s!r})
""", monkeypatch)
        assert env["r"] == ref_fn(s.encode()), f"{fn_name}({s!r})"


# ── crc8 ──

def test_crc8_empty(monkeypatch):
    _check_fn(monkeypatch, "crc8", ref_crc8)

def test_crc8_samples(monkeypatch):
    _check_fn(monkeypatch, "crc8", ref_crc8)

def test_crc8_range(monkeypatch):
    for s in SAMPLES:
        env = run(f"""import crc_utils
r = crc_utils.crc8({s!r})
""", monkeypatch)
        assert 0 <= env["r"] <= 255, f"crc8 out of byte range for {s!r}"


# ── crc16 ──

def test_crc16_empty(monkeypatch):
    _check_fn(monkeypatch, "crc16", ref_crc16)

def test_crc16_samples(monkeypatch):
    _check_fn(monkeypatch, "crc16", ref_crc16)

def test_crc16_range(monkeypatch):
    for s in SAMPLES:
        env = run(f"""import crc_utils
r = crc_utils.crc16({s!r})
""", monkeypatch)
        assert 0 <= env["r"] <= 65535, f"crc16 out of word range for {s!r}"


# ── adler32 ──

def test_adler32_empty(monkeypatch):
    _check_fn(monkeypatch, "adler32", ref_adler32)

def test_adler32_samples(monkeypatch):
    _check_fn(monkeypatch, "adler32", ref_adler32)

def test_adler32_different_yields_different(monkeypatch):
    env = run("""import crc_utils
a = crc_utils.adler32("hello")
b = crc_utils.adler32("world")
""", monkeypatch)
    assert env["a"] != env["b"]


# ── Deterministic ──

def test_deterministic_crc8(monkeypatch):
    env = run("""import crc_utils
a = crc_utils.crc8("hello")
b = crc_utils.crc8("hello")
""", monkeypatch)
    assert env["a"] == env["b"]


def test_deterministic_crc16(monkeypatch):
    env = run("""import crc_utils
a = crc_utils.crc16("hello")
b = crc_utils.crc16("hello")
""", monkeypatch)
    assert env["a"] == env["b"]


def test_deterministic_adler32(monkeypatch):
    env = run("""import crc_utils
a = crc_utils.adler32("hello")
b = crc_utils.adler32("hello")
""", monkeypatch)
    assert env["a"] == env["b"]


# ── Edge: empty across all ──

def test_all_empty(monkeypatch):
    env = run("""import crc_utils
r8 = crc_utils.crc8("")
r16 = crc_utils.crc16("")
r32 = crc_utils.adler32("")
""", monkeypatch)
    assert env["r8"] == ref_crc8(b"")
    assert env["r16"] == ref_crc16(b"")
    assert env["r32"] == ref_adler32(b"")


# ── Known CRC values for "123456789" (standard test vector) ──

def test_crc8_standard_vector(monkeypatch):
    # CRC-8-ATM (0x07 poly) on "123456789" = 0xF4 (244)
    env = run('import crc_utils\nr = crc_utils.crc8("123456789")', monkeypatch)
    assert env["r"] == 0xF4, f"Expected 0xF4, got {env['r']}"


def test_crc16_standard_vector(monkeypatch):
    # CRC-16-Modbus (0xA001 poly) on "123456789" = 0x4B37
    env = run('import crc_utils\nr = crc_utils.crc16("123456789")', monkeypatch)
    assert env["r"] == 0x4B37, f"Expected 0x4B37, got {env['r']}"


def test_adler32_standard_vector(monkeypatch):
    # Adler-32 on "123456789" = 0x091E01DE (152961502)
    env = run('import crc_utils\nr = crc_utils.adler32("123456789")', monkeypatch)
    assert env["r"] == 152961502, f"Expected 152961502, got {env['r']}"


def test_adler32_matches_zlib_for_non_ascii_text(monkeypatch):
    # crc8/crc16/adler32 used to checksum ord(c) (the Unicode codepoint)
    # directly instead of the string's real UTF-8 bytes - correct for
    # ASCII, but wrong for any non-ASCII character, diverging from the
    # actual named algorithm. Verified against Python's real zlib.adler32
    # computed over the same UTF-8 bytes.
    import zlib
    env = run('import crc_utils\nr = crc_utils.adler32("caf\u00e9")', monkeypatch)
    assert env["r"] == zlib.adler32("café".encode("utf-8"))
