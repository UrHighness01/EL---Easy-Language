r"""
Tests for el/stdlib/regex.py - Regular Expression Module

Test Categories:
- Pattern Matching: match, search, findall, finditer, fullmatch
- Substitution: sub, subn
- Splitting: split
- Compilation: compile, match_compiled, search_compiled
- Utilities: escape, purge, groups_count, group_names
- Flags: IGNORECASE, MULTILINE, DOTALL, etc.
- Edge Cases: empty patterns, unicode, no matches, etc.
"""

import pytest
import sys
import os

# Add el directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'el'))

from stdlib import regex  # type: ignore[reportMissingImports]


class TestPatternMatching:
    """Test basic pattern matching functions."""

    def test_match_simple(self):
        """Test basic match at start of string."""
        result = regex.match(r"Hello", "Hello World")
        assert result is not None
        assert result['matched'] == "Hello"
        assert result['start'] == 0
        assert result['end'] == 5

    def test_match_not_at_start(self):
        """Test match returns None if pattern not at start."""
        result = regex.match(r"World", "Hello World")
        assert result is None

    def test_match_with_groups(self):
        """Test match with capturing groups."""
        result = regex.match(r"(\w+)\s+(\w+)", "Hello World")
        assert result is not None
        assert result['matched'] == "Hello World"
        assert result['groups'] == ("Hello", "World")

    def test_search_anywhere(self):
        """Test search finds pattern anywhere in string."""
        result = regex.search(r"World", "Hello World")
        assert result is not None
        assert result['matched'] == "World"
        assert result['start'] == 6

    def test_search_first_occurrence(self):
        """Test search returns first occurrence."""
        result = regex.search(r"\d+", "abc 123 def 456")
        assert result is not None
        assert result['matched'] == "123"

    def test_findall_multiple(self):
        """Test findall returns all matches."""
        results = regex.findall(r"\w+", "Hello, World! Test.")
        assert results == ["Hello", "World", "Test"]

    def test_findall_with_groups(self):
        """Test findall with groups returns tuples."""
        results = regex.findall(r"(\w+):(\d+)", "a:1 b:2 c:3")
        assert results == [("a", "1"), ("b", "2"), ("c", "3")]

    def test_finditer_returns_dicts(self):
        """Test finditer returns list of match dicts."""
        results = regex.finditer(r"\d+", "Phone: 123 and 456")
        assert len(results) == 2
        assert results[0]['matched'] == "123"
        assert results[1]['matched'] == "456"

    def test_fullmatch_entire_string(self):
        """Test fullmatch requires entire string match."""
        result = regex.fullmatch(r"\d+", "12345")
        assert result is not None
        assert result['matched'] == "12345"

    def test_fullmatch_partial_fails(self):
        """Test fullmatch fails if only partial match."""
        result = regex.fullmatch(r"\d+", "123abc")
        assert result is None


class TestSubstitution:
    """Test substitution functions."""

    def test_sub_simple(self):
        """Test basic substitution."""
        result = regex.sub(r"\d+", "X", "Phone: 123-456")
        assert result == "Phone: X-X"

    def test_sub_with_backrefs(self):
        """Test substitution with backreferences."""
        result = regex.sub(r"(\w+):(\d+)", r"\2-\1", "a:1 b:2")
        assert result == "1-a 2-b"

    def test_sub_count_limit(self):
        """Test substitution with count limit."""
        result = regex.sub(r"\d+", "X", "1 2 3 4", count=2)
        assert result == "X X 3 4"

    def test_subn_returns_count(self):
        """Test subn returns both result and count."""
        info = regex.subn(r"\d+", "X", "Phone: 123-456")
        assert info['result'] == "Phone: X-X"
        assert info['count'] == 2

    def test_subn_no_matches(self):
        """Test subn with no matches."""
        info = regex.subn(r"\d+", "X", "No numbers here")
        assert info['result'] == "No numbers here"
        assert info['count'] == 0


