"""Regression test: `del d[key]` must NOT coerce an ELInstance key
through __index__ when the target is a dict (not a sequence).

el/interpreter.py's DelStmt handling for `del obj[idx]` forced ANY
ELInstance used as the index through __index__ before deleting, even
when `obj` was a dict - this is the same bug class already fixed for
the Index read/write paths (see test suite history for
"dict-index wrongly coercing ELInstance keys"), just missed in the
`del` handler. A custom class used as a dict key that happens to also
define __index__ (e.g. a Fraction-like class, or simply one that mixes
in an int-conversion dunder for unrelated reasons) would have its
__index__ result used as the deletion key instead of the real key,
raising a bogus KeyError (or silently deleting the wrong entry).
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


def test_del_dict_item_with_index_defining_key(capsys):
    code = """
class Key:
    def __init__(v):
        self.v = v
    def __hash__():
        return hash(self.v)
    def __eq__(other):
        return isinstance(other, Key) and self.v == other.v
    def __index__():
        return 99

k = Key(5)
d = {}
d[k] = "hello"
print(d[k])
del d[k]
print(len(d))
print(k in d)
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["hello", "0", "False"]


def test_del_list_item_still_uses_index_coercion(capsys):
    # Sanity check the guard didn't break the legitimate sequence case:
    # a custom __index__-defining class used to delete a *list* element
    # must still be coerced to its int position.
    code = """
class Idx:
    def __index__():
        return 1

lst = [10, 20, 30]
del lst[Idx()]
print(lst)
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["[10, 30]"]
