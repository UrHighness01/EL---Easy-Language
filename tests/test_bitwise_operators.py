"""
Test bitwise operators for the EL language.

This test suite covers:
- Binary bitwise operators: & (AND), | (OR), ^ (XOR)
- Shift operators: << (left shift), >> (right shift)
- Unary bitwise operator: ~ (NOT)
- Operator precedence
- Type checking and error handling
- Augmented assignment operators: &=, |=, ^=, <<=, >>=
"""

import pytest
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser
from el.compiler import compile_to_chunk
from el.vm import VM
from el.errors import ELRuntimeError


def run_code(code: str, engine='interpreter'):
    """Helper to run EL code with either interpreter or VM."""
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()

    if engine == 'interpreter':
        interp = Interpreter()
        interp.exec(ast)
        return interp.env.values
    else:  # vm
        chunk = compile_to_chunk(ast)
        vm = VM()
        vm.run(chunk)
        return vm.globals


def test_bitwise_and():
    """Test bitwise AND operator."""
    code = """
x = 12 & 10
y = 0b1100 & 0b1010
z = 0xFF & 0x0F
"""
    env = run_code(code)
    assert env['x'] == 8  # 12 & 10 = 0b1100 & 0b1010 = 0b1000 = 8
    assert env['y'] == 8
    assert env['z'] == 15


def test_bitwise_or():
    """Test bitwise OR operator."""
    code = """
x = 12 | 10
y = 0b1100 | 0b1010
z = 0xF0 | 0x0F
"""
    env = run_code(code)
    assert env['x'] == 14  # 12 | 10 = 0b1100 | 0b1010 = 0b1110 = 14
    assert env['y'] == 14
    assert env['z'] == 255

def test_bitwise_xor():
    """Test bitwise XOR operator."""
    code = """
x = 12 ^ 10
y = 0b1100 ^ 0b1010
z = 0xFF ^ 0xFF
"""
    env = run_code(code)
    assert env['x'] == 6  # 12 ^ 10 = 0b1100 ^ 0b1010 = 0b0110 = 6
    assert env['y'] == 6
    assert env['z'] == 0


def test_bitwise_not():
    """Test bitwise NOT operator."""
    code = """
x = ~5
y = ~0
z = ~(-1)
"""
    env = run_code(code)
    assert env['x'] == -6  # ~5 = -(5+1) = -6
    assert env['y'] == -1
    assert env['z'] == 0


def test_left_shift():
    """Test left shift operator."""
    code = """
x = 5 << 2
y = 1 << 8
z = 3 << 4
"""
    env = run_code(code)
    assert env['x'] == 20  # 5 * 2^2 = 20
    assert env['y'] == 256  # 1 * 2^8 = 256
    assert env['z'] == 48  # 3 * 2^4 = 48


def test_right_shift():
    """Test right shift operator."""
    code = """
x = 20 >> 2
y = 256 >> 8
z = 48 >> 4
"""
    env = run_code(code)
    assert env['x'] == 5  # 20 // 2^2 = 5
    assert env['y'] == 1  # 256 // 2^8 = 1
    assert env['z'] == 3  # 48 // 2^4 = 3


def test_bitwise_precedence():
    """Test operator precedence for bitwise operators.

    Python precedence: or < and < not < comparisons < | < ^ < & < shifts < arith
    """
    code = """
a = 5 | 3 & 6
b = 12 ^ 8 | 4
c = 2 << 3 & 31
d = 16 >> 2 | 1
"""
    env = run_code(code)
    # a = 5 | (3 & 6) = 5 | 2 = 7
    assert env['a'] == 7
    # b = (12 ^ 8) | 4 = 4 | 4 = 4
    assert env['b'] == 4
    # c = (2 << 3) & 31 = 16 & 31 = 16
    assert env['c'] == 16
    # d = (16 >> 2) | 1 = 4 | 1 = 5
    assert env['d'] == 5


def test_bitwise_with_arithmetic():
    """Test bitwise operators mixed with arithmetic."""
    code = """
x = (5 + 3) & 12
y = 10 | (2 * 3)
z = 15 ^ (20 - 5)
"""
    env = run_code(code)
    assert env['x'] == 8  # 8 & 12 = 8
    assert env['y'] == 14  # 10 | 6 = 14
    assert env['z'] == 0  # 15 ^ 15 = 0


def test_complex_bitwise_expression():
    """Test complex expression with multiple bitwise operators."""
    code = """
result = (~5 & 255) | (3 << 4) ^ (10 >> 1)
"""
    env = run_code(code)
    # ~5 = -6, -6 & 255 = 250
    # 3 << 4 = 48
    # 10 >> 1 = 5
    # Precedence: | < ^ < &, so: 250 | ((48) ^ (5)) = 250 | 53 = 255
    assert env['result'] == 255


