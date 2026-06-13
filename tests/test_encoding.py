"""
Test encoding/decoding functions (Base64, Base32, URL, Hex).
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


# ============================================================================
# BASE64 TESTS
# ============================================================================

def test_base64_encode_basic():
    """Test Base64 encoding with standard test vectors."""
    code = """
import encoding

empty = encoding.base64_encode("")
a = encoding.base64_encode("A")
hello = encoding.base64_encode("Hello")
hello_world = encoding.base64_encode("Hello, World!")
abc = encoding.base64_encode("abc")
"""
    env = run_code(code)
    assert env['empty'] == ""
    assert env['a'] == "QQ=="
    assert env['hello'] == "SGVsbG8="
    assert env['hello_world'] == "SGVsbG8sIFdvcmxkIQ=="
    assert env['abc'] == "YWJj"


def test_base64_decode_basic():
    """Test Base64 decoding with standard test vectors."""
    code = """
import encoding

empty = encoding.base64_decode("")
a = encoding.base64_decode("QQ==")
hello = encoding.base64_decode("SGVsbG8=")
hello_world = encoding.base64_decode("SGVsbG8sIFdvcmxkIQ==")
abc = encoding.base64_decode("YWJj")
"""
    env = run_code(code)
    assert env['empty'] == ""
    assert env['a'] == "A"
    assert env['hello'] == "Hello"
    assert env['hello_world'] == "Hello, World!"
    assert env['abc'] == "abc"


def test_base64_roundtrip():
    """Test Base64 encode/decode roundtrip."""
    code = """
import encoding

test1 = "The quick brown fox jumps over the lazy dog"
encoded1 = encoding.base64_encode(test1)
decoded1 = encoding.base64_decode(encoded1)

test2 = "1234567890!@#$%^&*()_+-=[]{}|;:',.<>?/~`"
encoded2 = encoding.base64_encode(test2)
decoded2 = encoding.base64_decode(encoded2)

test3 = "A"
encoded3 = encoding.base64_encode(test3)
decoded3 = encoding.base64_decode(encoded3)
"""
    env = run_code(code)
    assert env['decoded1'] == "The quick brown fox jumps over the lazy dog"
    assert env['decoded2'] == "1234567890!@#$%^&*()_+-=[]{}|;:',.<>?/~`"
    assert env['decoded3'] == "A"


def test_base64_padding():
    """Test Base64 with different padding scenarios."""
    code = """
import encoding

# 1 byte → 2 chars + 2 padding
one = encoding.base64_encode("M")
# 2 bytes → 3 chars + 1 padding
two = encoding.base64_encode("Ma")
# 3 bytes → 4 chars, no padding
three = encoding.base64_encode("Man")
"""
    env = run_code(code)
    assert env['one'] == "TQ=="
    assert env['two'] == "TWE="
    assert env['three'] == "TWFu"


# ============================================================================
# BASE32 TESTS
# ============================================================================

def test_base32_encode_basic():
    """Test Base32 encoding with standard test vectors."""
    code = """
import encoding

empty = encoding.base32_encode("")
a = encoding.base32_encode("A")
hello = encoding.base32_encode("Hello")
foobar = encoding.base32_encode("foobar")
"""
    env = run_code(code)
    assert env['empty'] == ""
    assert env['a'] == "IE======"
    assert env['hello'] == "JBSWY3DP"
    assert env['foobar'] == "MZXW6YTBOI======"


def test_base32_decode_basic():
    """Test Base32 decoding with standard test vectors."""
    code = """
import encoding

empty = encoding.base32_decode("")
a = encoding.base32_decode("IE======")
hello = encoding.base32_decode("JBSWY3DP")
foobar = encoding.base32_decode("MZXW6YTBOI======")
"""
    env = run_code(code)
    assert env['empty'] == ""
    assert env['a'] == "A"
    assert env['hello'] == "Hello"
    assert env['foobar'] == "foobar"


def test_base32_case_insensitive():
    """Test Base32 decoding is case-insensitive."""
    code = """
import encoding

upper = encoding.base32_decode("JBSWY3DP")
lower = encoding.base32_decode("jbswy3dp")
mixed = encoding.base32_decode("JbSwY3Dp")
"""
    env = run_code(code)
    assert env['upper'] == "Hello"
    assert env['lower'] == "Hello"
    assert env['mixed'] == "Hello"


def test_base32_roundtrip():
    """Test Base32 encode/decode roundtrip."""
    code = """
import encoding

