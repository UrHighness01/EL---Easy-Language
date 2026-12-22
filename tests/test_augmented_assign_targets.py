"""Tests for augmented assignment (+=, -=, etc.) on attribute and index/
subscript targets.

Previously only a plain variable (`n += 1`) supported augmented
assignment at all: `x.n += 1`, `arr[i] += 1`, and `d[k] += 1` all failed
to parse outright ("Unexpected token PLUSEQ") -- a severe gap, since
`self.count += 1`-style code is extremely common in any real EL program
with classes or counters/accumulators.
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


def test_index_plus_equals():
    interp = run("x = [1, 2, 3]\nx[0] += 10\n")
    assert interp.env.get('x') == [11, 2, 3]


def test_index_minus_equals_with_variable_index():
    interp = run("x = [10, 20, 30]\ni = 1\nx[i] -= 5\n")
    assert interp.env.get('x') == [10, 15, 30]


def test_dict_key_plus_equals():
    interp = run('d = {"a": 1}\nd["a"] += 1\n')
    assert interp.env.get('d') == {"a": 2}


def test_dict_key_creates_if_missing_via_default_pattern():
    # Not auto-vivifying -- just confirm the straightforward existing-key case
    # and a separately-initialized key both work through +=.
    interp = run('d = {"a": 1, "b": 0}\nd["a"] += 1\nd["b"] += 5\n')
    assert interp.env.get('d') == {"a": 2, "b": 5}


def test_attribute_plus_equals():
    interp = run("""
class Counter:
    def __init__():
        self.n = 0

c = Counter()
c.n += 1
c.n += 1
c.n += 1
r = c.n
""")
    assert interp.env.get('r') == 3


def test_attribute_minus_equals():
    interp = run("""
class X:
    def __init__():
        self.n = 10

x = X()
x.n -= 3
r = x.n
""")
    assert interp.env.get('r') == 7


def test_attribute_star_equals():
    interp = run("""
class X:
    def __init__():
        self.n = 5

x = X()
x.n *= 4
r = x.n
""")
    assert interp.env.get('r') == 20


def test_attribute_string_concat_plus_equals():
    interp = run("""
class Logger:
    def __init__():
        self.text = ""

log = Logger()
log.text += "a"
log.text += "b"
r = log.text
""")
    assert interp.env.get('r') == "ab"


def test_nested_attribute_chain_plus_equals():
    interp = run("""
class Inner:
    def __init__():
        self.n = 1

class Outer:
    def __init__():
        self.inner = Inner()

o = Outer()
o.inner.n += 10
r = o.inner.n
""")
    assert interp.env.get('r') == 11


def test_list_of_objects_attribute_plus_equals():
    interp = run("""
class Item:
    def __init__():
        self.count = 0

items = [Item(), Item()]
items[0].count += 5
items[1].count += 9
a = items[0].count
b = items[1].count
""")
    assert interp.env.get('a') == 5
    assert interp.env.get('b') == 9
