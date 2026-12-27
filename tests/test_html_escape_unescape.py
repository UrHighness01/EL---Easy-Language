"""Regression test: html.escape()/html.unescape() ("Attribute 'escape'
not found") weren't exported at all - the EL `html` module is a
templating DSL (html.div/.p/.a/...), not real Python's html module, but
`import html` resolves to it either way, so real Python's escape/
unescape are added alongside the existing templating helpers.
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


def test_escape_and_unescape_roundtrip(capsys):
    code = """
import html
s = html.escape("<b>bold & 'quoted'</b>")
print(s)
print(html.unescape(s))
print(html.unescape("&#65;&#x42;&nbsp;"))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == [
        "&lt;b&gt;bold &amp; &#x27;quoted&#x27;&lt;/b&gt;",
        "<b>bold & 'quoted'</b>",
        "AB\u00a0",
    ]


def test_unescape_does_not_double_unescape_decoded_numeric_refs(capsys):
    # A numeric reference like "&#38;amp;" decodes to the literal text
    # "&amp;". A naive multi-pass unescape (named entities, then
    # numeric refs, then a final "&amp;" -> "&" cleanup pass) would
    # wrongly re-interpret that newly-produced "&amp;" text as if it
    # had been in the original string, over-unescaping it to "&".
    # CPython's html.unescape only unescapes entities present in the
    # original text, never ones formed by decoding another entity.
    code = """
import html
print(html.unescape("&#38;amp;"))
print(html.unescape("&amp;lt;"))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["&amp;", "&lt;"]
