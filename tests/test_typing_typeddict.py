"""Regression test: typing.TypedDict was missing entirely ("Symbol
'TypedDict' not found in module 'typing'"). Matching real Python,
subclassing it and constructing an instance (Movie(title=..., year=...))
just returns a plain dict - TypedDict contributes no actual runtime
behavior/validation, purely a static-typing aid.
"""
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_typeddict_construction_returns_plain_dict(monkeypatch):
    env = run("""
from typing import TypedDict
class Movie(TypedDict):
    title: str
    year: int

m = Movie(title="Blade Runner", year=1982)
r_title = m["title"]
r_year = m["year"]
r_type = type(m)
""", monkeypatch)
    assert env["r_title"] == "Blade Runner"
    assert env["r_year"] == 1982
    assert env["r_type"] == "dict"
