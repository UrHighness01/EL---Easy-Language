"""Tests for pure EL base64 encoding/decoding module."""
import pytest
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_el(src: str):
    """Run EL code and return interpreter env."""
    interp = Interpreter()
    toks = Lexer(src).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp.env


class TestBase64Encoding:
    """Test base64 encoding functions."""

    def test_b64encode_simple_string(self, monkeypatch):
        """Test encoding a simple string."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import base64\nresult = base64.b64encode_str("Hello")\n'
        env = run_el(code)
        assert env.get('result') == "SGVsbG8="

    def test_b64encode_empty_string(self, monkeypatch):
        """Test encoding an empty string."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import base64\nresult = base64.b64encode("")\n'
        env = run_el(code)
        assert env.get('result') == ""

    def test_b64encode_bytes_list(self, monkeypatch):
        """Test encoding from a bytes list."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import base64\nbytes_list = [72, 101, 108, 108, 111]\nresult = base64.b64encode(bytes_list)\n'
        env = run_el(code)
        assert env.get('result') == "SGVsbG8="

    def test_b64encode_str_function(self, monkeypatch):
        """Test b64encode_str convenience function."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import base64\nresult = base64.b64encode_str("Test")\n'
        env = run_el(code)
        assert env.get('result') == "VGVzdA=="


class TestBase64Decoding:
    """Test base64 decoding functions."""

    def test_b64decode_simple_string(self, monkeypatch):
        """Test decoding a simple base64 string."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import base64\nresult = base64.b64decode("SGVsbG8=")\n'
        env = run_el(code)
        # b64decode returns a list of byte values
        assert env.get('result') == [72, 101, 108, 108, 111]

    def test_b64decode_str_function(self, monkeypatch):
        """Test b64decode_str convenience function."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import base64\nresult = base64.b64decode_str("SGVsbG8=")\n'
        env = run_el(code)
        assert env.get('result') == "Hello"

    def test_b64decode_empty_string(self, monkeypatch):
        """Test decoding an empty string."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import base64\nresult = base64.b64decode("")\n'
        env = run_el(code)
        assert env.get('result') == []

    def test_roundtrip_encoding(self, monkeypatch):
        """Test encoding then decoding gives original string."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import base64\noriginal = "Hello World!"\nencoded = base64.b64encode_str(original)\ndecoded = base64.b64decode_str(encoded)\nok = (decoded == original)\n'
        env = run_el(code)
        assert env.get('ok') is True


class TestBase32Encoding:
    """Test base32 encoding functions."""

    def test_b32encode_simple_string(self, monkeypatch):
        """Test base32 encoding."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import base64\nresult = base64.b32encode("Hello")\n'
        env = run_el(code)
        assert env.get('result') == "JBSWY3DP"

    def test_b32decode_simple_string(self, monkeypatch):
        """Test base32 decoding."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import base64\nresult = base64.b32decode("JBSWY3DP")\n'
        env = run_el(code)
        # Should decode to byte values for "Hello"
        assert env.get('result') == [72, 101, 108, 108, 111]


class TestBase16Encoding:
    """Test base16 (hex) encoding functions."""

    def test_b16encode_simple_string(self, monkeypatch):
        """Test hex encoding."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import base64\nresult = base64.b16encode("Hello")\n'
        env = run_el(code)
        # H=72, e=101, l=108, l=108, o=111
        assert env.get('result') == "48656C6C6F"

    def test_b16decode_simple_string(self, monkeypatch):
        """Test hex decoding."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import base64\nresult = base64.b16decode("48656C6C6F")\n'
        env = run_el(code)
        assert env.get('result') == [72, 101, 108, 108, 111]

    def test_b16decode_lowercase(self, monkeypatch):
        """Test hex decoding with lowercase."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import base64\nresult = base64.b16decode("48656c6c6f")\n'
        env = run_el(code)
        assert env.get('result') == [72, 101, 108, 108, 111]

    def test_b16_roundtrip(self, monkeypatch):
        """Test hex encode/decode roundtrip."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import base64\noriginal = [72, 101, 108, 108, 111]\nencoded = base64.b16encode(original)\ndecoded = base64.b16decode(encoded)\nok = (decoded == original)\n'
        env = run_el(code)
        assert env.get('ok') is True


