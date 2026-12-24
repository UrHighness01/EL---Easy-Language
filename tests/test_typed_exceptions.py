from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter, UserExceptionEL, RuntimeErrorEL


def run(code: str):
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp

def test_basic_typed_catch():
    code = """
try:
    raise ValueError("bad")
except ValueError as e:
    msg = e
"""
    interp = run(code)
    assert interp.env.get('msg') == 'bad'

def test_catch_all():
    code = """
try:
    raise ValueError("x")
except BaseException as e:
    got = e
"""
    interp = run(code)
    assert interp.env.get('got') == 'x'

def test_mismatched_type_rethrows():
    code = """
flag = 0
try:
    raise ValueError("x")
except RuntimeError as e:
    flag = 1
"""
    try:
        run(code)
        assert False, 'Expected uncaught'
    except UserExceptionEL as ue:
        # ensure original value preserved
        assert ue.value['value'] == 'x'

def test_reraise():
    code = """
try:
    try:
        raise ValueError("inner")
    except ValueError as e:
        raise
except ValueError as e:
    final = e
"""
    interp = run(code)
    assert interp.env.get('final') == 'inner'


def test_multi_type_except_tuple_matches_first_type():
    code = """
try:
    raise ValueError("bad")
except (ValueError, TypeError) as e:
    msg = e
"""
    interp = run(code)
    assert interp.env.get('msg') == 'bad'


def test_multi_type_except_tuple_matches_second_type():
    code = """
try:
    raise TypeError("nope")
except (ValueError, TypeError) as e:
    msg = e
"""
    interp = run(code)
    assert str(interp.env.get('msg')) == 'nope'


def test_multi_type_except_tuple_falls_through_to_next_handler():
    code = """
try:
    raise KeyError("missing")
except (ValueError, TypeError):
    msg = "wrong"
except KeyError as e:
    msg = e
"""
    interp = run(code)
    assert str(interp.env.get('msg')) == "'missing'"


def test_positional_only_as_keyword_raises_catchable_type_error():
    code = """
def f(a, /, b):
    return a + b
caught = false
try:
    f(a=1, b=2)
except TypeError:
    caught = true
"""
    interp = run(code)
    assert interp.env.get('caught') is True


def test_unexpected_keyword_arg_raises_catchable_type_error():
    code = """
def f(a, b):
    return a + b
caught = false
try:
    f(a=1, b=2, c=3)
except TypeError:
    caught = true
"""
    interp = run(code)
    assert interp.env.get('caught') is True


def test_duplicate_positional_and_keyword_arg_raises_catchable_type_error():
    code = """
def f(a, b):
    return a + b
caught = false
try:
    f(1, 2, a=3)
except TypeError:
    caught = true
"""
    interp = run(code)
    assert interp.env.get('caught') is True


def test_attribute_not_found_on_instance_raises_catchable_attribute_error():
    code = """
class A:
    def method():
        return 1
a = A()
caught = false
try:
    a.nonexistent
except AttributeError:
    caught = true
"""
    interp = run(code)
    assert interp.env.get('caught') is True


def test_attribute_not_found_on_class_raises_catchable_attribute_error():
    code = """
class A:
    def method():
        return 1
caught = false
try:
    A.nonexistent
except AttributeError:
    caught = true
"""
    interp = run(code)
    assert interp.env.get('caught') is True


def test_undefined_variable_raises_catchable_name_error():
    code = """
caught = false
try:
    x = undefined_thing
except NameError:
    caught = true
"""
    interp = run(code)
    assert interp.env.get('caught') is True


def test_dict_missing_key_raises_catchable_key_error():
    code = """
d = {"a": 1}
caught = false
try:
    d["b"]
except KeyError:
    caught = true
"""
    interp = run(code)
    assert interp.env.get('caught') is True


def test_list_out_of_range_raises_catchable_index_error():
    code = """
l = [1, 2, 3]
caught = false
try:
    l[10]
except IndexError:
    caught = true
"""
    interp = run(code)
    assert interp.env.get('caught') is True


def test_native_int_conversion_raises_catchable_value_error():
    code = """
caught = false
try:
    int("abc")
except ValueError:
    caught = true
"""
    interp = run(code)
    assert interp.env.get('caught') is True


def test_raw_python_exception_from_function_body_preserves_type():
    code = """
def boom():
    raise TypeError("bad")

caught = false
try:
    boom()
except TypeError:
    caught = true
"""
    interp = run(code)
    assert interp.env.get('caught') is True


def test_raw_python_exception_from_nested_function_calls_preserves_type():
    code = """
def inner():
    raise ValueError("deep")

def outer():
    inner()

caught = false
try:
    outer()
except ValueError:
    caught = true
"""
    interp = run(code)
    assert interp.env.get('caught') is True


def test_json_dumps_unsupported_type_raises_catchable_type_error():
    code = """
import json
class Foo:
    pass
f = Foo()
caught = false
try:
    json.dumps(f)
except TypeError:
    caught = true
"""
    interp = run(code)
    assert interp.env.get('caught') is True


def test_exception_class_matches_across_module_boundaries(monkeypatch):
    # Regression: ExceptionClass.is_instance() compared by Python object
    # identity, but each imported .el module executes with its own fresh
    # Interpreter/globals, so a builtin exception type like ValueError
    # raised inside an imported module's code is a *different*
    # ExceptionClass object than the caller's own `except ValueError:`
    # resolves - identity comparison falsely failed to match them.
    import os
    os.environ['EL_PURE_STDLIB'] = '1'
    code = """
from enum import Enum
class Status(Enum):
    ACTIVE = "active"
caught = false
try:
    Status("nope")
except ValueError:
    caught = true
"""
    interp = run(code)
    assert interp.env.get('caught') is True


def test_bare_exception_class_raise_is_instantiated():
    code = """
caught = false
try:
    raise NotImplementedError
except NotImplementedError:
    caught = true
"""
    interp = run(code)
    assert interp.env.get('caught') is True


def test_bare_exception_class_raise_from_method_preserves_type():
    code = """
class Shape:
    def area():
        raise NotImplementedError
caught = false
try:
    Shape().area()
except NotImplementedError:
    caught = true
"""
    interp = run(code)
    assert interp.env.get('caught') is True
