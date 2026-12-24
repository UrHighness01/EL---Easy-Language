"""
Test suite for async context managers and asyncio utilities in EL
"""

import pytest
import asyncio as py_asyncio
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    """Helper to run EL code"""
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


class TestAsyncContextManagers:
    """Test async with statement"""

    def test_async_with_basic(self):
        """Test basic async context manager"""
        code = """
class AsyncContextManager:
    def __init__(name):
        self.name = name
        self.entered = false
        self.exited = false

    async def __aenter__():
        self.entered = true
        return self

    async def __aexit__(exc_type, exc_val, exc_tb):
        self.exited = true
        return false

async def test():
    mgr = AsyncContextManager("test")
    async with mgr as m:
        print("Inside context:", m.name)
    return [mgr.entered, mgr.exited]

result = await test()
"""
        interp = run_code(code)
        result = interp.env.get("result")
        assert result == [True, True], f"Expected [True, True], got {result}"

    def test_async_with_variable_binding(self):
        """Test async with variable binding"""
        code = """
class AsyncFile:
    def __init__(filename):
        self.filename = filename
        self.content = "Hello, async world!"

    async def __aenter__():
        return self

    async def __aexit__(exc_type, exc_val, exc_tb):
        return false

    async def read():
        return self.content

async def main():
    async with AsyncFile("test.txt") as f:
        data = await f.read()
    return data

result = await main()
"""
        interp = run_code(code)
        result = interp.env.get("result")
        assert result == "Hello, async world!", f"Expected 'Hello, async world!', got {result}"

    def test_async_with_exception_handling(self):
        """Test async with exception handling"""
        code = """
class AsyncResource:
    def __init__():
        self.cleanup_called = false

    async def __aenter__():
        return self

    async def __aexit__(exc_type, exc_val, exc_tb):
        self.cleanup_called = true
        return false  # Don't suppress exception

async def test():
    res = AsyncResource()
    try:
        async with res as r:
            raise RuntimeError("Test error")
    except RuntimeError:
        pass
    return res.cleanup_called

result = await test()
"""
        interp = run_code(code)
        result = interp.env.get("result")
        assert result == True, f"Expected True, got {result}"


