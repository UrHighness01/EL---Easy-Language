from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str) -> Interpreter:
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp


def test_match_literal_and_wildcard():
    code = """
match 2:
    case 1:
        x = 'one'
    case 2:
        x = 'two'
    case _:
        x = 'other'
"""
    interp = run(code)
    assert interp.env.get('x') == 'two'


def test_match_tuple_and_guard():
    code = """
match (1, 2):
    case (a, b) if a < b:
        s = a + b
"""
    interp = run(code)
    assert interp.env.get('s') == 3


def test_match_dict_pattern():
    code = """
d = {"k": 10, "z": 0}
match d:
    case {"k": v}:
        r = v
"""
    interp = run(code)
    assert interp.env.get('r') == 10


def test_class_pattern_single_keyword_field():
    # Regression: the parser only recognized `name: pattern` for class
    # pattern keyword fields, but Python's actual match syntax uses
    # `name=pattern` (e.g. `case Point(x=1):`) - `:` isn't valid there at
    # all, so every class pattern with a keyword field failed to parse.
    code = """
class Point:
    def __init__(x, y):
        self.x = x
        self.y = y

p = Point(1, 2)
match p:
    case Point(x=1):
        r = "matched"
    case _:
        r = "no match"
"""
    interp = run(code)
    assert interp.env.get('r') == 'matched'


def test_class_pattern_multiple_keyword_fields_and_binding():
    code = """
class Point:
    def __init__(x, y):
        self.x = x
        self.y = y

def describe(p):
    match p:
        case Point(x=0, y=0):
            return "origin"
        case Point(x=0, y=y):
            return "on y-axis at " + str(y)
        case Point(x=x, y=0):
            return "on x-axis at " + str(x)
        case Point(x=x, y=y) if x == y:
            return "on diagonal"
        case Point():
            return "somewhere"

r0 = describe(Point(0, 0))
r1 = describe(Point(0, 5))
r2 = describe(Point(5, 0))
r3 = describe(Point(3, 3))
r4 = describe(Point(1, 2))
"""
    interp = run(code)
    assert interp.env.get('r0') == 'origin'
    assert interp.env.get('r1') == 'on y-axis at 5'
    assert interp.env.get('r2') == 'on x-axis at 5'
    assert interp.env.get('r3') == 'on diagonal'
    assert interp.env.get('r4') == 'somewhere'


def test_class_pattern_positional_literal_subpatterns():
    code = """
class Vec3:
    def __init__(x, y, z):
        self.x = x
        self.y = y
        self.z = z

def describe(v):
    match v:
        case Vec3(0, 0, 0):
            return "zero"
        case Vec3(x, 0, 0):
            return "x-axis:" + str(x)
        case _:
            return "other"

r0 = describe(Vec3(0, 0, 0))
r1 = describe(Vec3(5, 0, 0))
r2 = describe(Vec3(1, 2, 3))
"""
    interp = run(code)
    assert interp.env.get('r0') == 'zero'
    assert interp.env.get('r1') == 'x-axis:5'
    assert interp.env.get('r2') == 'other'


def test_class_pattern_uses_match_args_for_positional_binding():
    # Regression: positional class-pattern binding only ever tried the
    # hardcoded names x/y/z/arg{idx}, completely ignoring a class's own
    # __match_args__ (Python's actual mechanism for this mapping) - so
    # `case Point(a, b):` silently failed to match any class whose
    # attributes weren't literally named x/y/z.
    code = """
class Point:
    __match_args__ = ("lat", "lon")
    def __init__(lat, lon):
        self.lat = lat
        self.lon = lon

match Point(10, 20):
    case Point(a, b):
        result = [a, b]
    case _:
        result = "no match"
"""
    interp = run(code)
    assert interp.env.get('result') == [10, 20]


def test_dotted_value_pattern():
    # Regression: `case Status.PENDING:` (a dotted-name "value pattern")
    # failed to parse at all - only bare names/class-call patterns were
    # supported, with no way to match against a class constant by value.
    code = """
class Status:
    PENDING = 1
    ACTIVE = 2

def check(s):
    match s:
        case Status.PENDING:
            return "pending"
        case Status.ACTIVE | 99:
            return "active-or-99"
        case _:
            return "unknown"

r0 = check(1)
r1 = check(2)
r2 = check(99)
r3 = check(5)
"""
    interp = run(code)
    assert interp.env.get('r0') == 'pending'
    assert interp.env.get('r1') == 'active-or-99'
    assert interp.env.get('r2') == 'active-or-99'
    assert interp.env.get('r3') == 'unknown'