test1 = "Hello, World!"
encoded1 = encoding.base32_encode(test1)
decoded1 = encoding.base32_decode(encoded1)

test2 = "The quick brown fox"
encoded2 = encoding.base32_encode(test2)
decoded2 = encoding.base32_decode(encoded2)
"""
    env = run_code(code)
    assert env['decoded1'] == "Hello, World!"
    assert env['decoded2'] == "The quick brown fox"


# ============================================================================
# URL ENCODING TESTS
# ============================================================================

def test_url_encode_basic():
    """Test URL encoding with common characters."""
    code = """
import encoding

space = encoding.url_encode("Hello World")
plus = encoding.url_encode("a+b")
equals = encoding.url_encode("a=b")
at_sign = encoding.url_encode("user@example.com")
special = encoding.url_encode("a+b=c&d")
"""
    env = run_code(code)
    assert env['space'] == "Hello%20World"
    assert env['plus'] == "a%2Bb"
    assert env['equals'] == "a%3Db"
    assert env['at_sign'] == "user%40example.com"
    assert env['special'] == "a%2Bb%3Dc%26d"


def test_url_encode_safe_chars():
    """Test URL encoding preserves safe characters."""
    code = """
import encoding

safe = encoding.url_encode("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_.~")
"""
    env = run_code(code)
    assert env['safe'] == "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_.~"


def test_url_decode_basic():
    """Test URL decoding."""
    code = """
import encoding

space = encoding.url_decode("Hello%20World")
plus = encoding.url_decode("a%2Bb")
equals = encoding.url_decode("a%3Db")
at_sign = encoding.url_decode("user%40example.com")
"""
    env = run_code(code)
    assert env['space'] == "Hello World"
    assert env['plus'] == "a+b"
    assert env['equals'] == "a=b"
    assert env['at_sign'] == "user@example.com"


def test_url_roundtrip():
    """Test URL encode/decode roundtrip."""
    code = """
import encoding

test1 = "The quick brown fox jumps over the lazy dog"
encoded1 = encoding.url_encode(test1)
decoded1 = encoding.url_decode(encoded1)

test2 = "email@example.com?subject=Hello&body=Test"
encoded2 = encoding.url_encode(test2)
decoded2 = encoding.url_decode(encoded2)
"""
    env = run_code(code)
    assert env['decoded1'] == "The quick brown fox jumps over the lazy dog"
    assert env['decoded2'] == "email@example.com?subject=Hello&body=Test"


def test_url_encode_special_chars():
    """Test URL encoding with various special characters."""
    code = """
import encoding

slash = encoding.url_encode("/path/to/file")
colon = encoding.url_encode("http://example.com")
question = encoding.url_encode("question?")
hash_sym = encoding.url_encode("anchor#section")
"""
    env = run_code(code)
    assert env['slash'] == "%2Fpath%2Fto%2Ffile"
    assert env['colon'] == "http%3A%2F%2Fexample.com"
    assert env['question'] == "question%3F"
    assert env['hash_sym'] == "anchor%23section"


# ============================================================================
# HEX ENCODING TESTS
# ============================================================================

def test_hex_encode_basic():
    """Test hex encoding with basic strings."""
    code = """
import encoding

empty = encoding.hex_encode("")
a = encoding.hex_encode("A")
hello = encoding.hex_encode("Hello")
digits = encoding.hex_encode("123")
"""
    env = run_code(code)
    assert env['empty'] == ""
    assert env['a'] == "41"
    assert env['hello'] == "48656c6c6f"
    assert env['digits'] == "313233"


def test_hex_decode_basic():
    """Test hex decoding with basic strings."""
    code = """
import encoding

empty = encoding.hex_decode("")
a = encoding.hex_decode("41")
hello = encoding.hex_decode("48656c6c6f")
digits = encoding.hex_decode("313233")
"""
    env = run_code(code)
    assert env['empty'] == ""
    assert env['a'] == "A"
    assert env['hello'] == "Hello"
    assert env['digits'] == "123"


def test_hex_case_insensitive():
    """Test hex decoding is case-insensitive."""
    code = """
import encoding

lower = encoding.hex_decode("48656c6c6f")
upper = encoding.hex_decode("48656C6C6F")
mixed = encoding.hex_decode("48656C6c6F")
"""
    env = run_code(code)
    assert env['lower'] == "Hello"
    assert env['upper'] == "Hello"
    assert env['mixed'] == "Hello"


def test_hex_roundtrip():
    """Test hex encode/decode roundtrip."""
    code = """
import encoding

