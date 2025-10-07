"""
Tests for async/await functionality including nested awaits, gather(), async for/with
"""
import textwrap
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_async(src: str):
    """Helper to run async code"""
    interp = Interpreter()
    toks = Lexer(src).lex()
    program = Parser(toks).parse()
    interp.exec(program)


def test_simple_async_function():
    """Test basic async function definition and execution"""
    code = textwrap.dedent("""
    async def greet(name):
        return "Hello " + name

    result = await greet("Alice")
    assert result == "Hello Alice"
    """)
    run_async(code)


def test_nested_await_calls():
    """Test nested async calls - the critical bug we fixed"""
    code = textwrap.dedent("""
    async def fetch_data(id):
        return "Data-" + str(id)

    async def main():
        data1 = await fetch_data(1)
        data2 = await fetch_data(2)
        data3 = await fetch_data(3)
        return [data1, data2, data3]

    result = await main()
    assert result == ["Data-1", "Data-2", "Data-3"]
    """)
    run_async(code)


def test_async_function_returns_coroutine():
    """Test that calling async function without await returns a coroutine"""
    code = textwrap.dedent("""
    async def get_value():
        return 42

    coro = get_value()
    # Coroutine should be awaitable
    result = await coro
    assert result == 42
    """)
    run_async(code)


def test_gather_multiple_coroutines():
    """Test gather() builtin for concurrent execution"""
    code = textwrap.dedent("""
    async def fetch_data(id):
        return "Data-" + str(id)

    async def test():
        coro1 = fetch_data(1)
        coro2 = fetch_data(2)
        coro3 = fetch_data(3)
        results = await gather(coro1, coro2, coro3)
        return results

    result = await test()
    assert result == ["Data-1", "Data-2", "Data-3"]
    """)
    run_async(code)


def test_gather_single_coroutine():
    """Test gather() with a single coroutine"""
    code = textwrap.dedent("""
    async def get_value():
        return 42

    result = await gather(get_value())
    assert result == [42]
    """)
    run_async(code)


def test_gather_empty():
    """Test gather() with no coroutines"""
    code = textwrap.dedent("""
    result = await gather()
    assert result == []
    """)
    run_async(code)


def test_async_with_assignment():
    """Test async functions with local variable assignments"""
    code = textwrap.dedent("""
    async def compute():
        x = 10
        y = 20
        z = x + y
        return z

    result = await compute()
    assert result == 30
    """)
    run_async(code)


def test_async_with_if_statement():
    """Test async functions with conditional logic"""
    code = textwrap.dedent("""
    async def check_value(n):
        if n > 0:
            return "positive"
        elif n < 0:
            return "negative"
        else:
            return "zero"

    result1 = await check_value(5)
    result2 = await check_value(-3)
    result3 = await check_value(0)

    assert result1 == "positive"
    assert result2 == "negative"
    assert result3 == "zero"
    """)
    run_async(code)


def test_async_with_while_loop():
    """Test async functions with while loops"""
    code = textwrap.dedent("""
    async def count_down(n):
        result = []
        while n > 0:
            result = result + [n]
            n = n - 1
        return result

    result = await count_down(5)
    assert result == [5, 4, 3, 2, 1]
    """)
    run_async(code)
def test_async_with_for_loop():
    """Test async functions with for loops"""
    code = textwrap.dedent("""
    async def process_list(items):
        result = []
        for item in items:
            result = result + [item * 2]
        return result

    result = await process_list([1, 2, 3])
    assert result == [2, 4, 6]
    """)
    run_async(code)
def test_multiple_top_level_awaits():
    """Test multiple top-level await expressions"""
    code = textwrap.dedent("""
    async def get_value(n):
        return n * 2

    result1 = await get_value(5)
    result2 = await get_value(10)
    result3 = await get_value(15)

    assert result1 == 10
    assert result2 == 20
    assert result3 == 30
    """)
    run_async(code)


def test_async_with_nested_function_calls():
    """Test async functions calling other async functions"""
    code = textwrap.dedent("""
    async def add(a, b):
        return a + b

    async def multiply(a, b):
        return a * b

    async def compute():
        sum_result = await add(5, 3)
        product_result = await multiply(sum_result, 2)
        return product_result

    result = await compute()
    assert result == 16
    """)
    run_async(code)


def test_async_with_exception_handling():
    """Test async functions with try/except"""
    code = textwrap.dedent("""
    async def safe_divide(a, b):
        try:
            result = a / b
            return result
        except:
            return "error"

    result1 = await safe_divide(10, 2)
    result2 = await safe_divide(10, 0)

    assert result1 == 5.0
    assert result2 == "error"
    """)
    run_async(code)
def test_async_return_none():
    """Test async function that returns null"""
    code = textwrap.dedent("""
    async def no_return():
        x = 1 + 1

    result = await no_return()
    assert result == null
    """)
    run_async(code)
def test_async_return_early():
    """Test async function with early return"""
    code = textwrap.dedent("""
    async def early_return(flag):
        if flag:
            return "early"
        x = 1 + 1
        return "late"

    result1 = await early_return(true)
    result2 = await early_return(false)

    assert result1 == "early"
    assert result2 == "late"
    """)
    run_async(code)
def test_gather_with_different_types():
    """Test gather() with coroutines returning different types"""
    code = textwrap.dedent("""
    async def get_number():
        return 42

    async def get_string():
        return "hello"

    async def get_list():
        return [1, 2, 3]

    results = await gather(get_number(), get_string(), get_list())
    assert results == [42, "hello", [1, 2, 3]]
    """)
    run_async(code)


def test_nested_gather():
    """Test gather() called from within an async function"""
    code = textwrap.dedent("""
    async def fetch(id):
        return id * 10

    async def fetch_all():
        results = await gather(fetch(1), fetch(2), fetch(3))
        return results

    final = await fetch_all()
    assert final == [10, 20, 30]
    """)
    run_async(code)


def test_await_non_coroutine_fails():
    """Test that awaiting a non-coroutine raises an error"""
    code = textwrap.dedent("""
    async def test_await_bad():
        try:
            result = await 42
            return false
        except:
            return true

    result = await test_await_bad()
    assert result == true
    """)
    run_async(code)


def test_async_with_list_comprehension():
    """Test async function with list comprehension"""
    code = textwrap.dedent("""
    async def process():
        numbers = [1, 2, 3, 4, 5]
        doubled = [x * 2 for x in numbers]
        return doubled

    result = await process()
    assert result == [2, 4, 6, 8, 10]
    """)
    run_async(code)


def test_async_with_dict():
    """Test async function with dictionary operations"""
    code = textwrap.dedent("""
    async def get_user_data():
        data = {"name": "Alice", "age": 30}
        return data

    result = await get_user_data()
    assert result["name"] == "Alice"
    assert result["age"] == 30
    """)
    run_async(code)
def test_async_closure():
    """Test async function with closure over outer variables"""
    code = textwrap.dedent("""
    x = 10

    async def add_to_outer(n):
        return x + n

    result = await add_to_outer(5)
    assert result == 15
    """)
    run_async(code)
