"""Regression test: a bare `super()` call inside an inherited __new__
re-invoked the same __new__ a second time, duplicating side effects
(e.g. a tracked-instances list getting every instance appended twice).

Root cause: ELClass.__call__ bound __new__'s '_bound_class' (which
super() uses to resume the MRO search just past the class that
*defines* the method) to `self` - the class being *constructed* - not
to the class that actually defines __new__. When __new__ is inherited
(defined on a base, not the constructed class itself), those two
differ: `super()`'s MRO search resumed right after the constructed
class, landing back on the very class that defines __new__ and
calling it again instead of skipping past it (matching __init__'s own,
already-correct origin tracking).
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


def test_inherited_new_with_super_call_runs_exactly_once():
    interp = run_code("""
class Tracked:
    instances = []
    def __new__(*args, **kwargs):
        inst = super().__new__(cls)
        cls.instances.append(inst)
        return inst

class Sub(Tracked):
    def __init__(name):
        self.name = name

Sub("a")
Sub("b")

names = [t.name for t in Tracked.instances]
""")
    assert interp.env.values["names"] == ["a", "b"]


def test_new_call_count_via_side_effect():
    interp = run_code("""
calls = [0]

class Base:
    def __new__(*args, **kwargs):
        calls[0] += 1
        return super().__new__(cls)

class Sub(Base):
    def __init__(x):
        self.x = x

Sub(1)
""")
    assert interp.env.values["calls"] == [1]
