"""Regression test: a function/class's leading bare string-literal
statement (its docstring) was never extracted anywhere, so `.__doc__`
fell through to whatever unrelated attribute Python's own attribute
lookup happened to find (e.g. Function's dataclass-generated class-level
__doc__, a constructor-signature string like "Function(name: 'str',
params: 'List[str]', ...)" having nothing to do with the real docstring),
and a class's own __doc__ raised "Attribute '__doc__' not found".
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


def test_function_docstring():
    interp = run_code('''
def add(a, b):
    """Add two numbers"""
    return a + b

result = add.__doc__
''')
    assert interp.env.get("result") == "Add two numbers"


def test_class_and_method_docstring():
    interp = run_code('''
class Foo:
    """Class docstring"""
    def method():
        """Method docstring"""
        pass

r_class = Foo.__doc__
r_method = Foo.method.__doc__
''')
    assert interp.env.get("r_class") == "Class docstring"
    assert interp.env.get("r_method") == "Method docstring"


def test_no_docstring_is_null():
    interp = run_code('''
def no_doc():
    return 1

class NoDoc:
    def m():
        return 1

r_fn = no_doc.__doc__
r_cls = NoDoc.__doc__
''')
    assert interp.env.get("r_fn") is None
    assert interp.env.get("r_cls") is None


def test_stray_string_mid_body_is_not_mistaken_for_docstring():
    interp = run_code('''
def f():
    x = 1
    "not a docstring"
    return x

r_doc = f.__doc__
r_call = f()
''')
    assert interp.env.get("r_doc") is None
    assert interp.env.get("r_call") == 1


def test_lambda_doc_is_null_not_dataclass_garbage():
    """A lambda's body is always a single expression, so it can never
    have a docstring, but .__doc__ on one previously fell through to
    the same Function dataclass-generated class-level __doc__ garbage
    (a constructor-signature string) that def/class had before this
    cycle's fix.
    """
    interp = run_code('''
l = lambda x: x * 2
r_doc = l.__doc__
r_call = l(5)
''')
    assert interp.env.get("r_doc") is None
    assert interp.env.get("r_call") == 10


def test_functools_wraps_preserves_docstring():
    interp = run_code('''
import functools

def log(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        return func(*args, **kwargs)
    return wrapper

@log
def add(a, b):
    """Add two numbers"""
    return a + b

result = add.__doc__
''')
    assert interp.env.get("result") == "Add two numbers"


def test_functools_wraps_preserves_name():
    # Regression test: functools.wraps copied __doc__ correctly but
    # silently failed to copy __name__ - Function had no real Python
    # __name__ attribute, so Python's own update_wrapper's
    # getattr(wrapped, "__name__") raised AttributeError internally
    # (swallowed by update_wrapper), leaving the wrapper's __name__ as
    # "wrapper" forever.
    interp = run_code('''
import functools

def log(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        return func(*args, **kwargs)
    return wrapper

@log
def add(a, b):
    return a + b

result = add.__name__
''')
    assert interp.env.get("result") == "add"
