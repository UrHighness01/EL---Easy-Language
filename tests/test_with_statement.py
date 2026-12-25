import pytest
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str) -> Interpreter:
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp


def test_with_basic_enter_exit_called():
    code = """
class Ctx:
    def __enter__():
        return 42
    def __exit__(exc):
        return null

y = 0
with Ctx() as x:
    y = x + 1
"""
    interp = run(code)
    assert interp.env.get('y') == 43


def test_with_exception_suppressed():
    # __exit__'s body is its own real scope, same as any function -- it
    # must declare `global ok` to write the module-level `ok` rather than
    # just creating its own local shadowing it (this is correct Python
    # scoping; a previous interpreter bug let assignment climb into outer
    # scopes implicitly without `global`, which this test used to rely on).
    code = """
class Ctx:
    def __enter__():
        return 'res'
    def __exit__(exc):
        global ok
        ok = exc['value']
        return true

ok = null
with Ctx() as r:
    raise ValueError('boom')
"""
    interp = run(code)
    assert interp.env.get('ok') == 'boom'


def test_with_exception_propagates_when_not_suppressed():
    code = """
class Ctx:
    def __enter__():
        return 1
    def __exit__(exc):
        return false

with Ctx() as r:
    raise ValueError('boom')
"""
    with pytest.raises(Exception):
        run(code)

def test_with_raw_python_exception_still_calls_exit():
    # A raw Python exception (raised directly via a real builtin exception
    # type like KeyError, bypassing EL's UserExceptionEL wrapping) used to
    # skip __exit__ entirely, since the with-statement handler only caught
    # UserExceptionEL/ReturnSignal/BreakSignal/ContinueSignal.
    code = """
class Ctx:
    def __enter__():
        return 1
    def __exit__(exc):
        global caught
        caught = exc
        return true

caught = null
with Ctx() as r:
    raise KeyError('missing')
after = true
"""
    interp = run(code)
    assert isinstance(interp.env.get('caught'), KeyError)
    assert interp.env.get('after') is True


def test_with_raw_python_exception_propagates_when_not_suppressed():
    code = """
class Ctx:
    def __enter__():
        return 1
    def __exit__(exc):
        return false

with Ctx() as r:
    raise KeyError('missing')
"""
    with pytest.raises(Exception):
        run(code)


def test_with_tuple_unpacking_target():
    """`with CM() as (a, b):` raised "Expected variable name after 'as'"
    - the with-statement's `as` target parser only ever accepted a
    plain name, never a parenthesized tuple-unpacking pattern, unlike
    for-loop targets and comprehension loop variables (both fixed in
    an earlier cycle).
    """
    code = """
class Ctx:
    def __enter__():
        return (1, 2)
    def __exit__(exc):
        return null

with Ctx() as (a, b):
    r = [a, b]
"""
    interp = run(code)
    assert interp.env.get('r') == [1, 2]


def test_with_nested_tuple_unpacking_target():
    code = """
class Ctx:
    def __enter__():
        return (1, (2, 3))
    def __exit__(exc):
        return null

with Ctx() as (a, (b, c)):
    r = [a, b, c]
"""
    interp = run(code)
    assert interp.env.get('r') == [1, 2, 3]


def test_with_three_param_exit_normal_and_exception():
    # Regression test: an EL class's __exit__ declaring Python's usual
    # 3-param (exc_type, exc, tb) signature raised "Missing required
    # argument 'exc' for __exit__" even on normal (no exception) exit -
    # _call_cm_fn's isinstance(fn, (Function, BuiltinFunction)) branch
    # always passed the single-element args list through unchanged,
    # unlike the raw-callable/PythonMethod branches which already
    # detected and expanded for a 3-arg __exit__.
    code = """
class CM:
    def __enter__():
        return self
    def __exit__(exc_type, exc, tb):
        log.append((exc_type, exc, tb))
        return true

log = []
with CM():
    pass

with CM():
    raise ValueError("boom")

after = "reached"
"""
    interp = run(code)
    assert interp.env.get('after') == "reached"
    log = interp.env.get('log')
    assert len(log) == 2
    assert log[0] == (None, None, None)
    assert log[1][1] is not None