class TestAsyncioUtilities:
    """Test asyncio module utilities"""

    def test_asyncio_sleep(self):
        """Test asyncio.sleep"""
        code = """
import asyncio

async def delayed(value, delay):
    await asyncio.sleep(delay)
    return value

result = await delayed(42, 0.01)
"""
        interp = run_code(code)
        result = interp.env.get("result")
        assert result == 42

    def test_asyncio_gather(self):
        """Test asyncio.gather for concurrent execution"""
        code = """
import asyncio

async def task1():
    await asyncio.sleep(0.01)
    return 1

async def task2():
    await asyncio.sleep(0.01)
    return 2

async def task3():
    await asyncio.sleep(0.01)
    return 3

async def main():
    results = await asyncio.gather(task1(), task2(), task3())
    return results

result = await main()
"""
        interp = run_code(code)
        result = interp.env.get("result")
        assert result == [1, 2, 3], f"Expected [1, 2, 3], got {result}"

    def test_await_nested_in_print_call(self):
        """Regression test: `print(await expr)` - await nested directly
        inside a function call's arguments - used to crash with "await
        expression in async context must use async execution path",
        since the Call branch of eval_expr_async delegated the whole
        call (including its arguments) to the synchronous evaluator,
        which refuses any Await node while already in an async context.
        """
        code = """
import asyncio

captured = []

def fake_print(x):
    captured.append(x)

async def get_value():
    await asyncio.sleep(0.01)
    return 99

async def main():
    fake_print(await get_value())
    return captured

result = await main()
"""
        interp = run_code(code)
        assert interp.env.get("result") == [99]

    def test_await_nested_in_call_with_queue(self):
        """Regression test: the same bug via asyncio.Queue, with two
        sequential puts/gets (an earlier, narrower attempted fix only
        handled a single occurrence)."""
        code = """
import asyncio

async def main():
    q = asyncio.Queue()
    await q.put(1)
    await q.put(2)
    results = []
    results.append(await q.get())
    results.append(await q.get())
    return results

result = await main()
"""
        interp = run_code(code)
        assert interp.env.get("result") == [1, 2]

    def test_if_condition_with_direct_await(self):
        """Regression test: `if await expr():` - no dedicated async
        handling existed for If statements at all (unlike While, which
        already evaluated its condition via eval_expr_async), so it fell
        through to the sync exec_stmt and crashed on its condition's
        unresolved await."""
        code = """
import asyncio

async def get_value():
    await asyncio.sleep(0.01)
    return 0

async def main():
    if await get_value() == 0:
        return "zero path"
    else:
        return "nonzero path"

result = await main()
"""
        interp = run_code(code)
        assert interp.env.get("result") == "zero path"

    def test_literal_collections_with_direct_await(self):
        """Regression test: a direct `await` as an element of a list/
        tuple/set/dict literal (not a comprehension) crashed the same
        way - e.g. `{"a": await f()}`."""
        code = """
import asyncio

async def get(n):
    await asyncio.sleep(0.01)
    return n

async def main():
    lst = [await get(1), 2]
    tup = (await get(3), await get(4))
    st = {await get(5), 6}
    d = {"a": await get(7), "b": 8}
    return [lst, list(tup), sorted(st), d]

result = await main()
"""
        interp = run_code(code)
        assert interp.env.get("result") == [[1, 2], [3, 4], [5, 6], {"a": 7, "b": 8}]

    def test_binary_comparison_with_direct_await(self):
        """Regression test: `await f() == 0` - a direct await as an
        operand of a non-and/or binary op - crashed the same way."""
        code = """
import asyncio

async def get_value():
    await asyncio.sleep(0.01)
    return 5

async def main():
    return await get_value() + 1 == 6

result = await main()
"""
        interp = run_code(code)
        assert interp.env.get("result") is True

    def test_match_subject_with_direct_await(self):
        """Regression test: `match await f():` - no dedicated async
        handling existed for Match statements at all, so it fell
        through to the sync exec_stmt and crashed on its subject's
        unresolved await."""
        code = """
import asyncio

async def get(n):
    await asyncio.sleep(0.01)
    return n

async def main():
    match await get(2):
        case 1:
            return "one"
        case 2:
            return "two"
        case _:
            return "other"

result = await main()
"""
        interp = run_code(code)
        assert interp.env.get("result") == "two"

    def test_assert_with_direct_await(self):
        """Regression test: `assert await f()` - no dedicated async
        handling existed for AssertStmt at all, so it fell through to
        the sync exec_stmt and crashed on its unresolved await."""
        code = """
import asyncio

async def get(v):
    await asyncio.sleep(0.01)
    return v

async def main():
    assert await get(true)
    return "ok"

result = await main()
"""
        interp = run_code(code)
        assert interp.env.get("result") == "ok"

    def test_try_except_type_matching_in_async_function(self):
        """Regression test: exec_stmt_async's TryExcept branch used to
        treat every `except` clause as an unconditional catch-all with
        no type matching whatsoever (the code literally said "simplified
        for now") - `except ValueError:` would also catch a TypeError,
        or anything else, inside an async function."""
        code = """
async def main():
    try:
        raise TypeError("wrong type")
    except ValueError:
        return "wrongly caught ValueError"
    except TypeError as e:
        return "correctly caught: " + str(e)

result = await main()
"""
        interp = run_code(code)
        assert interp.env.get("result") == "correctly caught: wrong type"

    def test_try_except_reraises_when_no_handler_matches_in_async(self):
        code = """
async def inner():
    raise TypeError("nope")

async def main():
    try:
        await inner()
        return "no exception"
    except ValueError:
        return "wrongly caught"

result = "not run"
try:
    result = await main()
except TypeError:
    result = "propagated correctly"
"""
        interp = run_code(code)
        assert interp.env.get("result") == "propagated correctly"

    def test_try_except_unwraps_el_exception_value_in_async(self):
        """Regression test: the async path never unwrapped an EL
        exception's dict down to its .value the way the sync TryExcept
        does, so `e` bound to the raw internal dict representation
        instead of the plain message."""
        code = """
async def main():
    try:
        raise RuntimeError("boom")
    except RuntimeError as e:
        return e

result = await main()
"""
        interp = run_code(code)
        assert interp.env.get("result") == "boom"

    def test_try_except_finally_runs_in_async(self):
        code = """
async def main():
    order = []
    try:
        order.append("try")
        raise ValueError("x")
    except ValueError:
        order.append("except")
    finally:
        order.append("finally")
    return order

result = await main()
"""
        interp = run_code(code)
        assert interp.env.get("result") == ["try", "except", "finally"]

    def test_destructure_assign_with_direct_await(self):
        """Regression test: `a, b = await f()` crashed - DestructureAssign
        had no dedicated async handling."""
        code = """
async def get_pair():
    return (1, 2)

async def main():
    a, b = await get_pair()
    return [a, b]

result = await main()
"""
        interp = run_code(code)
        assert interp.env.get("result") == [1, 2]

    def test_raise_with_direct_await(self):
        """Regression test: `raise await f()` crashed - RaiseStmt had no
        dedicated async handling."""
        code = """
async def make_error():
    return ValueError("boom")

async def main():
    try:
        raise await make_error()
    except ValueError as e:
        return e

result = await main()
"""
        interp = run_code(code)
        assert interp.env.get("result") == "boom"

    def test_attr_assign_with_direct_await(self):
        """Regression test: `obj.attr = await f()` crashed - AttrAssign
        had no dedicated async handling."""
        code = """
async def get(n):
    return n

class Box:
    def __init__():
        self.val = 0

async def main():
    b = Box()
    b.val = await get(42)
    return b.val

result = await main()
"""
        interp = run_code(code)
        assert interp.env.get("result") == 42

    def test_index_assign_with_direct_await(self):
        """Regression test: `d[k] = await f()` crashed - IndexAssign had
        no dedicated async handling."""
        code = """
async def get(n):
    return n

async def main():
    d = {}
    d["k"] = await get(99)
    return d

result = await main()
"""
        interp = run_code(code)
        assert interp.env.get("result") == {"k": 99}

    def test_slice_assign_with_direct_await_bounds(self):
        """Regression test: `lst[await f():await g()] = x` crashed -
        the SliceExpr bounds inside an IndexAssign weren't resolved
        either."""
        code = """
async def get(n):
    return n

async def main():
    lst = [1, 2, 3, 4, 5]
    lst[await get(1):await get(3)] = [9, 9]
    return lst

result = await main()
"""
        interp = run_code(code)
        assert interp.env.get("result") == [1, 9, 9, 4, 5]

    def test_try_except_else_exception_not_caught_by_handlers_async(self):
        """Regression test: the async TryExcept ran else_block inside the
        same try body as the handlers, so an exception raised in `else`
        was wrongly caught by the `except` clauses (Python propagates it)."""
        code = """
async def main():
    try:
        x = 1
    except ValueError:
        return "wrongly caught"
    else:
        raise ValueError("from else")

async def driver():
    try:
        await main()
        return "no exception"
    except ValueError as e:
        return "propagated: " + str(e)

result = await driver()
"""
        interp = run_code(code)
        assert interp.env.get("result") == "propagated: from else"

    def test_try_except_finally_runs_when_handler_raises_async(self):
        """Regression test: the async TryExcept skipped finally_block when
        the handler block itself raised - finally must always run."""
        code = """
async def main():
    order = []
    try:
        try:
            raise ValueError("x")
        except ValueError:
            order.append("handler")
            raise RuntimeError("from handler")
    except RuntimeError:
        order.append("outer")
    finally:
        order.append("finally")
    return order

result = await main()
"""
        interp = run_code(code)
        assert interp.env.get("result") == ["handler", "outer", "finally"]

    def test_async_for_else_runs_when_no_break(self):
        """Regression test: exec_stmt_async's async-for branch never
        executed stmt.else_body at all (unlike the sync for loop)."""
        code = """
async def agen():
    for i in range(2):
        yield i

async def a1():
    async for x in agen():
        if x == 1:
            break
    else:
        return "no break"
    return "broke"

async def a2():
    async for x in agen():
        pass
    else:
        return "completed"
    return "never"

r1 = await a1()
r2 = await a2()
"""
        interp = run_code(code)
        assert interp.env.get("r1") == "broke"
        assert interp.env.get("r2") == "completed"

    def test_while_else_in_async_function(self):
        """Regression test: exec_stmt_async's while branch never
        executed stmt.else_body at all (unlike the sync while loop)."""
        code = """
async def a1():
    i = 0
    while i < 2:
        i += 1
    else:
        return "while else ran"
    return "never"

async def a2():
    i = 0
    while i < 5:
        if i == 2:
            break
        i += 1
    else:
        return "wrongly ran"
    return "broke"

r1 = await a1()
r2 = await a2()
"""
        interp = run_code(code)
        assert interp.env.get("r1") == "while else ran"
        assert interp.env.get("r2") == "broke"

    def test_sync_with_body_with_await_in_async_function(self):
        """Regression test: a plain (non-async) `with` statement inside
        an async function fell through to the sync exec_stmt, which ran
        the body with the sync exec_block - crashing on any `await` in
        the body with "must use async execution path"."""
        code = """
import asyncio

async def get(n):
    return n

class CM:
    def __enter__():
        return self
    def __exit__(exc):
        return false

async def main():
    with CM():
        v = await get(5)
    return v

result = await main()
"""
        interp = run_code(code)
        assert interp.env.get("result") == 5

    def test_sync_with_exception_suppression_in_async_function(self):
        code = """
import asyncio

async def get(n):
    return n

class CM:
    def __enter__():
        return self
    def __exit__(exc):
        return true

async def main():
    with CM():
        raise ValueError("noted")
    return await get(7)

result = await main()
"""
        interp = run_code(code)
        assert interp.env.get("result") == 7

    def test_nested_await_in_call_arguments(self):
        """Regression test: an await nested inside a larger expression
        passed as a call argument (e.g. `print(d[await k()])`,
        `print(f"{await g()}")`, `print(x if await c() else y)`,
        `print(not await h())`) crashed - the Call branch only resolved
        a *bare* top-level Await argument, leaving nested awaits for the
        sync evaluator."""
        code = """
import asyncio

async def get(v):
    return v

async def main():
    d = {"a": 1}
    r1 = d[await get("a")]
    r2 = "yes" if await get(true) else "no"
    r3 = f"val={await get(5)}"
    r4 = not await get(false)
    r5 = -await get(3)
    return [r1, r2, r3, r4, r5]

result = await main()
"""
        interp = run_code(code)
        assert interp.env.get("result") == [1, "yes", "val=5", True, -3]

    def test_subscript_and_slice_read_with_direct_await(self):
        code = """
import asyncio

async def get(v):
    return v

async def main():
    lst = [10, 20, 30, 40]
    a = lst[await get(1)]
    b = lst[await get(1):await get(3)]
    return [a, list(b)]

result = await main()
"""
        interp = run_code(code)
        assert interp.env.get("result") == [20, [20, 30]]

    def test_star_args_with_direct_await(self):
        code = """
import asyncio

async def get(v):
    return v

def add(a, b):
    return a + b

async def main():
    r1 = add(*await get([1, 2]))
    r2 = add(**await get({"a": 3, "b": 4}))
    return [r1, r2]

result = await main()
"""
        interp = run_code(code)
        assert interp.env.get("result") == [3, 7]

    def test_chained_comparison_with_direct_await(self):
        """Regression test: `1 < await f() < 3` - ChainedComparison had
        no async handling, so it fell through to the sync evaluator."""
        code = """
import asyncio

async def get(v):
    return v

async def main():
    r1 = 1 < await get(2) < 3
    r2 = 1 < await get(5) < 3
    r3 = await get(2) == 2 == 2
    return [r1, r2, r3]

result = await main()
"""
        interp = run_code(code)
        assert interp.env.get("result") == [True, False, True]

    def test_plain_comprehension_with_await(self):
        """Regression test: a plain (non-async-for) comprehension whose
        element/condition contains `await` - `[await f(x) for x in xs]`
        - hit the sync evaluator's "must use async execution path" guard.
        Now routed through the await-aware comprehension path."""
        code = """
import asyncio

async def double(x):
    return x * 2

async def main():
    r1 = [await double(x) for x in range(3)]
    r2 = [x for x in range(4) if await double(x) > 2]
    r3 = {x: await double(x) for x in range(2)}
    r4 = {await double(x) for x in range(2)}
    r5 = [await double(x) + y for x in range(2) for y in range(2)]
    return [r1, r2, r3, sorted(r4), r5]

result = await main()
"""
        interp = run_code(code)
        assert interp.env.get("result") == [
            [0, 2, 4], [2, 3], {0: 0, 1: 2}, [0, 2], [0, 1, 2, 3]
        ]

    def test_generator_expression_with_await(self):
        """Regression test: a generator expression containing `await`
        (e.g. `list(await f(x) for x in xs)`) hit the sync evaluator's
        guard - added an await-aware genexpr branch mirroring the
        plain-comprehension fix."""
        code = """
import asyncio

async def double(x):
    return x * 2

async def main():
    r1 = list(await double(x) for x in range(3))
    r2 = sum(await double(x) for x in range(3))
    r3 = list(await double(x) for x in range(4) if await double(x) > 2)
    return [r1, r2, r3]

result = await main()
"""
        interp = run_code(code)
        assert interp.env.get("result") == [[0, 2, 4], 6, [4, 6]]

    def test_asyncio_create_task(self):
        """Test asyncio.create_task"""
        code = """
import asyncio

async def compute(x):
    await asyncio.sleep(0.01)
    return x * 2

async def main():
    task = asyncio.create_task(compute(21))
    result = await task
    return result

result = await main()
"""
        interp = run_code(code)
        result = interp.env.get("result")
        assert result == 42

    def test_asyncio_wait_for_success(self):
        """Test asyncio.wait_for with successful completion"""
        code = """
import asyncio

async def quick_task():
    await asyncio.sleep(0.01)
    return "done"

async def main():
    result = await asyncio.wait_for(quick_task(), timeout=1.0)
    return result

result = await main()
"""
        interp = run_code(code)
        result = interp.env.get("result")
        assert result == "done"

    def test_asyncio_wait_for_timeout(self):
        """Test asyncio.wait_for with timeout"""
        code = """
import asyncio

async def slow_task():
    await asyncio.sleep(10.0)
    return "done"

async def main():
    try:
        result = await asyncio.wait_for(slow_task(), timeout=0.01)
        return "completed"
    except asyncio.TimeoutError:
        return "timeout"

result = await main()
"""
        interp = run_code(code)
        result = interp.env.get("result")
        assert result == "timeout"

    def test_asyncio_multiple_concurrent_tasks(self):
        """Test multiple concurrent tasks with gather"""
        code = """
import asyncio

async def fetch_data(id):
    await asyncio.sleep(0.01)
    return f"data_{id}"

async def main():
    tasks = [fetch_data(i) for i in range(5)]
    results = await asyncio.gather(*tasks)
    return results

result = await main()
"""
        interp = run_code(code)
        result = interp.env.get("result")
        expected = [f"data_{i}" for i in range(5)]
        assert result == expected, f"Expected {expected}, got {result}"


