"""Tests for multiple context managers in a single 'with' statement.

Python allows: with C() as a, C() as b:
EL's parser only ever supported a single manager per `with`, so this
raised "Expected ':'" right after the first manager's `as a`.

Fixed by desugaring multiple managers into nested With AST nodes at
parse time (no AST/interpreter/optimizer changes needed) -- each
manager's __exit__ still runs in the correct reverse order, same as if
they'd been written as hand-nested `with` statements.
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


def test_multi_with():
    interp = run("""
class C:
    def __enter__():
        return 42
    def __exit__(exc):
        return null

results = []
with C() as a, C() as b:
    results.append(a)
    results.append(b)
""")
    assert interp.env.get('results') == [42, 42]


def test_multi_with_exit_called_in_reverse_order():
    interp = run("""
class C:
    def __init__(name):
        self.name = name
    def __enter__():
        return self.name
    def __exit__(exc):
        exited.append(self.name)
        return null

exited = []
with C('a') as x, C('b') as y:
    results = [x, y]
""")
    assert interp.env.get('results') == ['a', 'b']
    # b entered last, so its __exit__ must run first on the way out.
    assert interp.env.get('exited') == ['b', 'a']


def test_triple_with():
    interp = run("""
class C:
    def __init__(name):
        self.name = name
    def __enter__():
        return self.name
    def __exit__(exc):
        return null

with C('a') as x, C('b') as y, C('c') as z:
    results = [x, y, z]
""")
    assert interp.env.get('results') == ['a', 'b', 'c']


def test_multi_with_only_last_has_as():
    interp = run("""
class C:
    def __init__(name):
        self.name = name
        self.entered = []
    def __enter__():
        entered.append(self.name)
        return self.name
    def __exit__(exc):
        return null

entered = []
with C('a'), C('b') as y:
    results = y
""")
    assert interp.env.get('results') == 'b'
    assert interp.env.get('entered') == ['a', 'b']
