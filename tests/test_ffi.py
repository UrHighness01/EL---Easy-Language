#!/usr/bin/env python3
"""Test FFI functionality"""

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def test_ffi_json_basic():
    """Test basic FFI with JSON module"""
    code = """
# Test py_import
json = py_import("json")

# Test JSON dumps
data = {"name": "Alice", "age": 30}
json_str = json.dumps(data)

# Test JSON loads
parsed = json.loads(json_str)
assert parsed["name"] == "Alice"
assert parsed["age"] == 30
"""
    tokens = Lexer(code).lex()
    program = Parser(tokens).parse()
    interp = Interpreter()
    interp.exec(program)


def test_ffi_type_checking():
    """Test py_type function"""
    code = """
json = py_import("json")
data = {"key": "value"}
json_str = json.dumps(data)
result = py_type(json_str)
assert result == "str"
"""
    tokens = Lexer(code).lex()
    program = Parser(tokens).parse()
    interp = Interpreter()
    interp.exec(program)


def test_ffi_dir():
    """Test py_dir function"""
    code = """
json = py_import("json")
attrs = py_dir(json)
assert "loads" in attrs
assert "dumps" in attrs
"""
    tokens = Lexer(code).lex()
    program = Parser(tokens).parse()
    interp = Interpreter()
    interp.exec(program)


def test_ffi_math():
    """Test FFI with math module"""
    code = """
math = py_import("math")
result = math.sqrt(16)
assert result == 4.0
pi = math.pi
assert pi > 3.14
assert pi < 3.15
"""
    tokens = Lexer(code).lex()
    program = Parser(tokens).parse()
    interp = Interpreter()
    interp.exec(program)


if __name__ == '__main__':
    # Can still run directly for manual testing
    print("Testing FFI...")
    test_ffi_json_basic()
    print("✅ JSON test passed")
    test_ffi_type_checking()
    print("✅ Type checking test passed")
    test_ffi_dir()
    print("✅ Dir test passed")
    test_ffi_math()
    print("✅ Math test passed")
    print("\n✅ All FFI tests successful!")



def test_ffi_list_conversion_does_not_corrupt_caller_instances():
    # Regression test: el_to_python converted list elements in place,
    # permanently replacing ELInstance objects with plain dicts in the
    # caller's list just from passing it to an FFI function.
    code = """
import random
class N:
    def __init__(v):
        self.v = v
    def __repr__():
        return f"N({self.v})"
a = [N(1), N(2)]
picked = random.choice(a)
still_inst = repr(a[0]) == "N(1)"
attr_ok = a[0].v == 1
"""
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    assert interp.env.get("still_inst") is True
    assert interp.env.get("attr_ok") is True


def test_ffi_dict_conversion_does_not_corrupt_caller_instances():
    code = """
class N:
    def __init__(v):
        self.v = v
    def __repr__():
        return f"N({self.v})"
js = py_import("json")
d = {"x": N(5)}
s = js.dumps(d)
still_inst = repr(d["x"]) == "N(5)"
"""
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    assert interp.env.get("still_inst") is True
    assert interp.env.get("s") == '{"x": {"v": 5}}'


def test_ffi_heapq_and_bisect_still_mutate_primitive_lists_in_place():
    code = """
import heapq
import bisect
h = [5, 1, 3]
heapq.heapify(h)
heapq.heappush(h, 0)
r1 = h
a = [1, 3, 5]
bisect.insort(a, 4)
r2 = a
"""
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    assert interp.env.get("r1") == [0, 1, 3, 5]
    assert interp.env.get("r2") == [1, 3, 4, 5]


def test_python_to_el_does_not_rewrap_el_native_callables():
    # Regression test: python_to_el wrapped an EL Function returned
    # unchanged by a real Python decorator (e.g. functools.wraps, which
    # returns its `wrapper` argument by reference) into a PythonFunction,
    # since Function defines __call__ and so looks "callable" to Python.
    # Calling through that extra PythonFunction layer then applied the
    # FFI argument-conversion calling convention instead of EL's own,
    # breaking the call entirely ("object of type 'int' has no len()").
    code = """
import functools

def log(func):
    @functools.wraps(func)
    def wrapper(*args):
        return func(*args)
    return wrapper

@log
def add(a, b):
    return a + b

r_type = type(add)
r_call = add(1, 2)
r_name = add.__name__
r_qualname = add.__qualname__
"""
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    assert interp.env.get('r_type') == 'Function'
    assert interp.env.get('r_call') == 3
    assert interp.env.get('r_name') == 'add'
    assert interp.env.get('r_qualname') == 'add'