def test_exit_receives_exc_type_with_python_class_style_repr():
    """The exc_type argument passed to __exit__ when an exception
    propagates out of a `with` block previously repr'd as the raw
    dataclass ExceptionClass(name='ValueError', base=...) instead of
    Python's familiar "<class 'ValueError'>" format.
    """
    code = """
class Ctx:
    def __enter__():
        return self
    def __exit__(exc_type, exc_val, exc_tb):
        self.seen = str(exc_type)
        return true

c = Ctx()
with c:
    raise ValueError("boom")
result = c.seen
"""
    interp = run(code)
    assert interp.env.get("result") == "<class 'ValueError'>"


def test_with_on_object_missing_enter_exit_raises_proper_type_error():
    """`with obj:` where obj's class defines neither __enter__ nor
    __exit__ previously raised a raw "Attribute '__enter__' not found
    on instance of 'Foo'" RuntimeErrorEL (uncatchable as TypeError,
    and not matching Python's own context-manager-protocol message) -
    ELInstance.get_attr raising its own AttributeError-flavored error
    before the with-statement's generic "must define __enter__ and
    __exit__" fallback message was ever reached.
    """
    code = """
class Foo:
    def __init__():
        pass

f = Foo()
msg = ""
try:
    with f:
        pass
except TypeError as e:
    msg = str(e)
"""
    interp = run(code)
    assert interp.env.get('msg') == (
        "'Foo' object does not support the context manager protocol "
        "(missed __exit__ method)"
    )


def test_with_vararg_exit_receives_three_arg_expansion_on_exception():
    """A `def __exit__(*args):` (varargs, not three named params)
    previously still got EL's single-exception-value shortcut (args
    == [exc_value]) instead of Python's usual 3-tuple (exc_type,
    exc_value, exc_tb) - the "needs 3-arg expansion" check only
    counted fn.params, which excludes a vararg capture entirely.
    """
    code = """
class Ctx:
    def __enter__():
        return self
    def __exit__(*args):
        self.seen = len(args)
        return true

c = Ctx()
with c:
    raise ValueError("boom")
result = c.seen
"""
    interp = run(code)
    assert interp.env.get('result') == 3


def test_pep617_parenthesized_multiple_with_items():
    """`with (A() as a, B() as b):` (PEP 617's parenthesized form for
    multiple context managers, including across line breaks and with
    an optional trailing comma) previously crashed with "Expected ')'
    after expression" - the leading '(' was consumed by
    self.expression()'s own parenthesized-expression parsing, which
    doesn't understand 'as' or a bare comma-separated items list
    inside it.
    """
    code = """
class Ctx:
    def __init__(name):
        self.name = name
    def __enter__():
        return self.name
    def __exit__(*args):
        return false

with (Ctx("a") as a, Ctx("b") as b):
    result = [a, b]
"""
    interp = run(code)
    assert interp.env.get('result') == ["a", "b"]


def test_pep617_parenthesized_with_items_multiline_and_trailing_comma():
    code = """
class Ctx:
    def __init__(name):
        self.name = name
    def __enter__():
        return self.name
    def __exit__(*args):
        return false

with (
    Ctx("a") as a,
    Ctx("b") as b,
):
    result = [a, b]
"""
    interp = run(code)
    assert interp.env.get('result') == ["a", "b"]


def test_single_parenthesized_context_manager_still_works():
    """Guard against the PEP 617 fix accidentally breaking the
    already-working case of a single context manager wrapped in
    redundant parens.
    """
    code = """
class Ctx:
    def __enter__():
        return 42
    def __exit__(*args):
        return false

with (Ctx()) as x:
    result = x
"""
    interp = run(code)
    assert interp.env.get('result') == 42


def test_with_as_bracket_target():
    """`with CM() as [y]:` (a bracket-literal unpacking target after
    'as', matching Python's own `with X() as [y]:`) previously crashed
    with "Expected variable name after 'as'" - only the parenthesized
    tuple-unpacking form was recognized there.
    """
    code = """
class Ctx:
    def __init__(val):
        self.val = val
    def __enter__():
        return [self.val]
    def __exit__(*args):
        return false

with Ctx(5) as [y]:
    result = y
"""
    interp = run(code)
    assert interp.env.get('result') == 5
