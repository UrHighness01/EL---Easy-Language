"""Regression test: a class's __annotations__ was a bare list of
field names instead of the real Python {name: type} dict - dataclass
field discovery only ever needed the names (so it worked either way),
but code inspecting __annotations__ directly (or comparing it to real
Python's shape) saw the wrong type.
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


def test_class_annotations_is_a_dict_of_name_to_type():
    interp = run_code("""
class Point:
    x: int
    y: str = "default"

ann = Point.__annotations__
""")
    ann = interp.env.values["ann"]
    assert isinstance(ann, dict)
    assert list(ann.keys()) == ["x", "y"]
    assert ann["x"] is interp.env.values["int"]
    assert ann["y"] is interp.env.values["str"]


def test_dataclass_decorator_still_discovers_fields_from_dict_annotations(monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = run_code("""
import dataclasses

@dataclasses.dataclass
class Point:
    x: int
    y: int

p = Point(1, 2)
result = (p.x, p.y)
""")
    assert interp.env.values["result"] == (1, 2)
