import pytest
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter, UserExceptionEL


def run(code: str):
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp


def test_raise_basic():
    code = """

raise 42
"""
    with pytest.raises(UserExceptionEL):
        run(code)


def test_try_except_catches():
    code = """

try:
    raise "boom"
except e:
    msg = e
"""
    interp = run(code)
    assert interp.env.get('msg') == "boom"


def test_try_finally_runs():
    code = """

flag = 0
try:
    raise 1
except x:
    flag = 1
finally:
    flag = flag + 10
"""
    interp = run(code)
    assert interp.env.get('flag') == 11


def test_try_else_runs():
    code = """

x = 0
try:
    y = 1
except e:
    x = -1
else:
    x = 5
"""
    interp = run(code)
    assert interp.env.get('x') == 5


def test_bare_except_catches_engine_level_division_by_zero():
    # Engine-level faults (RuntimeErrorEL) used to always propagate
    # uncaught through try/except, even a bare one -- only explicit
    # `raise`s (UserExceptionEL) were catchable. Fixed so defensive
    # try/except guards around things like 1/0 actually work.
    code = """

caught = false
try:
    x = 1 / 0
except e:
    caught = true
"""
    interp = run(code)
    assert interp.env.get('caught') is True


def test_bare_except_catches_engine_level_bad_int_conversion():
    code = """

caught = false
try:
    x = int("not a number")
except e:
    caught = true
    msg = str(e)
"""
    interp = run(code)
    assert interp.env.get('caught') is True
    # `e` is now a real ValueError instance (matching Python's own
    # `except Exception as e:` semantics - e.args/type(e) work), not a
    # bare message string.
    assert "invalid literal" in interp.env.get('msg')


def test_explicit_raise_still_catchable_alongside_engine_errors():
    # Guard against the fix accidentally breaking the existing,
    # already-working UserExceptionEL catch path.
    code = """

results = []
try:
    raise "boom"
except e:
    results.append(e)
try:
    y = 1 / 0
except e:
    results.append("div")
"""
    interp = run(code)
    assert interp.env.get('results') == ["boom", "div"]


def test_caught_exception_message_not_polluted_by_traceback_when_raised_in_a_call():
    # Regression: a raw Python exception (e.g. `raise
    # NotImplementedError("msg")`) raised from *inside a function call*
    # gets wrapped with traceback text by _augment_error() as it
    # propagates up through the call-return path (for eventual
    # top-level error reporting) - but that traceback-dump message was
    # also what got bound to `e` in the enclosing `except X as e:`,
    # instead of the original clean message, even though the exact
    # same raise at the top level (not inside a call) was unaffected.
    code = """
class Animal:
    def speak():
        raise NotImplementedError("subclass must implement")

a = Animal()
try:
    a.speak()
except NotImplementedError as e:
    msg = str(e)
"""
    interp = run(code)
    assert interp.env.get('msg') == "subclass must implement"


def test_uncaught_engine_error_still_propagates_without_except():
    # Not wrapping EVERYTHING in a blanket catch -- code with no
    # try/except at all must still see the fault.
    code = """

x = 1 / 0
"""
    with pytest.raises(Exception):
        run(code)


def test_except_el_class_does_not_catch_unrelated_exception():
    # Regression test: an EL class used in `except MyError:` fell into
    # the legacy "unknown type -> catch-all" branch and matched *any*
    # exception, so `except ValueError` after it was unreachable.
    code = """
class MyError:
    def __init__(msg):
        self.msg = msg

outcome = ""
try:
    raise ValueError("serious")
except MyError:
    outcome = "wrongly caught"
except ValueError as e:
    outcome = "caught ValueError: " + str(e)
"""
    interp = run(code)
    assert interp.env.get('outcome') == "caught ValueError: serious"


def test_except_el_class_catches_its_own_instance_and_subclass():
    code = """
class MyError:
    def __init__(msg):
        self.msg = msg
class SubError(MyError):
    pass

r1 = ""
try:
    raise MyError("base")
except MyError as e:
    r1 = e.msg

r2 = ""
try:
    raise SubError("sub")
except MyError as e:
    r2 = e.msg
"""
    interp = run(code)
    assert interp.env.get('r1') == "base"
    assert interp.env.get('r2') == "sub"


def test_except_el_class_matching_in_async_function():
    code = """
import asyncio

class MyError:
    def __init__(msg):
        self.msg = msg

async def main():
    try:
        raise ValueError("serious")
    except MyError:
        return "wrongly caught"
    except ValueError as e:
        return "caught: " + str(e)

result = asyncio.run(main())
"""
    interp = run(code)
    assert interp.env.get('result') == "caught: serious"


