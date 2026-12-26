from io import StringIO
from contextlib import redirect_stdout

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(src: str) -> str:
    out = StringIO()
    with redirect_stdout(out):
        interp = Interpreter()
        toks = Lexer(src).lex()
        program = Parser(toks).parse()
        interp.exec(program)
    return out.getvalue()


def test_print():
    out = run('print("hi")\n')
    assert out == "hi\n"


def test_loop_break_continue():
    src = (
        "sum = 0\n"
        "for i in range(1, 10):\n"
        "    if i == 7:\n"
        "        break\n"
        "    if i % 2 == 0:\n"
        "        continue\n"
        "    sum = sum + i\n"
        "print(sum)\n"
    )
    out = run(src)
    assert out.strip() == "9"


def test_augmented_assignments():
    src = (
        "x = 1\n"
        "x += 2\n"
        "x *= 3\n"
        "x **= 2\n"
        "x //= 5\n"
        "x %= 4\n"
        "x -= 1\n"
        "print(x)\n"
    )
    out = run(src)
    assert out.strip() == "-1"


def test_builtins_sum_join():
    src = (
        "nums = [1, 2, 3]\n"
        "print(sum(nums))\n"
        "print(join('-', nums))\n"
    )
    out = run(src)
    lines = out.strip().splitlines()
    assert lines == ["6", "1-2-3"]


def test_slices():
    src = (
        "nums = [0,1,2,3,4]\n"
        "print(nums[1:3])\n"
        "print(nums[:2])\n"
        "print(nums[2:])\n"
        "print(nums[::2])\n"
        "print(nums[-2:])\n"
    )
    out = run(src).strip().splitlines()
    assert out == ["[1, 2]", "[0, 1]", "[2, 3, 4]", "[0, 2, 4]", "[3, 4]"]


def test_pass_stmt():
    src = (
        "def f():\n"
        "    pass\n"
        "f()\n"
        "print(123)\n"
    )
    out = run(src).strip()
    assert out == "123"


def test_new_builtins_abs_enumerate_zip():
    src = (
        "print(abs(-5))\n"
        "print(list(enumerate(['x','y'])))\n"
        "print(list(zip([1,2],[3,4])))\n"
    )
    out = run(src).strip().splitlines()
    assert out[0] == "5"
    assert out[1] == "[(0, 'x'), (1, 'y')]"
    assert out[2] == "[(1, 3), (2, 4)]"


def test_dict_literal_and_type_and_defaults():
    src = (
        "def add(a, b=5):\n"
        "    return a + b\n"
        "d = { 'x': 1, 'y': 2 }\n"
        "print(add(3))\n"  # uses default
        "print(type(d))\n"
        "print(d['x'])\n"
    )
    out = run(src).strip().splitlines()
    assert out == ["8", "dict", "1"]


def test_assert_statement():
    src = (
        "assert 1 == 1\n"
        "assert 2 > 1, 'should not fail'\n"
        "print(42)\n"
    )
    out = run(src).strip()
    assert out == "42"


def test_not_in_operator():
    src = (
        "nums = [1,2,3]\n"
        "print(4 not in nums)\n"
        "print(2 not in nums)\n"
        "d = { 'x': 1 }\n"
        "print('y' not in d)\n"
        "print('x' not in d)\n"
    )
    out = run(src).strip().splitlines()
    assert out == ["True", "False", "True", "False"]


def test_function_keyword_args_basic():
    src = (
        "def greet(a, b, c=5):\n"
        "    return a + b + c\n"
        "print(greet(1, b=2))\n"  # use default c
        "print(greet(1, b=2, c=3))\n"
    )
    out = run(src).strip().splitlines()
    assert out == ["8", "6"]


def test_function_keyword_args_errors():
    # duplicate keyword or unexpected keyword
    from el.lexer import Lexer
    from el.parser import Parser
    from el.interpreter import Interpreter, RuntimeErrorEL
    code_dup = (
        "def f(x, y):\n"
        "    return x + y\n"
        "f(1, x=2)\n"  # positional provides x then keyword also x
    )
    try:
        toks = Lexer(code_dup).lex()
        prog = Parser(toks).parse()
        Interpreter().exec(prog)
        assert False, "Expected duplicate keyword error"
    except RuntimeErrorEL as e:
        assert "Duplicate" in str(e) or "Unexpected" in str(e)

    code_unexpected = (
        "def g(a):\n"
        "    return a\n"
        "g(b=3)\n"
    )
    try:
        toks = Lexer(code_unexpected).lex()
        prog = Parser(toks).parse()
        Interpreter().exec(prog)
        assert False, "Expected unexpected keyword error"
    except RuntimeErrorEL as e:
        assert "Unexpected keyword" in str(e) or "Unexpected keyword args" in str(e)


def test_tuple_literal_and_destructuring_and_varargs():
    src = (
        "t = (1, 2, 3)\n"
        "print(len(t))\n"
        "(a, b, c) = t\n"
        "print(a)\n"
        "print(b)\n"
        "print(c)\n"
        "def f(x, *rest):\n"
        "    return x + len(rest)\n"
        "print(f(10))\n"  # rest empty
        "print(f(10, 20, 30))\n"  # rest size 2
    )
    out = run(src).strip().splitlines()
    assert out == ["3", "1", "2", "3", "10", "12"]


def test_single_element_tuple_and_destructuring_errors():
    # Single element tuple
    out = run("t = (42,)\nprint(len(t))\nprint(t[0])\n").strip().splitlines()
    assert out == ["1", "42"]
    # Error: arity mismatch
    from el.lexer import Lexer
    from el.parser import Parser
    from el.interpreter import Interpreter, RuntimeErrorEL
    bad = "(a, b) = (1,)\n"
    try:
        prog = Parser(Lexer(bad).lex()).parse()
        Interpreter().exec(prog)
        assert False, "Expected destructuring arity mismatch"
    except RuntimeErrorEL as e:
        assert "not enough values to unpack" in str(e).lower()


def test_destructuring_arity_mismatch_raises_catchable_valueerror():
    """Destructuring arity mismatches ("a, b = 1, 2, 3") previously
    raised an untagged/mistagged RuntimeErrorEL ("Destructuring arity
    mismatch", some paths tagged TypeError, most untagged) instead of
    Python's own ValueError with its specific "too many/not enough
    values to unpack (expected N, got M)" message, so `except
    ValueError:` couldn't catch it at all.
    """
    from el.lexer import Lexer
    from el.parser import Parser
    from el.interpreter import Interpreter

    def run_code(code):
        interp = Interpreter()
        interp.exec(Parser(Lexer(code).lex()).parse())
        return interp

    interp = run_code("""
msg1 = ""
try:
    a, b = 1, 2, 3
except ValueError as e:
    msg1 = str(e)

msg2 = ""
try:
    a, b, c = 1, 2
except ValueError as e:
    msg2 = str(e)

msg3 = ""
try:
    [a, b] = [1, 2, 3]
except ValueError as e:
    msg3 = str(e)
""")
    assert interp.env.get('msg1') == "too many values to unpack (expected 2, got 3)"
    assert interp.env.get('msg2') == "not enough values to unpack (expected 3, got 2)"
    assert interp.env.get('msg3') == "too many values to unpack (expected 2, got 3)"
