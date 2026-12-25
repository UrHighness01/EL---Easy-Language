"""Regression test: __new__(*args, **kwargs) must keep its vararg/kwvar
capture when bound as a classmethod by ELClass.__call__.

ELClass.__call__ builds a fresh bound copy of __new__ by hand (rather
than going through the usual bind_function() helper), and only copied
over _default_exprs - never vararg/kwvar/kwonly_count. So a __new__
declared to soak up arbitrary constructor args via *args/**kwargs (the
common pattern for a singleton or any class whose __new__ needs to
tolerate __init__'s own arguments, matching Python's own
object.__new__(cls, *args, **kwargs)) lost its vararg entirely and
raised "__new__() takes 0 positional argument(s) but N were given" for
any constructor call with arguments.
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


def test_new_with_vararg_tolerates_constructor_args():
    interp = run_code("""
class Foo:
    def __new__(*args, **kwargs):
        return object.__new__(cls)
    def __init__(x):
        self.x = x

f = Foo(5)
result = f.x
""")
    assert interp.env.get("result") == 5


def test_new_vararg_receives_the_actual_args():
    interp = run_code("""
class Foo:
    def __new__(*args, **kwargs):
        captured.append(args)
        return object.__new__(cls)
    def __init__(a, b):
        self.a = a
        self.b = b

captured = []
f = Foo(1, 2)
result = [f.a, f.b, captured[0]]
""")
    assert interp.env.get("result") == [1, 2, (1, 2)]


def test_singleton_pattern_with_new():
    interp = run_code("""
class Singleton:
    _instance = null
    def __new__():
        if cls._instance is null:
            cls._instance = object.__new__(cls)
        return cls._instance

a = Singleton()
b = Singleton()
result = a is b
""")
    assert interp.env.get("result") is True


def test_super_new_falls_through_to_object(capsys):
    """super().__new__(cls) - the common idiom alongside
    object.__new__(cls) above - previously raised "Missing required
    argument 'cls' for __new__", since super()'s fallback for a name
    not found anywhere else in the MRO only covered __init__, never
    __new__ (object's other implicit no-op/no-arg-allocation method).
    """
    interp = run_code("""
class Foo:
    def __new__():
        return super().__new__(cls)
    def __init__():
        pass

f = Foo()
result = type(f).__name__
""")
    assert interp.env.get("result") == "Foo"


def test_singleton_pattern_with_super_new():
    interp = run_code("""
class Singleton:
    _instance = null
    def __new__():
        if cls._instance is null:
            cls._instance = super().__new__(cls)
        return cls._instance

a = Singleton()
b = Singleton()
result = a is b
""")
    assert interp.env.get("result") is True


def test_new_returning_unrelated_instance_skips_init(monkeypatch=None):
    # Regression test: when __new__ returns an instance that is NOT of
    # the class being constructed (e.g. a factory delegating to a
    # completely different class), Python skips calling the
    # constructed class's __init__ entirely - it only runs if __new__
    # returned an instance of that class (or a subclass). EL used to
    # call it unconditionally on any ELInstance, re-running the wrong
    # __init__ with the original (possibly mismatched) constructor args.
    from el.interpreter import Interpreter
    from el.lexer import Lexer
    from el.parser import Parser
    code = """
log = []
class Other:
    def __init__():
        log.append("Other.__init__")

class Factory:
    def __new__(x):
        return Other()
    def __init__(x):
        log.append("Factory.__init__")

f = Factory(5)
r_type = type(f).__name__
"""
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    assert interp.env.get('log') == ["Other.__init__"]
    assert interp.env.get('r_type') == "Other"


def test_new_kwvar_receives_keyword_arguments():
    # Regression test: __new__'s kwarg forwarding was missing the
    # **kwargs capture logic __init__ already has - a keyword argument
    # only captured by a kwvar (no fixed named params at all, e.g.
    # `def __new__(*args, **kwargs):`) was silently dropped instead of
    # reaching __new__'s own kwargs.
    interp = run_code("""
class Foo:
    def __new__(*args, **kwargs):
        captured.append(kwargs)
        return object.__new__(cls)
    def __init__(**kwargs):
        pass

captured = []
f = Foo(a=1, b=2)
result = captured[0]
""")
    assert interp.env.get("result") == {"a": 1, "b": 2}