def test_as_pattern_binds_whole_value():
    code = """
match 5:
    case int() as n if n > 0:
        result = n
    case _:
        result = "other"
"""
    interp = run(code)
    assert interp.env.get('result') == 5


def test_builtin_type_class_pattern():
    code = """
def classify(v):
    match v:
        case int():
            return "int"
        case str():
            return "str"
        case list():
            return "list"
        case _:
            return "other"

r0 = classify(5)
r1 = classify("hi")
r2 = classify([1, 2])
r3 = classify(3.14)
"""
    interp = run(code)
    assert interp.env.get('r0') == 'int'
    assert interp.env.get('r1') == 'str'
    assert interp.env.get('r2') == 'list'
    assert interp.env.get('r3') == 'other'


def test_mapping_pattern_double_star_rest():
    # Regression test: `case {"a": 1, **rest}:` was a parse error
    # ("Unexpected token POW") - PEP 634's mapping-pattern catch-all
    # wasn't implemented.
    code = """
def f(d):
    match d:
        case {"a": 1, **rest}:
            return rest
        case _:
            return "no match"

r1 = f({"a": 1, "b": 2, "c": 3})
r2 = f({"a": 9})

def g(d):
    match d:
        case {**all}:
            return all
    return null

r3 = g({"x": 1})
"""
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    assert interp.env.get("r1") == {"b": 2, "c": 3}
    assert interp.env.get("r2") == "no match"
    assert interp.env.get("r3") == {"x": 1}


def test_mapping_pattern_non_string_and_value_keys():
    # Regression test: mapping pattern keys were limited to string
    # literals ("Dict pattern keys must be string literals"); Python
    # allows any literal and dotted value patterns.
    code = """
class K:
    A = "keyA"

def f(d):
    match d:
        case {1: v}:
            return v
        case _:
            return "no"

def g(d):
    match d:
        case {K.A: v}:
            return v
        case _:
            return "no g"

r1 = f({1: "a"})
r2 = f({2: "b"})
r3 = g({"keyA": 42})
r4 = g({"keyA": 1, "extra": 2})
"""
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    assert interp.env.get("r1") == "a"
    assert interp.env.get("r2") == "no"
    assert interp.env.get("r3") == 42
    assert interp.env.get("r4") == 1


def test_parenthesized_grouping_pattern():
    # Regression test: `case (1 | 2):` was parsed as a 1-element
    # sequence pattern (requiring a list/tuple value), so it never
    # matched scalars - parentheses around a pattern are grouping.
    code = """
def f(v):
    match v:
        case (1 | 2):
            return "grouped"
        case _:
            return "other"

r1 = f(2)
r2 = f(3)

def g(v):
    match v:
        case (1 | 2) as x if x > 1:
            return x
        case _:
            return "no"
r3 = g(2)
r4 = g(1)
"""
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    assert interp.env.get("r1") == "grouped"
    assert interp.env.get("r2") == "other"
    assert interp.env.get("r3") == 2
    assert interp.env.get("r4") == "no"


def test_tuple_pattern_trailing_comma():
    # Regression test: `case (1,):` failed to parse ("Invalid pattern")
    # because a trailing comma made the parser try to parse ')' as
    # another element.
    code = """
def f(v):
    match v:
        case (1,):
            return "one-tuple"
        case _:
            return "other"

r1 = f((1,))
r2 = f(1)
"""
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    assert interp.env.get("r1") == "one-tuple"
    assert interp.env.get("r2") == "other"


def test_negative_number_literal_pattern():
    # Regression test: `case -1:` was a parse error ("Invalid pattern") -
    # signed number literal patterns weren't accepted.
    code = """
def f(v):
    match v:
        case -1:
            return "neg one"
        case true:
            return "yes"
        case null:
            return "none"
        case _:
            return "other"

r1 = f(-1)
r2 = f(1)
r3 = f(true)
r4 = f(null)
"""
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    assert interp.env.get("r1") == "neg one"
    assert interp.env.get("r2") == "other"
    assert interp.env.get("r3") == "yes"
    assert interp.env.get("r4") == "none"


def test_bool_and_none_literal_patterns_use_identity():
    # Regression test: `case true:` matched 1 because literal patterns
    # compared with `==` (and True == 1) - PEP 634 specifies identity
    # comparison for True/False/None literal patterns.
    code = """
def f(v):
    match v:
        case true:
            return "true"
        case _:
            return "other"

def g(v):
    match v:
        case 1:
            return "one"
        case _:
            return "other"

r1 = f(1)
r2 = f(true)
r3 = g(true)
r4 = g(1)
"""
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    assert interp.env.get("r1") == "other"
    assert interp.env.get("r2") == "true"
    assert interp.env.get("r3") == "one"
    assert interp.env.get("r4") == "one"