class TestSplitting:
    """Test split function."""

    def test_split_whitespace(self):
        """Test splitting on whitespace."""
        parts = regex.split(r"\s+", "Hello   World  Test")
        assert parts == ["Hello", "World", "Test"]

    def test_split_delimiter(self):
        """Test splitting on delimiter."""
        parts = regex.split(r"[,;]", "a,b;c,d")
        assert parts == ["a", "b", "c", "d"]

    def test_split_maxsplit(self):
        """Test split with maxsplit limit."""
        parts = regex.split(r"\s+", "a b c d e", maxsplit=2)
        assert parts == ["a", "b", "c d e"]

    def test_split_no_matches(self):
        """Test split with no matches returns original."""
        parts = regex.split(r"\d+", "abc")
        assert parts == ["abc"]


class TestCompilation:
    """Test pattern compilation and compiled pattern methods."""

    def test_compile_returns_info(self):
        """Test compile returns pattern info dict."""
        p = regex.compile(r"\d+")
        assert p['pattern'] == r"\d+"
        assert p['flags'] == 0

    def test_compile_with_flags(self):
        """Test compile with flags."""
        p = regex.compile(r"hello", regex.IGNORECASE)
        assert p['flags'] == regex.IGNORECASE

    def test_match_compiled(self):
        """Test matching with compiled pattern."""
        p = regex.compile(r"^Hello")
        result = regex.match_compiled(p, "Hello World")
        assert result is not None
        assert result['matched'] == "Hello"

    def test_search_compiled(self):
        """Test searching with compiled pattern."""
        p = regex.compile(r"World")
        result = regex.search_compiled(p, "Hello World")
        assert result is not None
        assert result['matched'] == "World"

    def test_groups_count(self):
        """Test getting groups count from compiled pattern."""
        p = regex.compile(r"(\w+):(\d+)")
        count = regex.groups_count(p)
        assert count == 2

    def test_group_names(self):
        """Test getting group names from compiled pattern."""
        p = regex.compile(r"(?P<word>\w+):(?P<num>\d+)")
        names = regex.group_names(p)
        assert set(names) == {"word", "num"}


class TestFlags:
    """Test regex flags."""

    def test_ignorecase_flag(self):
        """Test IGNORECASE flag."""
        result = regex.match(r"hello", "HELLO World", regex.IGNORECASE)
        assert result is not None
        assert result['matched'] == "HELLO"

    def test_multiline_flag(self):
        """Test MULTILINE flag with ^ and $."""
        text = "line1\nline2\nline3"
        results = regex.findall(r"^line\d", text, regex.MULTILINE)
        assert len(results) == 3

    def test_dotall_flag(self):
        """Test DOTALL flag makes . match newlines."""
        text = "Hello\nWorld"
        result = regex.search(r"Hello.World", text, regex.DOTALL)
        assert result is not None


class TestUtilities:
    """Test utility functions."""

    def test_escape_special_chars(self):
        """Test escaping special regex characters."""
        escaped = regex.escape("1 + 1 = 2")
        # Should escape + and =
        assert "+" in escaped or "\\" in escaped
        # Should be usable in regex
        result = regex.match(escaped, "1 + 1 = 2")
        assert result is not None

    def test_purge_clears_cache(self):
        """Test purge clears pattern cache."""
        # Compile some patterns
        p1 = regex.compile(r"\d+")
        p2 = regex.compile(r"\w+")

        # Purge cache
        regex.purge()

        # Should still work (will recompile)
        result = regex.match_compiled(p1, "123")
        assert result is not None


class TestNamedGroups:
    """Test named capturing groups."""

    def test_groupdict_basic(self):
        """Test accessing named groups via groupdict."""
        result = regex.match(r"(?P<first>\w+)\s+(?P<last>\w+)", "John Doe")
        assert result is not None
        assert result['groupdict']['first'] == "John"
        assert result['groupdict']['last'] == "Doe"

    def test_mixed_named_and_numbered(self):
        """Test mix of named and numbered groups."""
        result = regex.match(r"(?P<name>\w+):(\d+)", "test:123")
        assert result is not None
        assert result['groupdict']['name'] == "test"
        assert result['groups'] == ("test", "123")


