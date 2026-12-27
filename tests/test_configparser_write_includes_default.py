"""Regression test: ConfigParser.write() silently dropped the [DEFAULT]
section. write() iterated only self.sections(), which (correctly, matching
real Python) excludes DEFAULT since it's a fallback section rather than a
regular one - but that meant DEFAULT's own values never made it into the
written output at all, unlike real Python's ConfigParser.write(), which
emits [DEFAULT] first whenever it has any items.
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


def test_write_includes_default_section(capsys):
    code = """
import configparser
import io

config = configparser.ConfigParser()
config.read_string("[DEFAULT]\\nx = 1\\n[sec]\\ny = 2\\n")
buf = io.StringIO()
config.write(buf)
text = buf.getvalue()
print("[DEFAULT]" in text)
print("x = 1" in text)
print("[sec]" in text)
print("y = 2" in text)

# Round-trip: re-reading the written output should still see the default.
c2 = configparser.ConfigParser()
c2.read_string(text)
print(c2.get("sec", "x"))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["True", "True", "True", "True", "1"]


def test_write_omits_default_section_when_empty(capsys):
    code = """
import configparser
import io

config = configparser.ConfigParser()
config.read_string("[sec]\\ny = 2\\n")
buf = io.StringIO()
config.write(buf)
print("[DEFAULT]" in buf.getvalue())
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["False"]
