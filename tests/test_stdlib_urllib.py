"""Tests for EL urllib stdlib wrapper — URL utilities (no network)."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    lexer = Lexer(code); tokens = lexer.lex()
    parser = Parser(tokens); ast = parser.parse()
    interp = Interpreter(); interp.exec(ast)
    return interp.env.values


def test_urlencode():
    env = run("""
import urllib
q = urllib.urlencode({"name": "Alice", "age": "30"})
""")
    # Order may vary but both params should be present
    assert "name=Alice" in env["q"]
    assert "age=30" in env["q"]


def test_urldecode():
    env = run("""
import urllib
d = urllib.urldecode("name=Alice&age=30")
name = d["name"]
age = d["age"]
""")
    assert env["name"] == "Alice"
    assert env["age"] == "30"


def test_quote():
    env = run("""
import urllib
q = urllib.quote("hello world")
""")
    assert env["q"] == "hello%20world"


def test_unquote():
    env = run("""
import urllib
s = urllib.unquote("hello%20world")
""")
    assert env["s"] == "hello world"


def test_urlparse():
    env = run("""
import urllib
parts = urllib.urlparse("https://example.com/path?q=1#frag")
scheme = parts["scheme"]
host = parts["hostname"]
path = parts["path"]
query = parts["query"]
""")
    assert env["scheme"] == "https"
    assert env["host"] == "example.com"
    assert env["path"] == "/path"
    assert env["query"] == "q=1"


def test_urljoin():
    env = run("""
import urllib
joined = urllib.urljoin("https://example.com/base/", "page.html")
""")
    assert env["joined"] == "https://example.com/base/page.html"


def test_urljoin_absolute():
    env = run("""
import urllib
joined = urllib.urljoin("https://example.com/base/", "/other.html")
""")
    assert env["joined"] == "https://example.com/other.html"


def test_urllib_parse_submodule_importable():
    # Regression test: `import urllib.parse` (the standard Python form,
    # distinct from the flattened `urllib.urlparse(...)` above) didn't
    # exist at all.
    env = run("""
import urllib.parse
scheme = urllib.parse.urlparse("https://example.com/path?q=1")[0]
quoted = urllib.parse.quote("hello world")
""")
    assert env["scheme"] == "https"
    assert env["quoted"] == "hello%20world"


def test_urllib_parse_qs():
    env = run("""
import urllib.parse
parsed = urllib.parse.parse_qs("a=1&b=2")
""")
    assert env["parsed"] == {"a": ["1"], "b": ["2"]}
