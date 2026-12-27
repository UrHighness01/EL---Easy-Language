"""Tests for pure EL xml module (pure_stdlib/xml.el)."""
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


def test_element_create(monkeypatch):
    env = run("import xml\ne = xml.element(\"root\")\nn = e[\"name\"]", monkeypatch)
    assert env["n"] == "root"


def test_element_with_attrs(monkeypatch):
    env = run("import xml\ne = xml.element(\"div\", {\"class\": \"main\"})\na = xml.get_attr(e, \"class\")", monkeypatch)
    assert env["a"] == "main"


def test_set_text(monkeypatch):
    env = run("import xml\ne = xml.element(\"p\")\nxml.set_text(e, \"hello\")\nt = xml.get_text(e)", monkeypatch)
    assert env["t"] == "hello"


def test_add_child(monkeypatch):
    env = run("import xml\np = xml.element(\"parent\")\nc = xml.element(\"child\")\nxml.add_child(p, c)\nch = xml.children(p)\ncnt = len(ch)", monkeypatch)
    assert env["cnt"] == 1


def test_tostring(monkeypatch):
    env = run("import xml\ne = xml.element(\"br\")\ns = xml.tostring(e)", monkeypatch)
    assert env["s"] == "<br />"


def test_tostring_with_text(monkeypatch):
    env = run("import xml\ne = xml.element(\"p\")\nxml.set_text(e, \"Hello\")\ns = xml.tostring(e)", monkeypatch)
    assert env["s"] == "<p>Hello</p>"


def test_tostring_nested(monkeypatch):
    env = run("""import xml
r = xml.element("root")
c = xml.element("item", {"id": "1"})
xml.set_text(c, "val")
xml.add_child(r, c)
s = xml.tostring(r)
""", monkeypatch)
    assert "<root>" in env["s"]
    assert "<item" in env["s"]
    assert "id=\"1\"" in env["s"]
    assert "val" in env["s"]


def test_findall(monkeypatch):
    env = run("""import xml
p = xml.element("list")
xml.add_child(p, xml.element("item"))
xml.add_child(p, xml.element("item"))
r = xml.findall("item", p)
cnt = len(r)
""", monkeypatch)
    assert env["cnt"] == 2


def test_escape(monkeypatch):
    env = run("""import xml
e = xml.element("div")
xml.set_text(e, "<script>alert(1)</script>")
s = xml.tostring(e)
""", monkeypatch)
    assert "&lt;" in env["s"]
    assert "<script>" not in env["s"]


def test_parse_decodes_entity_references(monkeypatch):
    # parse() used to leave entity references (&amp;, &lt;, &gt;, &quot;)
    # as literal text instead of decoding them back to the original
    # characters, so parse(tostring(x)) never reproduced x - any XML
    # containing escaped special characters got corrupted on parse.
    env = run("""import xml
e = xml.parse("<root name=\\"Tom &amp; Jerry\\">a &lt; b &amp; c &gt; d</root>")
name = xml.get_attr(e, "name")
text = xml.get_text(e)
""", monkeypatch)
    assert env["name"] == "Tom & Jerry"
    assert env["text"] == "a < b & c > d"


def test_parse_skips_xml_declaration_and_comments(monkeypatch):
    # parse() used to treat a leading "<?xml ...?>" declaration or a
    # leading "<!-- ... -->" comment as the document's root element
    # itself (e.g. producing a top-level "?xml" element), so any real
    # document starting with the standard XML declaration - which is
    # almost all of them - failed to parse into its actual root.
    env = run("""import xml
e = xml.parse("<?xml version=\\"1.0\\" encoding=\\"UTF-8\\"?>\\n<!-- note --><root attr=\\"x\\">hi</root>")
name = e["name"]
attr = xml.get_attr(e, "attr")
text = xml.get_text(e)
""", monkeypatch)
    assert env["name"] == "root"
    assert env["attr"] == "x"
    assert env["text"] == "hi"


def test_tostring_parse_roundtrip(monkeypatch):
    env = run("""import xml
e = xml.element("root", {"name": "Tom & Jerry"})
xml.set_text(e, "a < b & c > d")
s = xml.tostring(e)
e2 = xml.parse(s)
name = xml.get_attr(e2, "name")
text = xml.get_text(e2)
""", monkeypatch)
    assert env["name"] == "Tom & Jerry"
    assert env["text"] == "a < b & c > d"
