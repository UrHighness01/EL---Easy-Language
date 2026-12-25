from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str):
    interp = Interpreter()
    interp.current_file_name = "<test>"
    toks = Lexer(code).lex()
    prog = Parser(toks).parse()
    interp.exec(prog)
    return interp


def test_string_casing_and_checks():
    code = """
a = upper("hi")
b = lower("HI")
c = title("hello world")
d = splitlines("a\\nb\\n")
e = isdigit("123")
f = isalpha("abc")
g = isspace("   ")
"""
    interp = run(code)
    assert interp.env.get("a") == "HI"
    assert interp.env.get("b") == "hi"
    assert interp.env.get("c") == "Hello World"
    assert interp.env.get("d") == ["a", "b"]
    assert interp.env.get("e") is True
    assert interp.env.get("f") is True
    assert interp.env.get("g") is True


def test_dict_keys_values_items_and_set_ops():
    code = """
d = {"x": 1, "y": 2}
ks = keys(d)
vs = values(d)
its = items(d)
A = {1,2}
B = {2,3}
U = union(A,B)
I = intersection(A,B)
D = difference(A,B)
"""
    interp = run(code)
    ks = sorted(interp.env.get("ks"))
    vs = sorted(interp.env.get("vs"))
    its = sorted(interp.env.get("its"))
    assert ks == ["x", "y"]
    assert vs == [1, 2]
    assert its == [("x", 1), ("y", 2)]
    assert interp.env.get("U") == {1,2,3}
    assert interp.env.get("I") == {2}
    assert interp.env.get("D") == {1}


def test_filter_none_keeps_truthy_items():
    # Regression test: filter(None, iterable) raised "Value is not
    # callable" - Python's filter accepts None to keep truthy items.
    from el.interpreter import Interpreter
    from el.lexer import Lexer
    from el.parser import Parser
    code = """
class E:
    def __bool__():
        return false
class L:
    def __len__():
        return 0
r = list(filter(null, [E(), 1, L(), 2, "", "x", 0]))
"""
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    assert interp.env.get("r") == [1, 2, "x"]


def test_map_multiple_iterables():
    # Regression test: map(fn, iter1, iter2) failed - map only accepted a
    # single iterable (Python's map takes any number).
    interp = run("""
r1 = list(map(lambda a, b: a + b, [1, 2, 3], [10, 20, 30]))
r2 = list(map(lambda a, b, c: a + b + c, [1], [2], [3]))
""")
    assert interp.env.get('r1') == [11, 22, 33]
    assert interp.env.get('r2') == [6]


def test_dict_from_chainmap():
    # Regression test: dict(chainmap) raised "string index out of range" -
    # ChainMap isn't a dict subclass, so it fell through to the
    # "iterable of (k, v) pairs" path, which iterated its keys (strings)
    # and tried to unpack each one into two characters.
    from el.interpreter import Interpreter
    from el.lexer import Lexer
    from el.parser import Parser
    code = """
import collections
cm = collections.ChainMap({"a": 1}, {"b": 2})
r = dict(cm)
"""
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    assert interp.env.get('r') == {"a": 1, "b": 2}
