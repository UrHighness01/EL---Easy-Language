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


def test_bound_methods_preserve_docstring():
    # Regression test: binding an EL method (instance method, classmethod,
    # async method, generator method) built a fresh Function copy that
    # copied _default_exprs/vararg/kwvar/kwonly_count but not __doc__, so
    # `instance.method.__doc__` fell through to Function's own dataclass
    # signature string instead of the method's docstring.
    interp = run_code('''
class Foo:
    """Class doc"""
    def m():
        """Instance method doc"""
        return 1
    @classmethod
    def cm(cls):
        """Classmethod doc"""
        return 2
    @staticmethod
    def sm():
        """Staticmethod doc"""
        return 3
    async def am():
        """Async method doc"""
        return 4
    def g():
        """Generator method doc"""
        yield 5

f = Foo()
r_method = f.m.__doc__
r_cm_cls = Foo.cm.__doc__
r_cm_inst = f.cm.__doc__
r_sm = Foo.sm.__doc__
r_am = f.am.__doc__
r_gen = f.g.__doc__
''')
    assert interp.env.get("r_method") == "Instance method doc"
    assert interp.env.get("r_cm_cls") == "Classmethod doc"
    assert interp.env.get("r_cm_inst") == "Classmethod doc"
    assert interp.env.get("r_sm") == "Staticmethod doc"
    assert interp.env.get("r_am") == "Async method doc"
    assert interp.env.get("r_gen") == "Generator method doc"


def test_inspect_getdoc_on_el_classes_instances_and_methods():
    # Regression test: inspect.getdoc() delegated straight to Python's
    # inspect.getdoc(), which read the EL wrapper classes' own
    # dataclass-generated __doc__ strings ("ELClass(...)"/"ELInstance(...)")
    # for EL classes/instances/bound methods instead of the user's
    # docstring, and saw an ELInstance as a plain dict of fields (so
    # instance doc lookup returned dict's documentation).
    interp = run_code('''
import inspect
import math

class Base:
    """Base docs"""
    def m():
        """Method docs"""
        return 1
    def __init__():
        pass

class Child(Base):
    pass

class Bare:
    pass

b = Base()
r_class = inspect.getdoc(Base)
r_inst = inspect.getdoc(b)
r_child = inspect.getdoc(Child)
r_method = inspect.getdoc(b.m)
r_unbound = inspect.getdoc(Base.m)
r_bare = inspect.getdoc(Bare)
r_py = inspect.getdoc(math.sqrt)
r_builtin = inspect.getdoc(len)
''')
    assert interp.env.get("r_class") == "Base docs"
    assert interp.env.get("r_inst") == "Base docs"
    assert interp.env.get("r_child") == "Base docs"
    assert interp.env.get("r_method") == "Method docs"
    assert interp.env.get("r_unbound") == "Method docs"
    assert interp.env.get("r_bare") is None
    # math.sqrt may be the pure-EL sqrt (math.el) or the Python wrapper,
    # depending on EL_PURE_STDLIB - only check that the FFI wrapper did not
    # leak PythonFunction's own class docstring ("Wrapper for Python
    # functions") and instead returned the wrapped function's docs.
    r_py = interp.env.get("r_py")
    assert isinstance(r_py, str) and r_py
    assert "python functions" not in r_py.lower()
    assert interp.env.get("r_builtin") is None