test1 = "The quick brown fox"
encoded1 = encoding.hex_encode(test1)
decoded1 = encoding.hex_decode(encoded1)

test2 = "1234567890!@#$%^&*()"
encoded2 = encoding.hex_encode(test2)
decoded2 = encoding.hex_decode(encoded2)
"""
    env = run_code(code)
    assert env['decoded1'] == "The quick brown fox"
    assert env['decoded2'] == "1234567890!@#$%^&*()"


def test_hex_special_chars():
    """Test hex encoding with special characters."""
    code = """
import encoding

newline = encoding.hex_encode("line1\\nline2")
tab = encoding.hex_encode("col1\\tcol2")
"""
    env = run_code(code)
    # \n is 0x0a, \t is 0x09
    assert env['newline'] == "6c696e65310a6c696e6532"  # Contains "0a" for newline
    assert env['tab'] == "636f6c3109636f6c32"  # Contains "09" for tab


# ============================================================================
# INTEGRATION TESTS
# ============================================================================

def test_encoding_with_hex_literals():
    """Test encoding functions work with hex literals."""
    code = """
import encoding

# Create string from hex code points
a_char = chr(0x41)  # 'A'
encoded = encoding.base64_encode(a_char)
"""
    env = run_code(code)
    assert env['encoded'] == "QQ=="


def test_encoding_with_bitwise():
    """Test encoding integrates with bitwise operations."""
    code = """
import encoding

# Encode then XOR cipher the result
plaintext = "Hello"
encoded = encoding.base64_encode(plaintext)

# Simple XOR with key (character-wise)
key = 0x42
result = []
i = 0
while i < len(encoded):
    char_code = ord(encoded[i])
    xor_result = char_code ^ key
    result.append(chr(xor_result))
    i = i + 1
"""
    env = run_code(code)
    # Should have encrypted the Base64 string
    assert len(env['result']) == len("SGVsbG8=")


def test_multiple_encodings():
    """Test combining multiple encoding schemes."""
    code = """
import encoding

original = "Hello, World!"

# Base64 then URL encode
b64 = encoding.base64_encode(original)
url_encoded = encoding.url_encode(b64)

# Hex encode
hex_encoded = encoding.hex_encode(original)

# Decode back
url_decoded = encoding.url_decode(url_encoded)
final = encoding.base64_decode(url_decoded)
"""
    env = run_code(code)
    assert env['final'] == "Hello, World!"
    assert env['hex_encoded'] == "48656c6c6f2c20576f726c6421"


# ============================================================================
# EDGE CASES
# ============================================================================

def test_empty_strings():
    """Test all encodings handle empty strings correctly."""
    code = """
import encoding

b64_enc = encoding.base64_encode("")
b64_dec = encoding.base64_decode("")

b32_enc = encoding.base32_encode("")
b32_dec = encoding.base32_decode("")

url_enc = encoding.url_encode("")
url_dec = encoding.url_decode("")

hex_enc = encoding.hex_encode("")
hex_dec = encoding.hex_decode("")
"""
    env = run_code(code)
    assert env['b64_enc'] == ""
    assert env['b64_dec'] == ""
    assert env['b32_enc'] == ""
    assert env['b32_dec'] == ""
    assert env['url_enc'] == ""
    assert env['url_dec'] == ""
    assert env['hex_enc'] == ""
    assert env['hex_dec'] == ""


def test_single_char():
    """Test all encodings handle single characters correctly."""
    code = """
import encoding

b64 = encoding.base64_encode("A")
b64_back = encoding.base64_decode(b64)

b32 = encoding.base32_encode("A")
b32_back = encoding.base32_decode(b32)

url = encoding.url_encode("A")
url_back = encoding.url_decode(url)

hex_str = encoding.hex_encode("A")
hex_back = encoding.hex_decode(hex_str)
"""
    env = run_code(code)
    assert env['b64_back'] == "A"
    assert env['b32_back'] == "A"
    assert env['url_back'] == "A"
    assert env['hex_back'] == "A"


def test_long_strings():
    """Test encodings handle longer strings."""
    code = """
import encoding

long_text = "The quick brown fox jumps over the lazy dog. " * 10

b64 = encoding.base64_encode(long_text)
b64_back = encoding.base64_decode(b64)

hex_str = encoding.hex_encode(long_text)
hex_back = encoding.hex_decode(hex_str)
"""
    env = run_code(code)
    expected = "The quick brown fox jumps over the lazy dog. " * 10
    assert env['b64_back'] == expected
    assert env['hex_back'] == expected
