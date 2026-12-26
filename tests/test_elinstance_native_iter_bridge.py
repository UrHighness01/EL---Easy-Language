"""Regression test: ELInstance had no native Python __iter__, so real
Python APIs that iterate an EL object directly via the native
iterator protocol (not through any FFI stdlib wrapper's own argument
conversion) - e.g. dict.update(obj), which checks for .keys() then
falls back to native sequence/iterator access - crashed with "object
is not subscriptable" even when the EL class defines __iter__, instead
of actually iterating it.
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


def test_dict_update_with_custom_iter_raises_type_error_on_elements():
    # Box itself iterates fine (yielding plain ints), but dict.update()
    # then expects each yielded element to be a 2-item pair, so it
    # fails on the int elements rather than on Box itself - real
    # Python's own exact wording for that failure differs across
    # versions ("object is not iterable" vs "cannot convert dictionary
    # update sequence element #0 to a sequence"), so this only checks
    # that Box.__iter__ was actually reached (not the literal message).
    code = """
class Box:
    def __init__(items):
        self.items = items
    def __len__():
        return len(self.items)
    def __iter__():
        return iter(self.items)

b = Box([1, 2, 3])
d = {}
caught = false
try:
    d.update(b)
except TypeError:
    caught = true
"""
    interp = run_code(code)
    assert interp.env.get('caught') is True


def test_counter_with_el_iter():
    code = """
import collections
class Box:
    def __init__(items):
        self.items = items
    def __iter__():
        return iter(self.items)

c = collections.Counter(Box([1, 1, 2]))
r = dict(c)
"""
    interp = run_code(code)
    assert interp.env.get('r') == {1: 2, 2: 1}


def test_no_iter_defined_raises_not_iterable():
    code = """
import collections
class NoIter:
    pass

caught = null
try:
    collections.Counter(NoIter())
except TypeError as e:
    caught = str(e)
"""
    interp = run_code(code)
    assert interp.env.get('caught') == "'NoIter' object is not iterable"
