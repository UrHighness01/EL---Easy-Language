"""
Test numeric literals with different bases (binary, octal, hexadecimal).
"""

import pytest
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser
from el.compiler import compile_to_chunk
from el.vm import VM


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


def test_binary_literals():
    """Test binary literals (0b prefix)."""
    code = """
a = 0b0
b = 0b1
c = 0b1010
d = 0b11111111
"""
    env = run_code(code)
    assert env['a'] == 0
    assert env['b'] == 1
    assert env['c'] == 10
    assert env['d'] == 255


def test_octal_literals():
    """Test octal literals (0o prefix)."""
    code = """
a = 0o0
b = 0o7
c = 0o10
d = 0o755
"""
    env = run_code(code)
    assert env['a'] == 0
    assert env['b'] == 7
    assert env['c'] == 8
    assert env['d'] == 493  # 7*64 + 5*8 + 5 = 493


def test_hexadecimal_literals():
    """Test hexadecimal literals (0x prefix)."""
    code = """
a = 0x0
b = 0xF
c = 0x10
d = 0xFF
e = 0xDEADBEEF
"""
    env = run_code(code)
    assert env['a'] == 0
    assert env['b'] == 15
    assert env['c'] == 16
    assert env['d'] == 255
    assert env['e'] == 3735928559


def test_hex_lowercase():
    """Test hexadecimal with lowercase letters."""
    code = """
a = 0xff
b = 0xabcdef
"""
    env = run_code(code)
    assert env['a'] == 255
    assert env['b'] == 11259375


def test_hex_mixed_case():
    """Test hexadecimal with mixed case letters."""
    code = """
a = 0xAbCdEf
b = 0XFF
"""
    env = run_code(code)
    assert env['a'] == 11259375
    assert env['b'] == 255


def test_underscores_in_literals():
    """Test underscores for readability in numeric literals."""
    code = """
a = 1_000_000
b = 0b1111_0000
c = 0o7_7_7
d = 0xFF_FF
"""
    env = run_code(code)
    assert env['a'] == 1000000
    assert env['b'] == 240  # 0b11110000
    assert env['c'] == 511  # 0o777
    assert env['d'] == 65535  # 0xFFFF


def test_underscore_immediately_after_base_prefix():
    """Regression test: a single underscore immediately following a
    0b/0o/0x base prefix (e.g. 0x_FF) previously raised "Invalid
    hexadecimal/binary/octal literal" - the lexer's "is there a digit
    right after the prefix" check ran before skipping a leading
    underscore, even though real Python's grammar explicitly allows one
    underscore there (0x_FF, 0b_1010, 0o_17 are all valid Python).
    """
    code = """
a = 0x_FF
b = 0b_1010
c = 0o_17
"""
    env = run_code(code)
    assert env['a'] == 255
    assert env['b'] == 10
    assert env['c'] == 15


def test_leading_zero_decimal_literal_raises_parse_error():
    """Regression test: a plain decimal literal with a leading zero
    followed by another digit (e.g. `007`) previously crashed the parser
    with an unguarded Python ValueError ("invalid literal for int() with
    base 0: '007'") instead of a clean, catchable parse error - real
    Python's own grammar rejects this exact case with a SyntaxError
    ("leading zeros in decimal integer literals are not permitted").
    A bare `0`/`00` (all zeros), and a leading-zero float/imaginary
    literal (`007.5`, `007j`, both floats in real Python too), stay
    valid - only the plain-decimal-integer case is rejected.
    """
    from el.parser import ParseError

    with pytest.raises(ParseError):
        run_code("x = 007")

    code = """
a = 0
b = 00
c = 007.5
d = 007j
"""
    env = run_code(code)
    assert env['a'] == 0
    assert env['b'] == 0
    assert env['c'] == 7.5
    assert env['d'] == 7j


def test_arithmetic_with_different_bases():
    """Test arithmetic operations with different numeric bases."""
    code = """
result = 0b1010 + 0o12 + 0x0A
"""
    env = run_code(code)
    assert env['result'] == 30  # 10 + 10 + 10


def test_bitwise_with_hex():
    """Test bitwise operations with hexadecimal literals."""
    code = """
a = 0xFF & 0x0F
b = 0xF0 | 0x0F
c = 0xFF ^ 0xAA
"""
    env = run_code(code)
    assert env['a'] == 15  # 0x0F
    assert env['b'] == 255  # 0xFF
    assert env['c'] == 85  # 0x55


def test_comparison_different_bases():
    """Test comparison with different number bases."""
    code = """
a = 0b1010 == 10
b = 0o12 == 10
c = 0xA == 10
"""
    env = run_code(code)
    assert env['a'] == True
    assert env['b'] == True
    assert env['c'] == True


# VM-specific tests
def test_binary_vm():
    """Test binary literals in VM mode."""
    code = "x = 0b1100"
    env = run_code(code, engine='vm')
    assert env['x'] == 12


def test_octal_vm():
    """Test octal literals in VM mode."""
    code = "x = 0o755"
    env = run_code(code, engine='vm')
    assert env['x'] == 493


def test_hex_vm():
    """Test hexadecimal literals in VM mode."""
    code = "x = 0xFF"
    env = run_code(code, engine='vm')
    assert env['x'] == 255


def test_underscores_vm():
    """Test underscores in literals in VM mode."""
    code = "x = 1_000_000"
    env = run_code(code, engine='vm')
    assert env['x'] == 1000000


def test_mixed_bases_expression():
    """Test complex expression with mixed bases."""
    code = """
result = (0b1111 & 0x0F) | (0o10 << 2)
"""
    env = run_code(code)
    # 0b1111 & 0x0F = 15 & 15 = 15
    # 0o10 << 2 = 8 << 2 = 32
    # 15 | 32 = 47
    assert env['result'] == 47
