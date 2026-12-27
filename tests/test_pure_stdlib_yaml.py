"""Tests for pure EL YAML module (yaml.el) — verified against PyYAML (oracle)."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser

import pytest

pyyaml = pytest.importorskip("yaml")


def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def run_expr(expr, monkeypatch):
    """Run a single expression and return its value."""
    code = f"import yaml\nresult = {expr}"
    env = run(code, monkeypatch)
    return env["result"]


def yaml_expr(yaml_str):
    """Build an EL expression that produces the YAML string via chr()+concat.
    
    This avoids issues with newlines, quotes, commas in string literals.
    Returns the empty string literal "" for empty input.
    """
    if len(yaml_str) == 0:
        return '""'
    chunks = []
    for c in yaml_str:
        chunks.append("chr(%d)" % ord(c))
    return "+".join(chunks)


# ============================================================================
# Basic loads — scalars
# ============================================================================

def test_loads_string_value(monkeypatch):
    """Parse a simple key: value mapping."""
    for k, v in [("hello", "world"), ("foo", "bar")]:
        yaml_str = f"{k}: {v}"
        py = pyyaml.safe_load(yaml_str)
        el = run_expr(f'yaml.loads({yaml_expr(yaml_str)})', monkeypatch)
        assert el == py, f"loads({yaml_str!r}): EL={el!r} Python={py!r}"


def test_loads_number_positive(monkeypatch):
    """Parse positive numeric values.
    Note: YAML 1.1 treats "1e10" as a string, not a float.
    """
    for yaml_str, exp in [("42", 42), ("0", 0), ("3.14", 3.14)]:
        py = pyyaml.safe_load(yaml_str)
        el = run_expr(f'yaml.loads({yaml_expr(yaml_str)})', monkeypatch)
        assert el == py, f"loads({yaml_str!r}): EL={el!r} Python={py!r}"


def test_loads_number_negative(monkeypatch):
    """Parse negative numeric values."""
    yaml_str = "-42"
    py = pyyaml.safe_load(yaml_str)
    el = run_expr(f'yaml.loads({yaml_expr(yaml_str)})', monkeypatch)
    assert el == py, f"loads({yaml_str!r}): EL={el!r} Python={py!r}"


def test_loads_bool(monkeypatch):
    """Parse boolean values."""
    for yaml_str, exp in [("true", True), ("false", False), ("yes", True), ("no", False), ("on", True), ("off", False)]:
        py = pyyaml.safe_load(yaml_str)
        el = run_expr(f'yaml.loads({yaml_expr(yaml_str)})', monkeypatch)
        assert el == py, f"loads({yaml_str!r}): EL={el!r} Python={py!r}"


def test_loads_null(monkeypatch):
    """Parse null/None values."""
    for yaml_str in ["null", "~", ""]:
        py = pyyaml.safe_load(yaml_str)
        el = run_expr(f'yaml.loads({yaml_expr(yaml_str)})', monkeypatch)
        assert el is None or el == py, f"loads({yaml_str!r}): EL={el!r} Python={py!r}"


# ============================================================================
# Basic loads — collections
# ============================================================================

def test_loads_list_block(monkeypatch):
    """Parse a block-style list."""
    yaml_str = "- one\n- two\n- three"
    py = pyyaml.safe_load(yaml_str)
    el = run_expr(f'yaml.loads({yaml_expr(yaml_str)})', monkeypatch)
    assert el == py, f"loads(block list): EL={el!r} Python={py!r}"


def test_loads_nested_mapping(monkeypatch):
    """Parse nested mappings."""
    yaml_str = "parent:\n  child: value\n  num: 1"
    py = pyyaml.safe_load(yaml_str)
    el = run_expr(f'yaml.loads({yaml_expr(yaml_str)})', monkeypatch)
    assert el == py, f"loads(nested): EL={el!r} Python={py!r}"


def test_loads_list_of_mappings(monkeypatch):
    """Parse a list of mappings."""
    yaml_str = "- name: Alice\n  age: 30\n- name: Bob\n  age: 25"
    py = pyyaml.safe_load(yaml_str)
    el = run_expr(f'yaml.loads({yaml_expr(yaml_str)})', monkeypatch)
    assert el == py, f"loads(list-of-maps): EL={el!r} Python={py!r}"


# ============================================================================
# loads — edge cases
# ============================================================================

def test_loads_flag_mapping(monkeypatch):
    """Parse boolean values inside mappings."""
    for yaml_str in ["flag: true", "enabled: false", "empty: null", "active: yes", "inactive: no"]:
        py = pyyaml.safe_load(yaml_str)
        el = run_expr(f'yaml.loads({yaml_expr(yaml_str)})', monkeypatch)
        assert el == py, f"loads(flag mapping): EL={el!r} Python={py!r}"


def test_loads_comment(monkeypatch):
    """Parse YAML with comments."""
    yaml_str = "# this is a comment\nkey: value"
    py = pyyaml.safe_load(yaml_str)
    el = run_expr(f'yaml.loads({yaml_expr(yaml_str)})', monkeypatch)
    assert el == py, f"loads(comment): EL={el!r} Python={py!r}"


def test_loads_empty_doc(monkeypatch):
    """Parse empty/blank YAML."""
    for yaml_str in ["", "  ", "\n"]:
        py = pyyaml.safe_load(yaml_str)
        el = run_expr(f'yaml.loads({yaml_expr(yaml_str)})', monkeypatch)
        assert el is None or el == py, f"loads(empty): EL={el!r} Python={py!r}"


# ============================================================================
# dumps
# ============================================================================

def test_dumps_dict(monkeypatch):
    """Serialize a dict to YAML."""
    code = """import yaml