def test_augmented_assignment_and():
    """Test &= augmented assignment."""
    code = """
x = 15
x &= 7
"""
    env = run_code(code)
    assert env['x'] == 7


def test_augmented_assignment_or():
    """Test |= augmented assignment."""
    code = """
x = 8
x |= 4
"""
    env = run_code(code)
    assert env['x'] == 12


def test_augmented_assignment_xor():
    """Test ^= augmented assignment."""
    code = """
x = 15
x ^= 7
"""
    env = run_code(code)
    assert env['x'] == 8


def test_augmented_assignment_lshift():
    """Test <<= augmented assignment."""
    code = """
x = 3
x <<= 2
"""
    env = run_code(code)
    assert env['x'] == 12


def test_augmented_assignment_rshift():
    """Test >>= augmented assignment."""
    code = """
x = 20
x >>= 2
"""
    env = run_code(code)
    assert env['x'] == 5


def test_type_error_and():
    """Test type error for & with non-integer."""
    code = """
x = "hello" & 5
"""
    with pytest.raises((ELRuntimeError, Exception)):
        run_code(code)


def test_type_error_or():
    """Test type error for | with non-integer (excluding dict union)."""
    code = """
x = "hello" | 5
"""
    with pytest.raises((ELRuntimeError, Exception)):
        run_code(code)


def test_type_error_xor():
    """Test type error for ^ with non-integer."""
    code = """
x = "hello" ^ 5
"""
    with pytest.raises((ELRuntimeError, Exception)):
        run_code(code)


def test_type_error_not():
    """Test type error for ~ with non-integer."""
    code = """
x = ~"hello"
"""
    with pytest.raises((ELRuntimeError, Exception)):
        run_code(code)


def test_type_error_lshift():
    """Test type error for << with non-integer."""
    code = """
x = "hello" << 2
"""
    with pytest.raises((ELRuntimeError, Exception)):
        run_code(code)


def test_type_error_rshift():
    """Test type error for >> with non-integer."""
    code = """
x = "hello" >> 2
"""
    with pytest.raises((ELRuntimeError, Exception)):
        run_code(code)


def test_negative_shift_count_left():
    """Test error for negative shift count in <<."""
    code = """
x = 5 << -1
"""
    with pytest.raises((ELRuntimeError, Exception)):
        run_code(code)


def test_negative_shift_count_right():
    """Test error for negative shift count in >>."""
    code = """
x = 5 >> -1
"""
    with pytest.raises((ELRuntimeError, Exception)):
        run_code(code)


def test_negative_shift_count_raises_catchable_value_error():
    # Regression test: a negative shift count raised an untyped
    # RuntimeErrorEL, so `except ValueError:` (what real Python raises
    # for `1 << -1`/`1 >> -1`) couldn't catch it at all.
    from el.interpreter import Interpreter
    from el.lexer import Lexer
    from el.parser import Parser

    interp = Interpreter()
    interp.exec(Parser(Lexer("""
caught_left = ""
try:
    x = 1 << -1
except ValueError as e:
    caught_left = str(e)

caught_right = ""
try:
    y = 1 >> -1
except ValueError as e:
    caught_right = str(e)
""").lex()).parse())
    assert interp.env.get("caught_left") == "negative shift count"
    assert interp.env.get("caught_right") == "negative shift count"


# VM-specific tests
def test_bitwise_and_vm():
    """Test bitwise AND in VM mode."""
    code = "x = 12 & 10"
    env = run_code(code, engine='vm')
    assert env['x'] == 8


def test_bitwise_or_vm():
    """Test bitwise OR in VM mode."""
    code = "x = 12 | 10"
    env = run_code(code, engine='vm')
    assert env['x'] == 14


def test_bitwise_xor_vm():
    """Test bitwise XOR in VM mode."""
    code = "x = 12 ^ 10"
    env = run_code(code, engine='vm')
    assert env['x'] == 6


def test_bitwise_not_vm():
    """Test bitwise NOT in VM mode."""
    code = "x = ~5"
    env = run_code(code, engine='vm')
    assert env['x'] == -6


def test_left_shift_vm():
    """Test left shift in VM mode."""
    code = "x = 5 << 2"
    env = run_code(code, engine='vm')
    assert env['x'] == 20


def test_right_shift_vm():
    """Test right shift in VM mode."""
    code = "x = 20 >> 2"
    env = run_code(code, engine='vm')
    assert env['x'] == 5


def test_complex_expression_vm():
    """Test complex bitwise expression in VM mode."""
    code = "result = (12 & 10) | (5 ^ 3)"
    env = run_code(code, engine='vm')
    assert env['result'] == 14  # (12 & 10) | (5 ^ 3) = 8 | 6 = 14
