"""Regression test: a Python object wrapped as PythonObject (e.g. a
real xml.etree.ElementTree.Element returned by findall()) printed as the
generic "<PythonObject 'ClassName' at id(...)>" whenever it appeared
inside a printed list/dict, instead of delegating to the wrapped
object's own __repr__ (e.g. real Python's own "<Element 'tag' at
0x...>"). Printing such an object directly (not inside a container)
already worked correctly through other dunders - only this
repr-inside-a-container path was wrong.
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


def test_wrapped_element_repr_in_list(capsys):
    code = """
import xml.etree.ElementTree as ET
root = ET.fromstring("<root><child/></root>")
items = root.findall("child")
print(items[0])
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert len(out) == 1
    assert out[0].startswith("<Element 'child' at 0x")
    assert "PythonObject" not in out[0]