d = {"hello": "world", "nested": {"a": 1}}
result = yaml.dumps(d)
"""
    env = run(code, monkeypatch)
    el = env["result"]
    py = pyyaml.safe_dump({"hello": "world", "nested": {"a": 1}})
    # Both should parse back to the same object
    assert pyyaml.safe_load(el) == pyyaml.safe_load(py), f"dumps(dict): EL={el!r} Python={py!r}"


def test_dumps_list(monkeypatch):
    """Serialize a list to YAML."""
    code = """import yaml
d = [1, 2, 3]
result = yaml.dumps(d)
"""
    env = run(code, monkeypatch)
    el = env["result"]
    py = pyyaml.safe_dump([1, 2, 3])
    assert pyyaml.safe_load(el) == pyyaml.safe_load(py), f"dumps(list): EL={el!r} Python={py!r}"


# ============================================================================
# Roundtrip — loads then dumps
# ============================================================================

def test_roundtrip_simple(monkeypatch):
    """Simple mapping survives loads → dumps → loads."""
    code = """import yaml
parsed = yaml.loads("hello: world")
result = yaml.dumps(parsed)
"""
    env = run(code, monkeypatch)
    el = env["result"]
    re_parsed = pyyaml.safe_load(el)
    assert re_parsed == {"hello": "world"}, f"roundtrip: {re_parsed!r}"


def test_roundtrip_nested(monkeypatch):
    """Nested mapping survives loads → dumps → loads."""
    yaml_str = "parent:\n  child: value\n  num: 1"
    code = """import yaml
parsed = yaml.loads(""" + yaml_expr(yaml_str) + """\n)
result = yaml.dumps(parsed)
"""
    env = run(code, monkeypatch)
    el = env["result"]
    re_parsed = pyyaml.safe_load(el)
    assert re_parsed == {"parent": {"child": "value", "num": 1}}, f"roundtrip nested: {re_parsed!r}"


def test_roundtrip_list(monkeypatch):
    """List survives loads → dumps → loads."""
    yaml_str = "- one\n- two\n- three"
    code = """import yaml
parsed = yaml.loads(""" + yaml_expr(yaml_str) + """\n)
result = yaml.dumps(parsed)
"""
    env = run(code, monkeypatch)
    el = env["result"]
    re_parsed = pyyaml.safe_load(el)
    assert re_parsed == ["one", "two", "three"], f"roundtrip list: {re_parsed!r}"


def test_dumps_string_with_embedded_newline_roundtrips(monkeypatch):
    """dump_value() wrote strings containing a literal newline character as
    raw embedded newlines, which corrupted the line-based YAML format on
    reload (each line parsed as a separate key/scalar, silently dropping
    data). It must now escape to a quoted scalar that survives round-trip
    through both EL's own loads() and real PyYAML."""
    code = """import yaml
d = {}
d["a"] = """ + yaml_expr("line1\nline2") + """
d["b"] = "normal"
dumped = yaml.dumps(d)
back = yaml.loads(dumped)
"""
    env = run(code, monkeypatch)
    dumped = env["dumped"]
    back = env["back"]
    assert back == {"a": "line1\nline2", "b": "normal"}, f"EL roundtrip: {back!r}"
    re_parsed = pyyaml.safe_load(dumped)
    assert re_parsed == {"a": "line1\nline2", "b": "normal"}, f"PyYAML roundtrip: {re_parsed!r}"


def test_dumps_string_with_embedded_quote_roundtrips(monkeypatch):
    """dump_value() only quoted a value for ':'/'#'/leading '-', without
    escaping an embedded double-quote character, so wrapping such a value
    in quotes produced a malformed/ambiguous quoted scalar."""
    code = """import yaml
d = {}
d["a"] = """ + yaml_expr('she said "hi" to me') + """
dumped = yaml.dumps(d)
back = yaml.loads(dumped)
"""
    env = run(code, monkeypatch)
    dumped = env["dumped"]
    back = env["back"]
    assert back == {"a": 'she said "hi" to me'}, f"EL roundtrip: {back!r}"
    re_parsed = pyyaml.safe_load(dumped)
    assert re_parsed == {"a": 'she said "hi" to me'}, f"PyYAML roundtrip: {re_parsed!r}"


def test_safe_load_and_safe_dump_aliases(monkeypatch):
    """PyYAML's standard spellings yaml.safe_load()/yaml.safe_dump()
    weren't exposed (the module only defined loads/dumps/load/dump), so
    the common `data = yaml.safe_load(text)` raised "Attribute
    'safe_load' not found"."""
    env = run("""
import yaml
data = yaml.safe_load("a: 1\\nb:\\n  - x\\n  - y\\n")
out = yaml.safe_dump({"a": 1, "b": [1, 2]})
""", monkeypatch)
    assert env["data"] == {"a": 1, "b": ["x", "y"]}
    assert isinstance(env["out"], str) and "a:" in env["out"]
