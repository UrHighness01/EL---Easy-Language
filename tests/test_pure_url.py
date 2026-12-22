"""Tests for pure EL URL encoding/decoding module."""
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


class TestURLEncode:
    """Test URL encoding functions."""

    def test_url_encode_simple(self, monkeypatch):
        """Test encoding simple ASCII string."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import url\nresult = url.url_encode("Hello World")\n'
        env = run_el(code)
        assert env.get('result') == "Hello%20World"

    def test_url_encode_special_chars(self, monkeypatch):
        """Test encoding special characters."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import url\nresult = url.url_encode("Hello World!")\n'
        env = run_el(code)
        assert env.get('result') == "Hello%20World%21"

    def test_url_encode_with_safe(self, monkeypatch):
        """Test encoding with safe characters."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import url\nresult = url.url_encode("path/to/file", "/")\n'
        env = run_el(code)
        assert env.get('result') == "path/to/file"

    def test_url_encode_alphanumeric(self, monkeypatch):
        """Test that alphanumerics are not encoded."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import url\nresult = url.url_encode("abc123XYZ")\n'
        env = run_el(code)
        assert env.get('result') == "abc123XYZ"

    def test_url_encode_unreserved(self, monkeypatch):
        """Test that unreserved characters are not encoded."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import url\nresult = url.url_encode("test-file_name.txt~")\n'
        env = run_el(code)
        assert env.get('result') == "test-file_name.txt~"

    def test_url_encode_empty(self, monkeypatch):
        """Test encoding empty string."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import url\nresult = url.url_encode("")\n'
        env = run_el(code)
        assert env.get('result') == ""


class TestURLDecode:
    """Test URL decoding functions."""

    def test_url_decode_simple(self, monkeypatch):
        """Test decoding simple encoded string."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import url\nresult = url.url_decode("Hello%20World")\n'
        env = run_el(code)
        assert env.get('result') == "Hello World"

    def test_url_decode_special_chars(self, monkeypatch):
        """Test decoding special characters."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import url\nresult = url.url_decode("Hello%20World%21")\n'
        env = run_el(code)
        assert env.get('result') == "Hello World!"

    def test_url_decode_plus(self, monkeypatch):
        """Test decoding plus as space."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import url\nresult = url.url_decode("Hello+World")\n'
        env = run_el(code)
        assert env.get('result') == "Hello World"

    def test_url_decode_mixed(self, monkeypatch):
        """Test decoding mixed encoded and plain text."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import url\nresult = url.url_decode("path/to%20file")\n'
        env = run_el(code)
        assert env.get('result') == "path/to file"

    def test_url_decode_empty(self, monkeypatch):
        """Test decoding empty string."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import url\nresult = url.url_decode("")\n'
        env = run_el(code)
        assert env.get('result') == ""

    def test_url_roundtrip(self, monkeypatch):
        """Test encode/decode roundtrip."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import url\noriginal = "Hello World! Test 123"\nencoded = url.url_encode(original)\ndecoded = url.url_decode(encoded)\nok = (decoded == original)\n'
        env = run_el(code)
        assert env.get('ok') is True


class TestURLQuote:
    """Test URL quoting functions."""

    def test_url_quote_preserves_slash(self, monkeypatch):
        """Test that url_quote preserves / by default."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import url\nresult = url.url_quote("path/to/file")\n'
        env = run_el(code)
        assert env.get('result') == "path/to/file"

    def test_url_quote_encodes_space(self, monkeypatch):
        """Test that url_quote encodes spaces."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import url\nresult = url.url_quote("hello world")\n'
        env = run_el(code)
        assert env.get('result') == "hello%20world"

    def test_url_unquote(self, monkeypatch):
        """Test url_unquote."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import url\nresult = url.url_unquote("hello%20world")\n'
        env = run_el(code)
        assert env.get('result') == "hello world"


class TestParseQS:
    """Test query string parsing."""

    def test_parse_qs_simple(self, monkeypatch):
        """Test parsing simple query string."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import url\nresult = url.parse_qs("name=John&age=30")\nname = result["name"]\nage = result["age"]\n'
        env = run_el(code)
        assert env.get('name') == "John"
        assert env.get('age') == "30"

    def test_parse_qs_encoded(self, monkeypatch):
        """Test parsing encoded query string."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import url\nresult = url.parse_qs("name=John%20Doe&city=New%20York")\nname = result["name"]\ncity = result["city"]\n'
        env = run_el(code)
        assert env.get('name') == "John Doe"
        assert env.get('city') == "New York"

    def test_parse_qs_empty(self, monkeypatch):
        """Test parsing empty query string."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import url\nresult = url.parse_qs("")\ncount = len(result)\n'
        env = run_el(code)
        assert env.get('count') == 0

    def test_parse_qs_single_param(self, monkeypatch):
        """Test parsing single parameter."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import url\nresult = url.parse_qs("key=value")\nval = result["key"]\n'
        env = run_el(code)
        assert env.get('val') == "value"

    def test_parse_qs_no_value(self, monkeypatch):
        """Test parsing parameter with no value."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import url\nresult = url.parse_qs("flag")\nval = result["flag"]\n'
        env = run_el(code)
        assert env.get('val') == ""


