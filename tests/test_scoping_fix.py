"""Tests for a critical scoping bug fix: plain assignment (no global/
nonlocal) must land in the nearest *real* scope (function/class/module
body), never climb into an outer function, class, or the global/builtins
scope just because a same-named variable already exists there.

Before this fix, Env.assign() searched the *entire* enclosing chain
looking for any existing binding to mutate -- including all the way into
the root environment where every builtin (sum, count, type, list, str,
round, format, ...) lives. A local variable in a function or class body
that happened to share a name with a builtin would silently overwrite
that builtin globally, corrupting it for the rest of the program.

if/while/for bodies are correctly still transparent (not real scopes),
matching Python: assigning inside one can update an enclosing function's
variable, and a brand-new variable created inside one lands in the
enclosing function scope (visible after the loop, persisting across
iterations) rather than being thrown away per-iteration.
"""
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str):
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp


def test_class_body_variable_is_not_silently_dropped():
    interp = run("""
class C:
    count = 0

r = C.count
""")
    assert interp.env.get('r') == 0


def test_local_variable_does_not_corrupt_builtin_of_same_name():
    interp = run("""
def f():
    sum = 0
    sum = sum + 5
    return sum

r = f()
after = sum([1, 2, 3])
""")
    assert interp.env.get('r') == 5
    assert interp.env.get('after') == 6


def test_local_variable_does_not_corrupt_another_builtin_name():
    interp = run("""
def f():
    count = 42
    return count

r = f()
after = count("hello world", "o")
""")
    assert interp.env.get('r') == 42
    assert interp.env.get('after') == 2


def test_nested_function_local_does_not_shadow_outer_function_variable():
    interp = run("""
def outer():
    x = 1
    def inner():
        x = 99
        return x
    inner()
    return x

r = outer()
""")
    assert interp.env.get('r') == 1


def test_if_block_still_mutates_enclosing_variable():
    interp = run("""
x = 1
if true:
    x = 2
r = x
""")
    assert interp.env.get('r') == 2


def test_while_body_still_mutates_enclosing_variable():
    interp = run("""
i = 0
x = 0
while i < 3:
    x = x + 1
    i = i + 1
r = x
""")
    assert interp.env.get('r') == 3


def test_for_body_accumulates_into_enclosing_variable():
    interp = run("""
total = 0
for i in range(5):
    total = total + i
r = total
""")
    assert interp.env.get('r') == 10


def test_for_body_new_variable_leaks_into_enclosing_scope():
    # Matches Python: a for-loop doesn't introduce its own scope, so a
    # brand-new variable created inside it is visible afterward, holding
    # the last iteration's value.
    interp = run("""
for i in range(3):
    newvar = i
r = newvar
""")
    assert interp.env.get('r') == 2


def test_class_method_assignment_does_not_leak_to_module_scope():
    interp = run("""
count = "module level"

class C:
    def __init__():
        count = "inside method"
        self.saved = count

c = C()
r = c.saved
after = count
""")
    assert interp.env.get('r') == "inside method"
    assert interp.env.get('after') == "module level"
