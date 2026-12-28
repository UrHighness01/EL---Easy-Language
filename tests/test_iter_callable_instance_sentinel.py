"""Regression test: two-argument ``iter(callable, sentinel)`` previously
failed when the callable was an EL class instance defining ``__call__``.

ELInstance has no native Python ``__call__``, so Python's own
``callable(instance)`` is False; ``iter()`` skipped wrapping the EL
object and passed the raw instance to Python's ``iter(v, w)``, which
raised TypeError ("v must be callable"). The instance's ``__call__``
now gets wrapped into a native callable like other EL callables.
"""

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_iter_two_arg_with_callable_instance():
    env = run("""
class Counter:
    def __init__():
        self.n = 0
    def __call__():
        self.n = self.n + 1
        return self.n

c = Counter()
it = iter(c, 3)
first = next(it)
second = next(it)
done = false
try:
    next(it)
except StopIteration:
    done = true
is_callable = callable(c)
""")
    assert env["first"] == 1
    assert env["second"] == 2
    assert env["done"] is True
    assert env["is_callable"] is True


def test_iter_two_arg_callable_instance_with_next_default():
    env = run("""
class Counter:
    def __init__():
        self.n = 0
    def __call__():
        self.n = self.n + 1
        return self.n

c = Counter()
it = iter(c, 2)
a = next(it)
b = next(it, "done")
""")
    assert env["a"] == 1
    assert env["b"] == "done"


def test_iter_two_arg_non_callable_instance_raises_type_error():
    env = run("""
class Plain:
    x = 1

caught = false
try:
    it = iter(Plain(), 5)
except TypeError:
    caught = true
""")
    assert env["caught"] is True


def test_iter_two_arg_plain_function_still_works():
    env = run("""
n = [0]
def bump():
    n[0] = n[0] + 1
    return n[0]

it = iter(bump, 3)
a = next(it)
b = next(it)
done = false
try:
    next(it)
except StopIteration:
    done = true
""")
    assert env["a"] == 1
    assert env["b"] == 2
    assert env["done"] is True