class TestEdgeCases:
    """Test edge cases and error conditions."""

    def test_padding_one_char(self, monkeypatch):
        """Test padding with one character."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import base64\nresult = base64.b64encode("H")\n'
        env = run_el(code)
        assert env.get('result') == "SA=="

    def test_padding_two_chars(self, monkeypatch):
        """Test padding with two characters."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import base64\nresult = base64.b64encode("He")\n'
        env = run_el(code)
        assert env.get('result') == "SGU="

    def test_no_padding_needed(self, monkeypatch):
        """Test encoding that doesn't need padding."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import base64\nresult = base64.b64encode("Hel")\n'
        env = run_el(code)
        assert env.get('result') == "SGVs"

    def test_b64encode_str_non_ascii_matches_real_base64(self, monkeypatch):
        # b64encode used to convert a string input to bytes via ord(c)
        # per character instead of real UTF-8 encoding, which only
        # matches the real base64 algorithm for ASCII - "é" (codepoint
        # 233) is 2 UTF-8 bytes, so the wrong byte count/values were fed
        # into the encoder for any non-ASCII text.
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import base64\nresult = base64.b64encode_str("caf\u00e9")\n'
        env = run_el(code)
        assert env.get('result') == "Y2Fmw6k="  # verified against Python's real base64

    def test_b64encode_decode_str_roundtrip_non_ascii(self, monkeypatch):
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = (
            'import base64\n'
            'enc = base64.b64encode_str("caf\u00e9")\n'
            'result = base64.b64decode_str(enc)\n'
        )
        env = run_el(code)
        assert env.get('result') == "caf\u00e9"

    def test_b32encode_non_ascii_matches_real_base64(self, monkeypatch):
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import base64\nresult = base64.b32encode("caf\u00e9")\n'
        env = run_el(code)
        assert env.get('result') == "MNQWNQ5J"

    def test_b16encode_non_ascii_matches_real_base64(self, monkeypatch):
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import base64\nresult = base64.b16encode("caf\u00e9")\n'
        env = run_el(code)
        assert env.get('result') == "636166C3A9"


def test_b85encode_decode():
    """base85 codecs (b85encode/b85decode) were missing entirely from
    the pure base64 overlay ("Attribute 'b85encode' not found")."""
    env = run_el("""
import base64
enc1 = base64.b85encode(b"hello")
enc2 = base64.b85encode(b"a")
enc3 = base64.b85encode(b"abcd", pad=true)
dec = base64.b85decode("Xk~0{Zv")
""")
    assert env.get("enc1") == "Xk~0{Zv"
    assert env.get("enc2") == "VE"
    assert env.get("enc3") == "VPa!s"
    assert env.get("dec") == [104, 101, 108, 108, 111]


def test_a85encode_decode():
    """ascii85 codecs (a85encode/a85decode) - including adobe framing
    and the 'z' zero-group shorthand - were missing from the pure
    base64 overlay."""
    env = run_el("""
import base64
enc = base64.a85encode(b"hello")
adobe = base64.a85encode(b"hello", adobe=true)
z = base64.a85encode(b"\\x00\\x00\\x00\\x00")
dec = base64.a85decode("BOu!rDZ")
dec_adobe = base64.a85decode("<~BOu!rDZ~>", adobe=true)
""")
    assert env.get("enc") == "BOu!rDZ"
    assert env.get("adobe") == "<~BOu!rDZ~>"
    assert env.get("z") == "z"
    assert env.get("dec") == [104, 101, 108, 108, 111]
    assert env.get("dec_adobe") == [104, 101, 108, 108, 111]