class TestAsyncComprehensionsWithAsyncio:
    """Test async comprehensions with asyncio utilities"""

    def test_async_comp_with_sleep(self):
        """Test async comprehension with asyncio.sleep"""
        code = """
import asyncio

async def delayed_value(x):
    await asyncio.sleep(0.01)
    return x * 2

async def main():
    result = [await delayed_value(x) async for x in [1, 2, 3]]
    return result

result = await main()
"""
        interp = run_code(code)
        result = interp.env.get("result")
        assert result == [2, 4, 6]

    def test_async_comp_with_gather_in_gen(self):
        """Test async comprehension with gather inside generator"""
        code = """
import asyncio

async def process(x):
    await asyncio.sleep(0.01)
    return x * 10

async def async_gen():
    for i in range(3):
        yield await process(i)

async def main():
    result = [x async for x in async_gen()]
    return result

result = await main()
"""
        interp = run_code(code)
        result = interp.env.get("result")
        assert result == [0, 10, 20]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])


def test_await_spread_in_literals():
    """Regression test: spanned `*await f()` / `**await f()` inside
    literal collections crashed (the literal async branches only
    resolved bare await elements, not Spread entries)."""
    code = """
import asyncio

async def get(v):
    return v

def get_sync(v):
    return v

async def main():
    r1 = [*await get([1, 2]), 3]
    r2 = (*await get([1, 2]), 3)
    r3 = sorted({*await get([1, 2]), 3})
    r4 = {**await get({"a": 1}), "b": 2}
    r5 = (*get_sync([4, 5]), 6)
    return [r1, list(r2), r3, r4, list(r5)]

result = await main()
"""
    interp = run_code(code)
    assert interp.env.get("result") == [
        [1, 2, 3], [1, 2, 3], [1, 2, 3], {"a": 1, "b": 2}, [4, 5, 6]
    ]


