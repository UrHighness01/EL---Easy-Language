"""Regression tests: static function-local determination / UnboundLocalError.

CPython decides at compile time which names are local to a function: if a
name is bound anywhere in the body (assignment, loop target, del, import,
annotation, match capture, walrus, ...) it is local for the whole function.
Reading it before that binding executes raises UnboundLocalError rather than
silently finding an enclosing/global variable of the same name.

EL's Env is purely dynamic: reading a name walked straight up the scope chain
until the first matching binding, so `x = 10; def f(): print(x); x = 5`
printed the global 10 instead of raising UnboundLocalError. The same applied
to free variables in closures (NameError in CPython) and to `del x` of an
unbound local. Interpreter now statically records each function body's local
names and Env lookup stops with the right error before falling through.
"""
import textwrap

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    interp = Interpreter()
    toks = Lexer(textwrap.dedent(code)).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_read_before_assignment_raises_unbound_local():
    interp = run_code("""
x = 10
def f():
    caught = "none"
    try:
        y = x
    except UnboundLocalError as e:
        caught = type(e).__name__
    x = 5
    return caught
res = f()
""")
    assert interp.env.get("res") == "UnboundLocalError"


def test_unbound_local_is_also_catchable_as_nameerror():
    interp = run_code("""
x = 10
def f():
    caught = "none"
    try:
        y = x
    except NameError:
        caught = "nameerror"
    x = 5
    return caught
res = f()
""")
    assert interp.env.get("res") == "nameerror"


def test_global_shadowed_by_later_assignment_still_raises():
    interp = run_code("""
x = 10
def f():
    x = 5
    return x
# direct read before the assignment statement executes
def g():
    return x
    x = 99
caught = "none"
try:
    g()
except UnboundLocalError as e:
    caught = "ok"
res = f()
""")
    assert interp.env.get("res") == 5
    assert interp.env.get("caught") == "ok"


def test_local_determined_by_never_taken_branch():
    interp = run_code("""
x = 10
def f():
    caught = "none"
    if false:
        x = 1
    try:
        return x
    except UnboundLocalError:
        caught = "unbound"
        return caught
res = f()
""")
    assert interp.env.get("res") == "unbound"


def test_free_variable_before_enclosing_assignment_is_nameerror():
    interp = run_code("""
def outer():
    def inner():
        return v
    caught = "none"
    try:
        inner()
    except NameError as e:
        caught = type(e).__name__
    v = 1
    return caught
res = outer()
""")
    assert interp.env.get("res") == "NameError"


def test_loop_target_makes_name_local_for_whole_function():
    interp = run_code("""
gv = 50
def f():
    try:
        return gv
    except UnboundLocalError:
        pass
    for gv in range(2):
        pass
    return gv
res = f()
""")
    assert interp.env.get("res") == 1


def test_del_unbound_local_raises_unbound_local():
    interp = run_code("""
dx = 9
def f():
    try:
        del dx
    except UnboundLocalError as e:
        return type(e).__name__
res = f()
""")
    assert interp.env.get("res") == "UnboundLocalError"


def test_annotation_only_name_is_local():
    interp = run_code("""
ax = 11
def f():
    ax: int
    try:
        return ax
    except UnboundLocalError:
        return "unbound"
res = f()
""")
    assert interp.env.get("res") == "unbound"


def test_generator_function_has_local_scope():
    interp = run_code("""
gx = 1
def gen():
    try:
        y = gx
        yield "leaked"
    except UnboundLocalError:
        yield "unbound"
    gx = 2
    yield gx
g = gen()
first = next(g)
second = next(g)
""")
    assert interp.env.get("first") == "unbound"
    assert interp.env.get("second") == 2


def test_read_in_for_body_of_unbound_local_raises():
    interp = run_code("""
x = 3
def f():
    caught = "none"
    for i in range(1):
        try:
            y = x
        except UnboundLocalError:
            caught = "unbound"
    x = 4
    return caught
res = f()
""")
    assert interp.env.get("res") == "unbound"
