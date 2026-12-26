"""Regression test: configparser.ConfigParser() was missing __setitem__
(assigning a whole section as a dict, e.g. config["s"] = {...}), write()
(serializing to a file-like object), and read_file() (parsing from a
file-like object) - all supported by real Python's ConfigParser.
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


def test_setitem_assigns_whole_section(capsys):
    code = """
import configparser
config = configparser.ConfigParser()
config["section1"] = {"key1": "value1", "key2": "42"}
print(config["section1"]["key1"])
print(config.sections())
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["value1", "['section1']"]


def test_write_and_read_file_via_stringio(capsys):
    code = """
import configparser
import io

config = configparser.ConfigParser()
config["s"] = {"k": "v"}
buf = io.StringIO()
config.write(buf)
print("[s]" in buf.getvalue())

buf2 = io.StringIO("[s]\\nk = v\\n")
c2 = configparser.ConfigParser()
c2.read_file(buf2)
print(c2["s"]["k"])
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["True", "v"]