def test_del_with_await_index_and_slice():
    """Regression test: `del d[await k()]` and slice deletion with await
    bounds crashed - the async DelStmt branch only resolved a bare
    top-level Await target, not await subexpressions inside an index/
    slice target."""
    code = """
import asyncio

async def get(v):
    return v

async def main():
    d = {"a": 1, "b": 2}
    del d[await get("a")]
    lst = [1, 2, 3, 4, 5]
    del lst[await get(1):await get(3)]
    return [d, lst]

result = await main()
"""
    interp = run_code(code)
    assert interp.env.get("result") == [{"b": 2}, [1, 4, 5]]


def test_augmented_assign_with_await_in_async():
    """Regression test: `b.x += await f()` / `d[k] += await f()` crashed
    (AttrAssign/IndexAssign only resolved bare top-level Await values),
    and the async Binary branch dropped aug_op so `lst += await f()`
    lost in-place semantics and `__iadd__` wasn't called."""
    code = """
import asyncio

async def get(v):
    return v

class Box:
    def __init__():
        self.x = 0
    def __iadd__(other):
        self.x += other
        return self

async def main():
    b = Box()
    b.x += await get(7)
    d = {"k": 10}
    d["k"] += await get(5)
    lst = [1]
    alias = lst
    lst += await get([2])
    c = Box()
    c += await get(4)
    return [b.x, d, alias, lst, lst is alias, c.x]

result = await main()
"""
    interp = run_code(code)
    assert interp.env.get("result") == [7, {"k": 15}, [1, 2], [1, 2], True, 4]


def test_raise_with_nested_await_expression():
    """Regression test: async RaiseStmt only resolved a bare top-level
    Await; `raise (await f())` / `raise ... from (await f())` with the
    await nested inside a larger expression crashed."""
    code = """
import asyncio

async def pick(v, cond):
    return v

async def main():
    try:
        raise await pick(ValueError("boom"), true)
    except ValueError as e:
        r1 = str(e)
    try:
        raise ValueError("outer") from await pick(ValueError("inner"), true)
    except ValueError as e:
        r2 = str(e)
    return [r1, r2]

result = await main()
"""
    interp = run_code(code)
    assert interp.env.get("result") == ["boom", "outer"]


def test_nested_def_default_with_await_in_async_function():
    """Regression test: `def inner(x=await f()):` inside an async
    function crashed - nested defs fell through to the sync FuncDef
    handler, which evaluated defaults with the sync evaluator."""
    code = """
import asyncio

async def f():
    return 5

async def main():
    def inner(x=await f()):
        return x
    return [inner(), inner(9)]

result = await main()
"""
    interp = run_code(code)
    assert interp.env.get("result") == [5, 9]
