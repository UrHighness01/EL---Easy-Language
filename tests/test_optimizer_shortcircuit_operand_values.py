"""Optimizer must preserve Python's and/or operand-value semantics and
len() semantics on literal displays.

Bugs fixed:
- The constant folder folded `and`/`or` to Literal(True/False) instead of
  the operand value, e.g. `2 and 3` became True (must be 3) and `0 and 5`
  became False (must be 0), `"a" or "b"` became True (must be "a").
- `len(...)` folding counted written elements/entries of set/dict literals,
  ignoring dedup: len({1, 1, 2}) folded to 3 (must be 2) and
  len({"a": 1, "a": 2}) folded to 2 (must be 1).
"""
from __future__ import annotations

import pytest

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser
from el.optimizer import optimize_block


def _run(code, optimize):
    program = Parser(Lexer(code).lex()).parse()
    if optimize:
        program = optimize_block(program)
    interp = Interpreter()
    interp.exec(program)
    return interp.env.get('r')


def _both(code):
    return _run(code, False), _run(code, True)


@pytest.mark.parametrize('expr', [
    '2 and 3',
    '0 and 5',
    '"a" or "b"',
    '0 or ""',
    'true and 3',
    'false or 4',
    '1 and "z"',
    '"" and 5',
    'null or false',
    '2 or 3',
    '"x" and 0',
    '2 and 3 and 4',
    '"" or 0 or 5',
    '0 or 0.0',
])
def test_and_or_folding_preserves_operand_value(expr):
    plain, optimized = _both('r = ' + expr)
    assert optimized == plain, f'{expr}: optimized={optimized!r} plain={plain!r}'
    assert type(optimized) is type(plain)


@pytest.mark.parametrize('expr,expected', [
    ('len({1, 1, 2})', 2),
    ('len({"a": 1, "a": 2})', 1),
    ('len([1, 1, 1])', 3),
    ('len((1, 2))', 2),
    ('len("abc")', 3),
])
def test_len_literal_display_folding_matches_runtime(expr, expected):
    plain, optimized = _both('r = ' + expr)
    assert plain == expected
    assert optimized == expected


def test_slice_fold_with_variable_bound_respects_bound():
    code = '''
i = 2
r = "abcdef"[i:]
'''
    plain, optimized = _both(code)
    assert plain == "cdef"
    assert optimized == "cdef"


def test_slice_fold_with_spread_list():
    plain, optimized = _both('r = [*[1, 2], 3][1:]')
    assert plain == [2, 3]
    assert optimized == [2, 3]


def test_slice_fold_with_bad_bound_type_still_errors():
    code = '''
r = "abcdef"["x":2]
'''
    err = None
    try:
        _run(code, False)
    except Exception as e:
        err = e
    assert err is not None
    with pytest.raises(type(err)):
        _run(code, True)


def test_slice_fold_constant_bounds_still_work():
    plain, optimized = _both('r = "abcdef"[1:5:2]')
    assert plain == optimized == "bd"


# ── optimize_block statement reconstruction preserves statement fields ──────

def test_optimized_async_def_stays_async():
    code = """
import asyncio
async def f():
    return 5
r = asyncio.run(f())
"""
    plain, optimized = _both(code)
    assert plain == 5
    assert optimized == 5


def test_optimized_async_with_stays_async():
    code = """
import asyncio
class M:
    async def __aenter__(): return 7
    async def __aexit__(t, v, tb): return false
async def main():
    async with M() as x:
        return x
r = asyncio.run(main())
"""
    plain, optimized = _both(code)
    assert plain == 7
    assert optimized == 7


def test_optimized_for_else_keeps_else_clause():
    code = """
r = []
for i in range(3):
    r.append(i)
else:
    r.append(99)
"""
    plain, optimized = _both(code)
    assert plain == [0, 1, 2, 99]
    assert optimized == [0, 1, 2, 99]


def test_optimized_while_else_keeps_else_clause():
    code = """
i = 0
out = []
while i < 2:
    i += 1
else:
    out.append(99)
r = out
"""
    plain, optimized = _both(code)
    assert plain == [99]
    assert optimized == [99]


def test_optimized_func_decorator_preserved():
    code = """
def deco(f):
    def w(): return f() + 1
    return w
@deco
def g(): return 2
r = g()
"""
    plain, optimized = _both(code)
    assert plain == 3
    assert optimized == 3


def test_optimized_class_decorator_preserved():
    code = """
def deco(c):
    c.tag = 5
    return c
@deco
class C: pass
r = C.tag
"""
    plain, optimized = _both(code)
    assert plain == 5
    assert optimized == 5


def test_optimized_kwonly_and_posonly_params_preserved():
    code = """
def f(a, /, b, *, c=3): return a + b + c
r = f(1, 2)
"""
    plain, optimized = _both(code)
    assert plain == 6
    assert optimized == 6


def test_optimized_multiple_inheritance_preserved():
    code = """
class A:
    def f(): return "A"
class B:
    def f(): return "B"
class C(A, B): pass
r = C().f()
"""
    plain, optimized = _both(code)
    assert plain == "A"
    assert optimized == "A"


def test_optimized_except_star_handlers_preserved():
    code = """
r = null
try:
    raise ExceptionGroup("eg", [ValueError(1)])
except* ValueError:
    r = "caught"
"""
    plain, optimized = _both(code)
    assert plain == "caught"
    assert optimized == "caught"


def test_get_fold_duplicate_keys_last_wins():
    plain, optimized = _both('r = get({"a": 1, "a": 2}, "a")')
    assert plain == 2
    assert optimized == 2


def test_get_fold_non_literal_value_not_replaced_by_default():
    code = """
x = 7
r = get({"a": x}, "a", 0)
"""
    plain, optimized = _both(code)
    assert plain == 7
    assert optimized == 7


def test_range_fold_rejects_non_int_like_runtime():
    for expr in ('range(2.5)', 'range("5")'):
        errs = []
        for optimize in (False, True):
            try:
                _run('r = ' + expr, optimize)
                errs.append(None)
            except Exception as e:
                errs.append(type(e))
        assert errs[0] is not None
        assert errs[1] is not None


def test_sum_fold_respects_non_literal_start():
    code = """
s = 10
r = sum([1, 2], s)
"""
    plain, optimized = _both(code)
    assert plain == 13
    assert optimized == 13


def test_bool_fold_with_spreads():
    code = """
r = [bool([*[]]), bool([*[1]]), bool({**{}}), bool({**{"a": 1}})]
"""
    plain, optimized = _both(code)
    assert plain == [False, True, False, True]
    assert optimized == [False, True, False, True]
