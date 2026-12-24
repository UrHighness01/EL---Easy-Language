"""Tests for asyncio.Queue/Lock/Event (el/stdlib/asyncio.py).

Regression coverage: these were entirely missing from the module
(only gather/wait/sleep/create_task/run/wait_for/event-loop helpers
existed) - 'asyncio.Queue()' always failed with "Attribute 'Queue' not
found".
"""
from __future__ import annotations
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_queue_put_and_get():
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


def test_lock_mutual_exclusion():
    code = """
import asyncio

async def main():
    lock = asyncio.Lock()
    order = []
    async def worker(n):
        async with lock:
            order.append(("start", n))
            await asyncio.sleep(0.01)
            order.append(("end", n))
    await asyncio.gather(worker(1), worker(2))
    return order

result = await main()
"""
    interp = run_code(code)
    result = interp.env.get("result")
    # Each worker's start/end must be adjacent - the lock must not let
    # worker 2 start before worker 1 finishes (or vice versa).
    assert result[0][0] == "start"
    assert result[1] == ("end", result[0][1])


def test_event_set_and_wait():
    code = """
import asyncio

async def main():
    event = asyncio.Event()
    results = []
    async def waiter():
        await event.wait()
        results.append("woke")
    async def setter():
        results.append("about to set")
        event.set()
    await asyncio.gather(waiter(), setter())
    return results

result = await main()
"""
    interp = run_code(code)
    assert "woke" in interp.env.get("result")
