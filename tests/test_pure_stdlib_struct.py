"""Tests for struct module — verified against Python's struct module (oracle)."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser

import struct as py_struct


def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def run_expr(expr, monkeypatch):
    """Run a single expression and return its value."""
    code = f"import struct\nresult = {expr}"
    env = run(code, monkeypatch)
    return env["result"]


def el_bytes(el_result):
    """struct.pack() now returns real bytes directly (it used to return
    a str simulating bytes via chr(), hence this helper's name)."""
    if isinstance(el_result, bytes):
        return el_result
    return el_result.encode("latin-1")


def el_chr_expr(data):
    """Build an EL expression that produces binary data via chr() calls.
    
    This avoids null-byte issues in string literals.
    """
    chunks = ["chr(%d)" % b for b in data]
    return "+".join(chunks)


# ============================================================================
# calcsize — cross-check against Python struct.calcsize
# ============================================================================

def test_calcsize_basic(monkeypatch):
    """calcsize matches Python for basic formats."""
    for fmt in ["!HI", "<HI", ">HI", "!IH", "!IH2s"]:
        py = py_struct.calcsize(fmt)
        el = run_expr(f'struct.calcsize("{fmt}")', monkeypatch)
        assert el == py, f"calcsize({fmt!r}): EL={el} Python={py}"


def test_calcsize_float_double(monkeypatch):
    """calcsize for float and double."""
    for fmt in ["!HIf", "!HId", "!f", "!d", "!2f", "!2d"]:
        py = py_struct.calcsize(fmt)
        el = run_expr(f'struct.calcsize("{fmt}")', monkeypatch)
        assert el == py, f"calcsize({fmt!r}): EL={el} Python={py}"


def test_calcsize_pad_string(monkeypatch):
    """calcsize for pad bytes and strings."""
    for fmt in ["3s", "!3s4s", "x", "!x4i", "!3x", "!4s"]:
        py = py_struct.calcsize(fmt)
        el = run_expr(f'struct.calcsize("{fmt}")', monkeypatch)
        assert el == py, f"calcsize({fmt!r}): EL={el} Python={py}"


def test_calcsize_empty(monkeypatch):
    """Empty format string."""
    py = py_struct.calcsize("")
    el = run_expr('struct.calcsize("")', monkeypatch)
    assert el == py, f"calcsize(''): EL={el} Python={py}"


def test_calcsize_counted_types(monkeypatch):
    """Counted types like 3i, 4H."""
    for fmt in ["3i", "4H", "2d", "2f"]:
        py = py_struct.calcsize(fmt)
        el = run_expr(f'struct.calcsize("{fmt}")', monkeypatch)
        assert el == py, f"calcsize({fmt!r}): EL={el} Python={py}"


def test_calcsize_network_orders(monkeypatch):
    """Network (!) and native (@) byte orders."""
    for fmt in ["!HI", "!i", "!h", "!I"]:
        py = py_struct.calcsize(fmt)
        el = run_expr(f'struct.calcsize("{fmt}")', monkeypatch)
        assert el == py, f"calcsize({fmt!r}): EL={el} Python={py}"


# ============================================================================
# pack — verify against Python struct.pack
# ============================================================================

def test_pack_short_int_network(monkeypatch):
    """Pack short + int in network byte order."""
    for a, b in [(1, 2), (0, 0), (32767, 65535)]:
        py = py_struct.pack("!HI", a, b)
        el = run_expr(f'struct.pack("!HI", {a}, {b})', monkeypatch)
        assert el_bytes(el) == py, f"pack(!HI, {a}, {b}): EL={el!r} Python={py!r}"


def test_pack_little_endian(monkeypatch):
    """Pack in little-endian byte order."""
    for a, b in [(42, 100), (1, 2)]:
        py = py_struct.pack("<HI", a, b)
        el = run_expr(f'struct.pack("<HI", {a}, {b})', monkeypatch)
        assert el_bytes(el) == py, f"pack(<HI, {a}, {b}): EL={el!r} Python={py!r}"


def test_pack_big_endian(monkeypatch):
    """Pack in big-endian byte order."""
    for a, b in [(42, 100), (1, 2), (32767, 1)]:
        py = py_struct.pack(">HI", a, b)
        el = run_expr(f'struct.pack(">HI", {a}, {b})', monkeypatch)
        assert el_bytes(el) == py, f"pack(>HI, {a}, {b}): EL={el!r} Python={py!r}"


def test_pack_unsigned_byte(monkeypatch):
    """Pack unsigned byte."""
    for v in [0, 1, 128, 255]:
        py = py_struct.pack("!B", v)
        el = run_expr(f'struct.pack("!B", {v})', monkeypatch)
        assert el_bytes(el) == py, f"pack(!B, {v}): EL={el!r} Python={py!r}"


def test_pack_signed_byte(monkeypatch):
    """Pack signed byte."""
    for v in [0, 1, -1, 127, -128]:
        py = py_struct.pack("!b", v)
        el = run_expr(f'struct.pack("!b", {v})', monkeypatch)
        assert el_bytes(el) == py, f"pack(!b, {v}): EL={el!r} Python={py!r}"


def test_pack_string(monkeypatch):
    """Pack strings with count prefix."""
    for s, count in [("hello", 5), ("hi", 3), ("short", 10)]:
        py = py_struct.pack(f"{count}s", s.encode())
        el = run_expr(f'struct.pack("{count}s", "{s}")', monkeypatch)
        assert el_bytes(el) == py, f"pack({count}s, {s!r}): EL={el!r} Python={py!r}"


def test_pack_float(monkeypatch):
    """Pack float in network order."""
    for v in [1.5, 3.14159, 0.0, -1.0]:
        py = py_struct.pack("!f", v)
        el = run_expr(f'struct.pack("!f", {v})', monkeypatch)
        assert el_bytes(el) == py, f"pack(!f, {v}): EL={el!r} Python={py!r}"


def test_pack_double(monkeypatch):
    """Pack double in network order."""
    for v in [1.5, 3.141592653589793, 0.0, -1.0, 1e-10, 1e10]:
        py = py_struct.pack("!d", v)
        el = run_expr(f'struct.pack("!d", {v})', monkeypatch)
        assert el_bytes(el) == py, f"pack(!d, {v}): EL={el!r} Python={py!r}"


# ============================================================================
# unpack — verify against Python struct.unpack
# ============================================================================

def test_unpack_short_int_network(monkeypatch):
    """Unpack short + int in network byte order."""
    data = py_struct.pack("!HI", 1, 2)
    py = py_struct.unpack("!HI", data)
    el = run_expr(f'struct.unpack("!HI", {el_chr_expr(data)})', monkeypatch)
    assert el == py, f"unpack(!HI, ...): EL={el!r} Python={py!r}"


def test_unpack_little_endian(monkeypatch):
    """Unpack in little-endian byte order."""
    data = py_struct.pack("<HI", 42, 100)
    py = py_struct.unpack("<HI", data)
    el = run_expr(f'struct.unpack("<HI", {el_chr_expr(data)})', monkeypatch)
    assert el == py, f"unpack(<HI, ...): EL={el!r} Python={py!r}"


def test_unpack_string(monkeypatch):
    """Unpack strings.
    Note: EL returns str, Python returns bytes — accept either.
    """
    data = py_struct.pack("5s", b"hello")
    py = py_struct.unpack("5s", data)
    el = run_expr(f'struct.unpack("5s", {el_chr_expr(data)})', monkeypatch)
    assert el[0] == "hello" or el[0] == b"hello", f"unpack(5s, ...): EL={el!r}"


def test_unpack_float(monkeypatch):
    """Unpack float."""
    data = py_struct.pack("!f", 3.14159)
    py = py_struct.unpack("!f", data)
    el = run_expr(f'struct.unpack("!f", {el_chr_expr(data)})', monkeypatch)
    assert el == py, f"unpack(!f, ...): EL={el!r} Python={py!r}"


def test_unpack_double(monkeypatch):
    """Unpack double."""
    data = py_struct.pack("!d", 3.141592653589793)
    py = py_struct.unpack("!d", data)
    el = run_expr(f'struct.unpack("!d", {el_chr_expr(data)})', monkeypatch)
    assert el == py, f"unpack(!d, ...): EL={el!r} Python={py!r}"


def test_unpack_signed_byte(monkeypatch):
    """Unpack signed bytes."""
    for v in [0, -1, 127, -128]:
        data = py_struct.pack("!b", v)
        py = py_struct.unpack("!b", data)
        el = run_expr(f'struct.unpack("!b", {el_chr_expr(data)})', monkeypatch)
        assert el == py, f"unpack(!b, {v}): EL={el!r} Python={py!r}"


def test_unpack_unsigned_byte(monkeypatch):
    """Unpack unsigned bytes."""
    for v in [0, 128, 255]:
        data = py_struct.pack("!B", v)
        py = py_struct.unpack("!B", data)
        el = run_expr(f'struct.unpack("!B", {el_chr_expr(data)})', monkeypatch)
        assert el == py, f"unpack(!B, {v}): EL={el!r} Python={py!r}"


# ============================================================================
# Roundtrip — pack then unpack
# ============================================================================

def test_roundtrip_network(monkeypatch):
    """Pack then unpack yields original values (network byte order)."""
    code = """import struct
data = struct.pack("!HI", 42, 100)
result = struct.unpack("!HI", data)"""
    env = run(code, monkeypatch)
    assert env["result"] == (42, 100), f"roundtrip: {env['result']}"


def test_roundtrip_little(monkeypatch):
    """Pack then unpack yields original values (little endian)."""
    code = """import struct
data = struct.pack("<HI", 42, 100)
result = struct.unpack("<HI", data)"""
    env = run(code, monkeypatch)
    assert env["result"] == (42, 100), f"roundtrip: {env['result']}"


def test_roundtrip_mixed(monkeypatch):
    """Pack then unpack mixed types."""
    code = """import struct
data = struct.pack("!HIf", 1, 2, 3.14)
result = struct.unpack("!HIf", data)"""
    env = run(code, monkeypatch)
    assert env["result"][0] == 1, f"mixed roundtrip H: {env['result']}"
    assert env["result"][1] == 2, f"mixed roundtrip I: {env['result']}"
    assert abs(env["result"][2] - 3.14) < 0.001, f"mixed roundtrip f: {env['result']}"


# ============================================================================
# Edge cases
# ============================================================================

def test_edge_negative_short(monkeypatch):
    """Negative signed short values survive pack/unpack."""
    for v in [-1, -32768, -256]:
        py = py_struct.pack("!h", v)
        el = run_expr(f'struct.pack("!h", {v})', monkeypatch)
        assert el_bytes(el) == py, f"pack(!h, {v}): EL={el!r} Python={py!r}"
        py_u = py_struct.unpack("!h", el_bytes(el))
        el_u = run_expr(f'struct.unpack("!h", {el_chr_expr(el_bytes(el))})', monkeypatch)
        assert el_u == py_u, f"unpack(!h, {v}): EL={el_u} Python={py_u}"


def test_edge_negative_int(monkeypatch):
    """Negative signed int values survive pack/unpack."""
    for v in [-1, -2147483648, -65536]:
        py = py_struct.pack("!i", v)
        el = run_expr(f'struct.pack("!i", {v})', monkeypatch)
        assert el_bytes(el) == py, f"pack(!i, {v}): EL={el!r} Python={py!r}"
        py_u = py_struct.unpack("!i", el_bytes(el))
        el_u = run_expr(f'struct.unpack("!i", {el_chr_expr(el_bytes(el))})', monkeypatch)
        assert el_u == py_u, f"unpack(!i, {v}): EL={el_u} Python={py_u}"


def test_edge_large_unsigned(monkeypatch):
    """Large unsigned values."""
    for v in [0, 65535, 4294967295]:
        py = py_struct.pack("!I", v)
        el = run_expr(f'struct.pack("!I", {v})', monkeypatch)
        assert el_bytes(el) == py, f"pack(!I, {v}): EL={el!r} Python={py!r}"


def test_edge_negative_zero_float(monkeypatch):
    """Negative zero in float (network order)."""
    py = py_struct.pack("!f", -0.0)
    el = run_expr("struct.pack(\"!f\", -0.0)", monkeypatch)
    assert el_bytes(el) == py, f"pack(!f, -0.0): EL={el!r} Python={py!r}"


def test_edge_zero_double(monkeypatch):
    """Zero and negative zero in double (network order)."""
    for v in [0.0, -0.0]:
        py = py_struct.pack("!d", v)
        el = run_expr(f'struct.pack("!d", {v})', monkeypatch)
        assert el_bytes(el) == py, f"pack(!d, {v}): EL={el!r} Python={py!r}"


# ============================================================================
# Mixed format roundtrips
# ============================================================================

def test_pack_unpack_mixed_bytes(monkeypatch):
    """Pack/unpack various byte/short/int combos."""
    for b_val, h_val, i_val in [(0, 0, 0), (1, 2, 3), (127, 32767, 2147483647), (-128, -32768, -2147483648)]:
        fmt = "!bhi"
        data = py_struct.pack(fmt, b_val, h_val, i_val)
        py = py_struct.unpack(fmt, data)
        el = run_expr(f'struct.pack("!bhi", {b_val}, {h_val}, {i_val})', monkeypatch)
        assert el_bytes(el) == data, f"pack(!bhi, {b_val}, {h_val}, {i_val}): EL={el!r}"
        el_u = run_expr(f'struct.unpack("!bhi", {el_chr_expr(data)})', monkeypatch)
        assert el_u == py, f"unpack(!bhi, ...): EL={el_u} Python={py}"


def test_pack_unpack_bare_s(monkeypatch):
    """A bare "s" (no count prefix) means a 1-byte string, same as
    Python's struct.pack("s", b"ab") == b"a" — previously the EL
    implementation silently dropped the value for pack() and produced
    an empty tuple for unpack() because the single-char dispatch in
    both functions had no "s" case (every other type char did)."""
    py = py_struct.pack("s", b"ab")
    el = run_expr('struct.pack("s", "ab")', monkeypatch)
    assert el_bytes(el) == py, f"pack(s, ab): EL={el!r} Python={py!r}"

    data = py_struct.pack("s", b"Z")
    py_u = py_struct.unpack("s", data)
    el_u = run_expr(f'struct.unpack("s", {el_chr_expr(data)})', monkeypatch)
    assert el_u[0] == "Z" or el_u[0] == b"Z", f"unpack(s, ...): EL={el_u!r}"

    # mixed with other single-char types in one format string
    fmt = "!bsB"
    data2 = py_struct.pack(fmt, 5, b"x", 200)
    py2 = py_struct.unpack(fmt, data2)
    el2 = run_expr(f'struct.pack("!bsB", 5, "x", 200)', monkeypatch)
    assert el_bytes(el2) == data2, f"pack(!bsB, ...): EL={el2!r} Python={data2!r}"
    el_u2 = run_expr(f'struct.unpack("!bsB", {el_chr_expr(data2)})', monkeypatch)
    assert el_u2[0] == py2[0] and el_u2[2] == py2[2]
    assert el_u2[1] == "x" or el_u2[1] == b"x"


def test_pack_unpack_unsigned_mix(monkeypatch):
    """Pack/unpack unsigned byte/short/int combos."""
    for B_val, H_val, I_val in [(0, 0, 0), (255, 65535, 4294967295), (128, 32768, 2147483648)]:
        fmt = "!BHI"
        data = py_struct.pack(fmt, B_val, H_val, I_val)
        py = py_struct.unpack(fmt, data)
        el = run_expr(f'struct.pack("!BHI", {B_val}, {H_val}, {I_val})', monkeypatch)
        assert el_bytes(el) == data, f"pack(!BHI, ...): EL mismatch"
        el_u = run_expr(f'struct.unpack("!BHI", {el_chr_expr(data)})', monkeypatch)
        assert el_u == py, f"unpack(!BHI, ...): EL={el_u} Python={py}"