class TestURLEncodeDict:
    """Test urlencode function."""

    def test_urlencode_simple(self, monkeypatch):
        """Test encoding simple dictionary."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import url\nparams = {"name": "John", "age": "30"}\nresult = url.urlencode(params)\n'
        env = run_el(code)
        result = env.get('result')
        # Check both possible orders
        assert result == "name=John&age=30" or result == "age=30&name=John"

    def test_urlencode_with_spaces(self, monkeypatch):
        """Test encoding dictionary with spaces."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import url\nparams = {"name": "John Doe"}\nresult = url.urlencode(params)\n'
        env = run_el(code)
        assert env.get('result') == "name=John%20Doe"

    def test_urlencode_special_chars(self, monkeypatch):
        """Test encoding with special characters."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import url\nparams = {"msg": "Hello World!"}\nresult = url.urlencode(params)\n'
        env = run_el(code)
        assert env.get('result') == "msg=Hello%20World%21"

    def test_urlencode_roundtrip(self, monkeypatch):
        """Test urlencode/parse_qs roundtrip."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import url\noriginal = {"name": "John Doe", "age": "30"}\nencoded = url.urlencode(original)\ndecoded = url.parse_qs(encoded)\nname_ok = (decoded["name"] == "John Doe")\nage_ok = (decoded["age"] == "30")\nok = name_ok and age_ok\n'
        env = run_el(code)
        assert env.get('ok') is True


class TestEdgeCases:
    """Test edge cases and Unicode."""

    def test_encode_percent_sign(self, monkeypatch):
        """Test encoding percent sign itself."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import url\nresult = url.url_encode("50%")\n'
        env = run_el(code)
        assert env.get('result') == "50%25"

    def test_encode_ampersand(self, monkeypatch):
        """Test encoding ampersand."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import url\nresult = url.url_encode("A&B")\n'
        env = run_el(code)
        assert env.get('result') == "A%26B"

    def test_encode_equals(self, monkeypatch):
        """Test encoding equals sign."""
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import url\nresult = url.url_encode("A=B")\n'
        env = run_el(code)
        assert env.get('result') == "A%3DB"

    def test_encode_non_ascii_uses_utf8_bytes(self, monkeypatch):
        # url_encode used to percent-encode ord(c) directly as a single
        # %XX byte, which is wrong for any non-ASCII character (more than
        # one UTF-8 byte) - e.g. "ï" (codepoint 239) must encode as the
        # two UTF-8 bytes 0xC3 0xAF ("%C3%AF"), not "%EF".
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import url\nresult = url.url_encode("na\u00efve")\n'
        env = run_el(code)
        assert env.get('result') == "na%C3%AFve"

    def test_decode_non_ascii_utf8_roundtrip(self, monkeypatch):
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = 'import url\nresult = url.url_decode("na%C3%AFve")\n'
        env = run_el(code)
        assert env.get('result') == "na\u00efve"

    def test_encode_decode_roundtrip_non_ascii(self, monkeypatch):
        monkeypatch.setenv('EL_PURE_STDLIB', '1')
        code = (
            'import url\n'
            's = url.url_encode("na\u00efve")\n'
            'result = url.url_decode(s)\n'
        )
        env = run_el(code)
        assert env.get('result') == "na\u00efve"