class TestEdgeCases:
    """Test edge cases and error conditions."""

    def test_empty_pattern(self):
        """Test empty pattern matches empty string."""
        result = regex.match(r"", "anything")
        assert result is not None
        assert result['matched'] == ""

    def test_empty_string(self):
        """Test matching against empty string."""
        result = regex.match(r".*", "")
        assert result is not None
        assert result['matched'] == ""

    def test_no_matches_findall(self):
        """Test findall with no matches returns empty list."""
        results = regex.findall(r"\d+", "no numbers here")
        assert results == []

    def test_no_matches_finditer(self):
        """Test finditer with no matches returns empty list."""
        results = regex.finditer(r"\d+", "no numbers")
        assert results == []

    def test_unicode_support(self):
        """Test matching unicode characters."""
        result = regex.match(r"café", "café au lait")
        assert result is not None
        assert result['matched'] == "café"

    def test_very_long_string(self):
        """Test with very long string."""
        long_text = "word " * 10000
        results = regex.findall(r"\w+", long_text)
        assert len(results) == 10000


class TestRealWorldPatterns:
    """Test real-world regex patterns."""

    def test_email_pattern(self):
        """Test email validation pattern."""
        pattern = r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"
        result = regex.search(pattern, "Contact: user@example.com")
        assert result is not None
        assert result['matched'] == "user@example.com"

    def test_url_pattern(self):
        """Test URL extraction."""
        pattern = r"https?://[^\s]+"
        text = "Visit https://example.com for more info"
        result = regex.search(pattern, text)
        assert result is not None
        assert result['matched'] == "https://example.com"

    def test_phone_number_pattern(self):
        """Test phone number extraction."""
        pattern = r"\d{3}-\d{3}-\d{4}"
        result = regex.search(pattern, "Call 555-123-4567 now")
        assert result is not None
        assert result['matched'] == "555-123-4567"

    def test_ip_address_pattern(self):
        """Test IP address validation."""
        pattern = r"\b(?:\d{1,3}\.){3}\d{1,3}\b"
        result = regex.search(pattern, "Server IP: 192.168.1.1")
        assert result is not None
        assert result['matched'] == "192.168.1.1"

    def test_hex_color_pattern(self):
        """Test hex color code extraction."""
        pattern = r"#[0-9A-Fa-f]{6}\b"
        result = regex.search(pattern, "Color: #FF5733 is nice")
        assert result is not None
        assert result['matched'] == "#FF5733"


class TestComplexPatterns:
    """Test complex regex patterns and scenarios."""

    def test_nested_groups(self):
        """Test nested capturing groups."""
        pattern = r"((foo)(bar))"
        result = regex.match(pattern, "foobar")
        assert result is not None
        assert result['groups'] == ("foobar", "foo", "bar")

    def test_alternation(self):
        """Test alternation (OR) patterns."""
        pattern = r"cat|dog|bird"
        results = regex.findall(pattern, "I have a cat and a dog")
        assert results == ["cat", "dog"]

    def test_lookahead_assertion(self):
        """Test positive lookahead."""
        pattern = r"\w+(?=@)"
        result = regex.search(pattern, "user@example.com")
        assert result is not None
        assert result['matched'] == "user"

    def test_lookbehind_assertion(self):
        """Test positive lookbehind."""
        pattern = r"(?<=@)\w+"
        result = regex.search(pattern, "user@example.com")
        assert result is not None
        assert result['matched'] == "example"

    def test_non_capturing_group(self):
        """Test non-capturing groups."""
        pattern = r"(?:foo)(bar)"
        result = regex.match(pattern, "foobar")
        assert result is not None
        assert result['groups'] == ("bar",)  # Only capturing group

    def test_greedy_vs_lazy(self):
        """Test greedy vs lazy quantifiers."""
        text = "<tag>content</tag>"
        greedy = regex.search(r"<.*>", text)
        lazy = regex.search(r"<.*?>", text)

        assert greedy['matched'] == "<tag>content</tag>"
        assert lazy['matched'] == "<tag>"
