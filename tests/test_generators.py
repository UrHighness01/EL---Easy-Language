"""Test synchronous generators (yield in regular def)"""
import pytest
import textwrap
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(src: str):
    """Helper to run code"""
    interp = Interpreter()
    toks = Lexer(src).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_simple_generator():
    """Test basic generator with yield"""
    code = textwrap.dedent("""
def count_up(n):
    i = 0
    while i < n:
        yield i
        i = i + 1

results = []
for num in count_up(3):
    results.append(num)
""")
    interp = run_code(code)
    result = interp.env.get("results")
    assert result == [0, 1, 2]


def test_generator_with_values():
    """Test generator yielding different values"""
    code = textwrap.dedent("""
def yield_values():
    yield 10
    yield 20
    yield 30

vals = []
for v in yield_values():
    vals.append(v)
""")
    interp = run_code(code)
    result = interp.env.get("vals")
    assert result == [10, 20, 30]


def test_generator_empty():
    """Test generator that yields nothing"""
    code = textwrap.dedent("""
def empty_gen():
    if false:
        yield 1

items = []
for item in empty_gen():
    items.append(item)
""")
    interp = run_code(code)
    result = interp.env.get("items")
    assert result == []


def test_generator_early_return():
    """Test generator with early return"""
    code = textwrap.dedent("""
def gen_with_return():
    yield 1
    yield 2
    return
    yield 3  # Never reached

items = []
for item in gen_with_return():
    items.append(item)
""")
    interp = run_code(code)
    result = interp.env.get("items")
    assert result == [1, 2]


def test_generator_with_list():
    """Test converting generator to list with list() builtin"""
    code = textwrap.dedent("""
def gen_nums():
    yield 1
    yield 2
    yield 3

result = list(gen_nums())
""")
    interp = run_code(code)
    result = interp.env.get("result")
    assert result == [1, 2, 3]


def test_generator_fibonacci():
    """Test Fibonacci generator"""
    code = textwrap.dedent("""
def fibonacci(n):
    a = 0
    b = 1
    count = 0
    while count < n:
        yield a
        temp = a + b
        a = b
        b = temp
        count = count + 1

result = list(fibonacci(7))
""")
    interp = run_code(code)
    result = interp.env.get("result")
    assert result == [0, 1, 1, 2, 3, 5, 8]


def test_generator_with_parameters():
    """Test generator that takes parameters"""
    code = textwrap.dedent("""
def multiply_gen(values, factor):
    for val in values:
        yield val * factor

result = list(multiply_gen([1, 2, 3], 10))
""")
    interp = run_code(code)
    result = interp.env.get("result")
    assert result == [10, 20, 30]


def test_generator_with_string():
    """Test generator yielding strings"""
    code = textwrap.dedent("""
def greet(names):
    for name in names:
        yield "Hello, " + name

greetings = list(greet(["Alice", "Bob", "Carol"]))
""")
    interp = run_code(code)
    result = interp.env.get("greetings")
    assert result == ["Hello, Alice", "Hello, Bob", "Hello, Carol"]


def test_generator_break():
    """Test breaking out of generator iteration"""
    code = textwrap.dedent("""
def count_gen(limit):
    i = 0
    while i < limit:
        yield i
        i = i + 1

result = []
for num in count_gen(10):
    if num >= 5:
        break
    result.append(num)
""")
    interp = run_code(code)
    result = interp.env.get("result")
    assert result == [0, 1, 2, 3, 4]


def test_generator_continue():
    """Test continue in generator iteration"""
    code = textwrap.dedent("""
def gen_nums():
    for i in range(10):
        yield i

result = []
for num in gen_nums():
    if num % 2 == 0:
        continue
    result.append(num)
""")
    interp = run_code(code)
    result = interp.env.get("result")
    assert result == [1, 3, 5, 7, 9]


def test_generator_nested_loops():
    """Test generator in nested loops"""
    code = textwrap.dedent("""
def gen_pairs():
    for i in range(2):
        for j in range(2):
            yield [i, j]

result = list(gen_pairs())
""")
    interp = run_code(code)
    result = interp.env.get("result")
    assert result == [[0, 0], [0, 1], [1, 0], [1, 1]]


def test_generator_with_default_args():
    """Test generator with default arguments"""
    code = textwrap.dedent("""
def gen_range(start=0, stop=5):
    i = start
    while i < stop:
        yield i
        i = i + 1

result1 = list(gen_range())
result2 = list(gen_range(2, 7))
""")
    interp = run_code(code)
    result1 = interp.env.get("result1")
    result2 = interp.env.get("result2")
    assert result1 == [0, 1, 2, 3, 4]
    assert result2 == [2, 3, 4, 5, 6]


def test_generator_with_conditionals():
    """Test generator with if/else logic"""
    code = textwrap.dedent("""
def filter_gen(values):
    for val in values:
        if val > 5:
            yield val * 2
        else:
            yield val

result = list(filter_gen([1, 3, 7, 9, 2]))
""")
    interp = run_code(code)
    result = interp.env.get("result")
    assert result == [1, 3, 14, 18, 2]


def test_multiple_generators():
    """Test multiple generators in same scope"""
    code = textwrap.dedent("""
def gen1():
    yield 1
    yield 2

def gen2():
    yield "a"
    yield "b"

r1 = list(gen1())
r2 = list(gen2())
""")
    interp = run_code(code)
    r1 = interp.env.get("r1")
    r2 = interp.env.get("r2")
    assert r1 == [1, 2]
    assert r2 == ["a", "b"]


def test_generator_return_value():
    """Test generator with return value (should stop iteration)"""
    code = textwrap.dedent("""
def gen_with_return():
    yield 1
    yield 2
    return 99  # Return value ignored in Python generators
    yield 3

result = list(gen_with_return())
""")
    interp = run_code(code)
    result = interp.env.get("result")
    assert result == [1, 2]  # Stops at return


def test_generator_closure():
    """Test generator with closure"""
    code = textwrap.dedent("""
def make_adder(n):
    def add_gen(values):
        for val in values:
            yield val + n
    return add_gen

add5 = make_adder(5)
result = list(add5([1, 2, 3]))
""")
    interp = run_code(code)
    result = interp.env.get("result")
    assert result == [6, 7, 8]


def test_itertools_with_generators():
    """Test using generators with itertools module"""
    code = textwrap.dedent("""
import itertools

def gen_nums():
    yield 1
    yield 2
    yield 3

result = list(itertools.chain(gen_nums(), [4, 5]))
""")
    interp = run_code(code)
    result = interp.env.get("result")
    assert result == [1, 2, 3, 4, 5]


def test_generator_repr_does_not_leak_internal_class_name():
    """repr(generator) previously printed the interpreter's internal
    Generator object repr (e.g. "<el.interpreter.Generator object at
    0x...>") instead of Python's "<generator object NAME at 0x...>"
    format.
    """
    code = textwrap.dedent("""
def gen():
    yield 1
    yield 2
r = repr(gen())
""")
    interp = run_code(code)
    r = interp.env.get("r")
    assert r.startswith("<generator object gen at 0x")


def test_async_function_repr_does_not_dump_dataclass_fields():
    """repr(an async function itself, not a call result) previously
    printed the raw dataclass repr of AsyncFunction (dumping body/
    closure/etc.) instead of Python's "<function NAME>" format.
    """
    code = textwrap.dedent("""
async def af():
    return 1
r = repr(af)
""")
    interp = run_code(code)
    r = interp.env.get("r")
    assert r.startswith("<function af at 0x")