def test_exception_base_class_exists_and_matches():
    # Regression test: `Exception` wasn't defined at all in EL's globals -
    # `except Exception:` only worked by accident via the legacy
    # unknown-name catch-all, and `issubclass(ValueError, Exception)`
    # raised "issubclass() arg 1 must be a class".
    code = """
caught = ""
try:
    raise ValueError("v")
except Exception as e:
    caught = "value"

sub1 = issubclass(ValueError, Exception)
sub2 = issubclass(ValueError, BaseException)
sub3 = issubclass(Exception, BaseException)
sub4 = issubclass(GeneratorExit, Exception)
"""
    interp = run(code)
    assert interp.env.get('caught') == "value"
    assert interp.env.get('sub1') is True
    assert interp.env.get('sub2') is True
    assert interp.env.get('sub3') is True
    assert interp.env.get('sub4') is False


def test_generator_exit_not_caught_by_except_exception():
    code = """
outcome = ""
try:
    raise GeneratorExit()
except Exception:
    outcome = "wrongly caught by Exception"
except BaseException:
    outcome = "caught by BaseException"
"""
    interp = run(code)
    assert interp.env.get('outcome') == "caught by BaseException"


def test_except_as_binds_real_typed_exception_not_bare_string():
    # Regression test: `except KeyError as e:`/`except NameError as e:`/
    # etc. bound `e` to a bare message string whenever the underlying
    # error was a RuntimeErrorEL (used for all the interpreter's own
    # internally-raised errors - undefined variable, bad subscript,
    # etc.), so type(e)/e.args crashed ("Left side of '.' must be a
    # module, class, or instance") and type(e) reported "str" instead
    # of the real exception class.
    code = """
caught_key = false
try:
    d = {}
    d["missing"]
except KeyError as e:
    caught_key = true
    key_args = e.args
    key_type_name = type(e).__name__

caught_name = false
try:
    print(totally_undefined_name_xyz)
except NameError as e:
    caught_name = true
    name_args_len = len(e.args)
    name_type_name = type(e).__name__
"""
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    assert interp.env.get('caught_key') is True
    assert interp.env.get('key_type_name') == 'KeyError'
    assert len(interp.env.get('key_args')) == 1
    assert interp.env.get('caught_name') is True
    assert interp.env.get('name_type_name') == 'NameError'
    assert interp.env.get('name_args_len') == 1


def test_dict_keyerror_message_matches_python_without_extra_prefix_or_quoting():
    """dict[missing_key] previously raised a RuntimeErrorEL wrapping
    the message as "Indexing error: 'x'" (an internal-sounding prefix
    not present in Python's own output), and separately, binding the
    caught exception back to a real KeyError instance double-repr'd
    the key (since the wrapper's already-repr'd string message became
    the reconstructed KeyError's own single arg, and KeyError's __str__
    applies repr() to that arg again).
    """
    code = """
d = {}
msg = ""
try:
    d["x"]
except KeyError as e:
    msg = str(e)
"""
    interp = run(code)
    assert interp.env.get('msg') == "'x'"


def test_list_indexerror_message_matches_python():
    code = """
l = [1, 2, 3]
msg = ""
try:
    l[10]
except IndexError as e:
    msg = str(e)
"""
    interp = run(code)
    assert interp.env.get('msg') == "list index out of range"


def test_keyerror_raised_from_inside_a_method_call_not_double_repr_quoted():
    """`raise KeyError(f"...")` from inside a method call (crossing a
    call boundary, so _wrap_native_exc runs) previously double-repr'd
    the key when the caller bound it via `except KeyError as e:` -
    _wrap_native_exc stored str(e) (already repr-quoted, since
    KeyError's own __str__ applies repr() to its arg) as
    _original_message, and _el_pytype_binding_value then reconstructed
    KeyError(that_already_quoted_string), repr-quoting it a second
    time.
    """
    code = """
class Inventory:
    def remove(name):
        raise KeyError("not enough " + name)

inv = Inventory()
msg = ""
try:
    inv.remove("banana")
except KeyError as e:
    msg = str(e)
"""
    interp = run(code)
    assert interp.env.get('msg') == "'not enough banana'"


def test_builtin_exception_multi_arg_construction_does_not_crash():
    """ExceptionClass.__call__ previously only accepted a single
    `value` positional, so `ValueError("a", "b", 3)` crashed outright
    with "ExceptionClass.__call__() takes from 1 to 2 positional
    arguments but 4 were given" instead of real Python's behavior of
    constructing the exception with all args stored in `.args`. Full
    `.args`/`.__cause__` support on the bound `except X as e:` value
    remains a known, deeper gap - this only checks construction no
    longer crashes and the first arg is still usable as the message.
    """
    code = """
msg = ""
try:
    raise ValueError("a", "b", 3)
except ValueError as e:
    msg = str(e)
"""
    interp = run(code)
    # Real Python: str(e) for multi-arg ValueError returns the tuple repr,
    # not just the first arg - matching CPython's behavior.
    assert interp.env.get('msg') == "('a', 'b', 3)"
