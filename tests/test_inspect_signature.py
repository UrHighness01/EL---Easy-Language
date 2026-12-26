"""Regression tests for inspect.signature()/getfullargspec() on EL functions
and for FFI namedtuple conversion preserving field-name access.
"""
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp


def test_signature_shows_defaults_vararg_kwonly_order():
    # Regression test: inspect.signature(f) on an EL function ignored
    # defaults entirely and put keyword-only params before *vararg
    # (wrong order, wrong kind) - e.g. `(a, b=2, *args, c, **kwargs)`
    # rendered as `(a, b, c, *args, **kwargs)`.
    interp = run("""
import inspect
def f(a, b=2, *args, c, d=9, **kwargs):
    pass
r = str(inspect.signature(f))
""")
    assert interp.env.get('r') == "(a, b=2, *args, c, d=9, **kwargs)"


def test_getfullargspec_defaults_and_kwonly():
    interp = run("""
import inspect
def f(a, b=2, *args, c, d=9, **kwargs):
    pass
spec = inspect.getfullargspec(f)
r_args = spec.args
r_varargs = spec.varargs
r_varkw = spec.varkw
r_defaults = spec.defaults
r_kwonlyargs = spec.kwonlyargs
r_kwonlydefaults = spec.kwonlydefaults
""")
    assert interp.env.get('r_args') == ['a', 'b']
    assert interp.env.get('r_varargs') == 'args'
    assert interp.env.get('r_varkw') == 'kwargs'
    assert interp.env.get('r_defaults') == [2]
    assert interp.env.get('r_kwonlyargs') == ['c', 'd']
    assert interp.env.get('r_kwonlydefaults') == {'d': 9}


def test_ffi_namedtuple_keeps_field_access():
    # Regression test: python_to_el flattened namedtuples (tuple
    # subclasses, e.g. inspect.FullArgSpec) into plain EL lists,
    # discarding field names so `.args`/`.varargs`/etc. raised
    # "Left side of '.' must be a module, class, or instance".
    interp = run("""
import collections
Point = collections.namedtuple("Point", ["x", "y"])
p = Point(1, 2)
r_x = p.x
r_y = p.y
r_idx0 = p[0]
r_list = list(p)
r_len = len(p)
""")
    assert interp.env.get('r_x') == 1
    assert interp.env.get('r_y') == 2
    assert interp.env.get('r_idx0') == 1
    assert interp.env.get('r_list') == [1, 2]
    assert interp.env.get('r_len') == 2


def test_getmembers_on_el_class():
    # Regression test: inspect.getmembers() wasn't implemented at all
    # ("Attribute 'getmembers' not found") - an ELClass isn't a real
    # Python object, so it needed its own MRO-walking implementation
    # rather than delegating to the real inspect.getmembers().
    interp = run("""
import inspect

class A:
    def method():
        pass
    x = 1

names = [m[0] for m in inspect.getmembers(A, inspect.isfunction)]
all_names = [m[0] for m in inspect.getmembers(A)]
""")
    assert interp.env.get('names') == ['method']
    all_names = interp.env.get('all_names')
    assert 'method' in all_names
    assert 'x' in all_names
