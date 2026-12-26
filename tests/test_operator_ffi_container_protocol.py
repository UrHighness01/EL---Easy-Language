"""Regression test: el/stdlib/operator.py's contains()/getitem()/
setitem()/delitem()/countOf()/indexOf() flattened an ELInstance
argument into a plain dict of its fields via the generic FFI argument
conversion, losing the object's identity before any native in/[]
operation could reach its custom __contains__/__getitem__/__setitem__/
__delitem__ - e.g. operator.getitem(custom_obj, 1) silently operated on
{'items': [...]} instead of custom_obj itself. Also covers the new
ELInstance.__setitem__/__delitem__ native dunder bridges these fixes
depend on.

These tests must run with EL_PURE_STDLIB=0 (unset), since
pure_stdlib's operator.el is plain EL code that was never affected by
this FFI-argument-conversion bug in the first place.
"""
import os
import pytest
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    old = os.environ.get('EL_PURE_STDLIB')
    os.environ['EL_PURE_STDLIB'] = '0'
    try:
        interp = Interpreter()
        toks = Lexer(code).lex()
        program = Parser(toks).parse()
        interp.exec(program)
        return interp
    finally:
        if old is None:
            os.environ.pop('EL_PURE_STDLIB', None)
        else:
            os.environ['EL_PURE_STDLIB'] = old


def test_operator_getitem_on_custom_class():
    code = """
class Box:
    def __init__(items):
        self.items = items
    def __getitem__(i):
        return self.items[i]

b = Box([10, 20, 30])
import operator
r = operator.getitem(b, 1)
"""
    interp = run_code(code)
    assert interp.env.get('r') == 20


def test_operator_contains_on_custom_class():
    code = """
class Box:
    def __init__(items):
        self.items = items
    def __contains__(item):
        return item in self.items

b = Box([1, 2, 3])
import operator
r1 = operator.contains(b, 2)
r2 = operator.contains(b, 99)
"""
    interp = run_code(code)
    assert interp.env.get('r1') is True
    assert interp.env.get('r2') is False


def test_operator_setitem_and_delitem_on_custom_class():
    code = """
class SItem:
    def __init__():
        self.data = {}
    def __setitem__(key, value):
        self.data[key] = value
    def __delitem__(key):
        del self.data[key]

s = SItem()
import operator
operator.setitem(s, "a", 1)
after_set = dict(s.data)
operator.delitem(s, "a")
after_del = dict(s.data)
"""
    interp = run_code(code)
    assert interp.env.get('after_set') == {"a": 1}
    assert interp.env.get('after_del') == {}


def test_operator_countof_indexof_still_work_on_plain_lists():
    code = """
import operator
c = operator.countOf([1, 1, 2, 1], 1)
i = operator.indexOf([5, 6, 7], 6)
"""
    interp = run_code(code)
    assert interp.env.get('c') == 3
    assert interp.env.get('i') == 1
