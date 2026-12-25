"""Regression test: using an instance of a callable class (one whose
class defines __call__) as a decorator - a common stateful-decorator
idiom (rate limiters, registries, memoizers-as-objects) - crashed with
"Decorator must be callable, got ELInstance" even though calling that
same instance directly (`decorator(x)`) works fine, since Python's
builtin callable() doesn't know about EL's own __call__ dispatch
protocol for ELInstance objects.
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


def test_callable_instance_as_function_decorator():
    interp = run_code("""
class Counter:
    def __init__():
        self.calls = 0
    def __call__(fn):
        def wrapper(*args, **kwargs):
            self.calls += 1
            return fn(*args, **kwargs)
        return wrapper

counter = Counter()

@counter
def greet(name):
    return "hi " + name

r1 = greet("a")
r2 = greet("b")
calls = counter.calls
""")
    assert interp.env.values["r1"] == "hi a"
    assert interp.env.values["r2"] == "hi b"
    assert interp.env.values["calls"] == 2


def test_callable_instance_as_class_decorator():
    interp = run_code("""
class Registerer:
    def __init__():
        self.registered = []
    def __call__(cls_arg):
        self.registered.append(cls_arg.__name__)
        return cls_arg

reg = Registerer()

@reg
class Foo:
    pass

@reg
class Bar:
    pass

result = reg.registered
""")
    assert interp.env.values["result"] == ["Foo", "Bar"]
