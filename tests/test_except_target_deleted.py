"""Regression tests: `except ... as name:` deletes its target when the clause exits.

CPython deletes the exception variable at the end of an except clause
(including on return/raise and when the body already deleted it), and the
same applies to `except*`. Accessing the name afterwards must raise
NameError at module scope and UnboundLocalError inside a function.
"""
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_except_target_deleted_at_module_scope():
    env = run("""
try:
    raise ValueError("boom")
except ValueError as e:
    msg = str(e)
caught = false
try:
    x = e
except NameError:
    caught = true
""")
    assert env["msg"] == "boom"
    assert env["caught"] is True


def test_except_target_deleted_in_function_raises_unbound_local():
    env = run("""
def f():
    try:
        raise ValueError("boom")
    except ValueError as e:
        pass
    try:
        return e
    except UnboundLocalError:
        return "unbound"
r = f()
""")
    assert env["r"] == "unbound"


def test_except_target_deleted_on_python_exception_path():
    env = run("""
try:
    x = int("not a number")
except ValueError as e:
    got = str(e)
caught = false
try:
    y = e
except NameError:
    caught = true
""")
    assert env["got"] != ""
    assert env["caught"] is True


def test_except_target_deleted_when_handler_raises():
    env = run("""
try:
    try:
        raise ValueError("v")
    except ValueError as e:
        raise RuntimeError("wrap")
except RuntimeError:
    try:
        z = e
    except NameError:
        z = "deleted"
""")
    assert env["z"] == "deleted"


def test_except_target_deleted_when_handler_returns():
    env = run("""
def f():
    try:
        raise ValueError("v")
    except ValueError as e:
        return "ok"
r = f()
""")
    assert env["r"] == "ok"


def test_except_target_del_in_body_does_not_double_delete():
    env = run("""
try:
    try:
        raise ValueError("v")
    except ValueError as e:
        del e
    ok = true
except BaseException:
    ok = false
""")
    assert env["ok"] is True


def test_except_target_not_entered_preserves_binding():
    env = run("""
e = "keep"
try:
    pass
except ValueError as e:
    pass
r = e
""")
    assert env["r"] == "keep"


def test_except_target_deletes_pre_existing_binding():
    env = run("""
e = "outer"
try:
    raise ValueError("v")
except ValueError as e:
    pass
caught = false
try:
    z = e
except NameError:
    caught = true
""")
    assert env["caught"] is True


def test_except_target_deleted_in_loop_block_scope():
    env = run("""
last = ""
for i in range(2):
    try:
        raise ValueError(str(i))
    except ValueError as e:
        last = str(e)
caught = false
try:
    z = e
except NameError:
    caught = true
""")
    assert env["last"] == "1"
    assert env["caught"] is True


def test_except_star_target_deleted():
    env = run("""
try:
    raise ExceptionGroup("g", [ValueError("v")])
except* ValueError as eg:
    pass
caught = false
try:
    z = eg
except NameError:
    caught = true
""")
    assert env["caught"] is True


def test_async_except_target_deleted():
    env = run("""
async def f():
    try:
        raise ValueError("v")
    except ValueError as e:
        pass
    try:
        return e
    except UnboundLocalError:
        return "unbound"
r = await f()
""")
    assert env["r"] == "unbound"
