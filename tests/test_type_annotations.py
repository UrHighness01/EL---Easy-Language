from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str):
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp


def test_param_annotations_parse_and_execute():
    interp = run("""
def f(x: int, y: str = "a") -> bool:
    return x > 0
r = f(5)
""")
    assert interp.env.get('r') is True


def test_function_annotations_dict():
    interp = run("""
def f(x: int, y: str = "a") -> bool:
    return x > 0
ann = f.__annotations__
has_x = "x" in ann
has_return = "return" in ann
""")
    assert interp.env.get('has_x') is True
    assert interp.env.get('has_return') is True
    assert interp.env.get('ann')['x'] is int


def test_vararg_and_kwvar_annotations_parse():
    interp = run("""
def f(*args: int, **kwargs: str) -> null:
    return len(args) + len(kwargs)
r = f(1, 2, a="x")
""")
    assert interp.env.get('r') == 3


def test_class_body_bare_annotation_is_noop():
    interp = run("""
class Point:
    x: int
    y: int
    def __init__(x, y):
        self.x = x
        self.y = y
p = Point(1, 2)
r = p.x + p.y
""")
    assert interp.env.get('r') == 3


def test_module_level_annotated_assignment():
    interp = run("""
count: int = 5
r = count + 1
""")
    assert interp.env.get('r') == 6


def test_module_level_bare_annotation_does_not_define_variable():
    code = """
caught = false
try:
    print(my_annotated_var)
except NameError:
    caught = true
my_annotated_var: int
"""
    interp = run(code)
    assert interp.env.get('caught') is True


def test_typing_module_generics_parse_and_import():
    interp = run("""
from typing import List, Optional, Dict

def g(items: List[int]) -> Optional[int]:
    if len(items) == 0:
        return null
    return items[0]

r1 = g([1, 2, 3])
r2 = g([])
d: Dict[str, int] = {}
""")
    assert interp.env.get('r1') == 1
    assert interp.env.get('r2') is None


def test_class_annotations_ordered_and_exposed():
    interp = run("""
class Point:
    x: int
    y: int = 0
ann = Point.__annotations__
has_x_attr = hasattr(Point, "x")
has_y_attr = hasattr(Point, "y")
""")
    # __annotations__ is a {name: type} dict, matching real Python
    # (previously just a bare list of names).
    assert list(interp.env.get('ann').keys()) == ['x', 'y']
    assert interp.env.get('ann')['x'] is interp.env.get('int')
    assert interp.env.get('ann')['y'] is interp.env.get('int')
    assert interp.env.get('has_x_attr') is False
    assert interp.env.get('has_y_attr') is True


def test_delattr_on_class_removes_attribute():
    interp = run("""
class Foo:
    bar = 5
delattr(Foo, "bar")
r = hasattr(Foo, "bar")
""")
    assert interp.env.get('r') is False


def test_setattr_builtin_works_on_class():
    interp = run("""
class Foo:
    pass
setattr(Foo, "bar", 5)
r = Foo.bar
r_dict = Foo.__dict__["bar"]
""")
    assert interp.env.get('r') == 5
    assert interp.env.get('r_dict') == 5


def test_for_loop_over_class_dispatches_classmethod_iter():
    interp = run("""
class Foo:
    items = [1, 2, 3]
    @classmethod
    def __iter__():
        return iter(cls.items)
r = []
for x in Foo:
    r.append(x)
""")
    assert interp.env.get('r') == [1, 2, 3]


def test_pep585_generic_alias_subscript_on_builtins():
    # Regression test: `list[int]`, `dict[str, int]` etc. (PEP 585
    # generic alias syntax, common in type annotations) crashed with
    # "'function' object is not subscriptable" - EL's builtin-type
    # callables (tagged _python_type) didn't forward [] to the real type.
    interp = run("""
r1 = str(list[int])
r2 = str(dict[str, int])
def f(x: list[int]) -> dict[str, int]:
    return {}
r3 = f([1, 2])
r4 = str(tuple[int, str])
r5 = str(set[int])
""")
    assert interp.env.get('r1') == "list[<class 'int'>]"
    assert interp.env.get('r2') == "dict[<class 'str'>, <class 'int'>]"
    assert interp.env.get('r3') == {}
    assert interp.env.get('r4') == "tuple[<class 'int'>, <class 'str'>]"
    assert interp.env.get('r5') == "set[<class 'int'>]"
