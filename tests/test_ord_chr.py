"""
Test ord() and chr() built-in functions.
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


def test_ord_basic():
    """Test ord() with ASCII characters."""
    code = """
a = ord("A")
b = ord("Z")
c = ord("a")
d = ord("z")
zero = ord("0")
nine = ord("9")
space = ord(" ")
"""
    env = run_code(code)
    assert env['a'] == 65
    assert env['b'] == 90
    assert env['c'] == 97
    assert env['d'] == 122
    assert env['zero'] == 48
    assert env['nine'] == 57
    assert env['space'] == 32


def test_ord_unicode():
    """Test ord() with Unicode characters."""
    code = """
euro = ord("€")
emoji = ord("😀")
chinese = ord("中")
"""
    env = run_code(code)
    assert env['euro'] == 8364  # Euro sign
    assert env['emoji'] == 128512  # Grinning face emoji
    assert env['chinese'] == 20013  # Chinese character


def test_chr_basic():
    """Test chr() with ASCII code points."""
    code = """
a = chr(65)
z = chr(90)
lower_a = chr(97)
zero = chr(48)
newline = chr(10)
"""
    env = run_code(code)
    assert env['a'] == "A"
    assert env['z'] == "Z"
    assert env['lower_a'] == "a"
    assert env['zero'] == "0"
    assert env['newline'] == "\n"


def test_chr_unicode():
    """Test chr() with Unicode code points."""
    code = """
euro = chr(8364)
emoji = chr(128512)
chinese = chr(20013)
"""
    env = run_code(code)
    assert env['euro'] == "€"
    assert env['emoji'] == "😀"
    assert env['chinese'] == "中"


def test_ord_chr_roundtrip():
    """Test that ord(chr(x)) == x and chr(ord(c)) == c."""
    code = """
# ASCII roundtrip
ascii_rt = ord(chr(65))
ascii_char_rt = chr(ord("B"))

# Unicode roundtrip
unicode_rt = ord(chr(8364))
unicode_char_rt = chr(ord("€"))
"""
    env = run_code(code)
    assert env['ascii_rt'] == 65
    assert env['ascii_char_rt'] == "B"
    assert env['unicode_rt'] == 8364
    assert env['unicode_char_rt'] == "€"


def test_ord_chr_with_hex_literals():
    """Test chr() with hexadecimal literals (demonstrates integration with numeric literals)."""
    code = """
# Using hex literals for code points
a = chr(0x41)  # 'A'
tab = chr(0x09)  # tab
euro = chr(0x20AC)  # Euro sign

# Compare with ord
check_a = ord("A")
check_euro = ord("€")
"""
    env = run_code(code)
    assert env['a'] == "A"
    assert env['tab'] == "\t"
    assert env['euro'] == "€"
    assert env['check_a'] == 0x41
    assert env['check_euro'] == 0x20AC


def test_ord_chr_vm():
    """Test ord() and chr() in VM mode."""
    code = """
a = ord("A")
b = chr(65)
roundtrip = chr(ord("Z"))
"""
    env = run_code(code, engine='vm')
    assert env['a'] == 65
    assert env['b'] == "A"
    assert env['roundtrip'] == "Z"


def test_ord_chr_with_bitwise():
    """Test ord/chr used with bitwise operations (useful for crypto)."""
    code = """
# Simulate simple XOR cipher
key = 0x42
plaintext_char = "A"
plaintext_code = ord(plaintext_char)

# Encrypt: XOR with key
encrypted_code = plaintext_code ^ key
encrypted_char = chr(encrypted_code)

# Decrypt: XOR again with same key
decrypted_code = encrypted_code ^ key
decrypted_char = chr(decrypted_code)
"""
    env = run_code(code)
    assert env['plaintext_code'] == 65
    assert env['encrypted_code'] == 65 ^ 0x42  # 65 ^ 66 = 3
    assert env['decrypted_code'] == 65
    assert env['decrypted_char'] == "A"


def test_chr_control_characters():
    """Test chr() with control characters."""
    code = """
null_char = chr(0)
tab_char = chr(9)
lf_char = chr(10)
cr_char = chr(13)
esc_char = chr(27)
"""
    env = run_code(code)
    # Use chr() in Python too to avoid escape sequence parsing issues
    assert env['null_char'] == chr(0)
    assert env['tab_char'] == chr(9)
    assert env['lf_char'] == chr(10)
    assert env['cr_char'] == chr(13)
    assert env['esc_char'] == chr(27)


def test_ord_special_chars():
    """Test ord() with special characters."""
    code = """
newline = ord("\\n")
tab = ord("\\t")
quote = ord("\\"")
"""
    env = run_code(code)
    assert env['newline'] == 10
    assert env['tab'] == 9
    assert env['quote'] == 34