def test_functools_wraps_does_not_clobber_wrapper_implementation():
    # Regression test: functools.wraps delegated to real Python's
    # functools.wraps, whose update_wrapper does
    # `wrapper.__dict__.update(wrapped.__dict__)` by default - for EL
    # Function objects, __dict__ *is* the implementation (name, params,
    # body, closure, ...), so this silently replaced the wrapper's own
    # body/params with the wrapped function's, breaking decorators that
    # add real behavior (e.g. an auth check) around the call.
    code = """
import functools

def requires_auth(role):
    def deco(fn):
        @functools.wraps(fn)
        def wrapper(user, *args, **kwargs):
            if user != role:
                raise PermissionError("nope")
            return fn(user, *args, **kwargs)
        return wrapper
    return deco

@requires_auth("admin")
def do_thing(user, x):
    return f"{user} did {x}"

r_allowed = do_thing("admin", 42)
blocked = false
try:
    do_thing("guest", 1)
except PermissionError:
    blocked = true
"""
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    assert interp.env.get('r_allowed') == "admin did 42"
    assert interp.env.get('blocked') is True


def test_el_to_python_unwraps_builtin_type_callables():
    # Regression test: EL's builtin-type callables (int(), str(), ...)
    # are bare Python functions tagged with `_python_type` rather than
    # real type objects (so they work as e.g.
    # collections.defaultdict(list) factories) - el_to_python passed
    # them through as plain callables instead of unwrapping to the real
    # type, so e.g. functools.singledispatch's register(int) saw the
    # wrapper function instead of the class and rejected it.
    code = """
js = py_import("json")
import collections
d = collections.defaultdict(int)
d["a"] += 1
r_defaultdict = dict(d)
"""
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    assert interp.env.get('r_defaultdict') == {"a": 1}


def test_el_to_python_unwraps_type_for_real_type_check():
    from el.ffi import el_to_python
    from el.interpreter import Interpreter as _Interp
    interp = _Interp()
    int_builtin = interp.env.get('int')
    assert el_to_python(int_builtin) is int
    str_builtin = interp.env.get('str')
    assert el_to_python(str_builtin) is str


def test_python_object_supports_full_binary_operator_set():
    # Regression test: PythonObject (wrapping a real Python object that
    # crossed the FFI boundary, e.g. collections.Counter) only defined
    # __add__/__truediv__ - every other binary operator (-, &, |, ^, *,
    # //, %, **, <<, >>, and comparisons) raised "unsupported operand
    # type(s)" even though the wrapped Python class itself supports them.
    code = """
import collections
c1 = collections.Counter("aab")
c2 = collections.Counter("abb")
r_add = dict(c1 + c2)
r_sub = dict(c1 - c2)
r_and = dict(c1 & c2)
r_or = dict(c1 | c2)
"""
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    assert interp.env.get('r_add') == {'a': 3, 'b': 3}
    assert interp.env.get('r_sub') == {'a': 1}
    assert interp.env.get('r_and') == {'a': 1, 'b': 1}
    assert interp.env.get('r_or') == {'a': 2, 'b': 2}


def test_next_on_python_object_wrapped_iterator(monkeypatch):
    # Regression test: PythonObject only defined __iter__, not
    # __next__, so next() on a PythonObject wrapping a real iterator
    # that doesn't support direct for-loop-first usage (e.g. one of
    # the two independent iterators from itertools.tee()) raised
    # "'PythonObject' object is not an iterator". Forces the FFI
    # itertools module (not the pure-EL one conftest defaults to),
    # since this exercises python_to_el's PythonObject wrapping.
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    code = """
import itertools
a, b = itertools.tee([1, 2, 3], 2)
r1 = next(a)
r2 = next(a)
r_rest_a = list(a)
r_rest_b = list(b)
"""
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    assert interp.env.get('r1') == 1
    assert interp.env.get('r2') == 2
    assert interp.env.get('r_rest_a') == [3]
    assert interp.env.get('r_rest_b') == [1, 2, 3]
