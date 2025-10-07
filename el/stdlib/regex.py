r"""
regex - Regular Expression Module for EL Language

Provides pattern matching and text manipulation using regular expressions.
This module wraps Python's `re` module for use in EL programs.

Categories:
- Pattern matching: match(), search(), findall(), finditer()
- Substitution: sub(), subn()
- Splitting: split()
- Compilation: compile()
- Pattern info: escape(), pattern(), flags()

Example usage in EL:
    from regex import match, search, findall, sub

    # Basic matching
    result = match("^Hello", "Hello World")
    if result:
        print("Match found!")

    # Find all occurrences
    words = findall(r"\w+", "Hello, World!")

    # Substitution
    text = sub(r"\d+", "X", "Phone: 123-456-7890")
"""

import re
from typing import Any, Dict, List, Optional, Pattern, Match, Iterator, Tuple, Union


# ============================================================================
# Constants - Regex Flags
# ============================================================================

IGNORECASE = re.IGNORECASE  # Case-insensitive matching
MULTILINE = re.MULTILINE    # ^ and $ match line boundaries
DOTALL = re.DOTALL          # . matches newlines
VERBOSE = re.VERBOSE        # Allow comments and whitespace in pattern
ASCII = re.ASCII            # ASCII-only matching
LOCALE = re.LOCALE          # Locale-aware matching


# ============================================================================
# Pattern Matching Functions
# ============================================================================

def match(pattern: str, string: str, flags: int = 0) -> Optional[Dict[str, Any]]:
    r"""
    Match pattern at the beginning of string.

    Args:
        pattern: Regular expression pattern
        string: String to search
        flags: Optional regex flags (IGNORECASE, MULTILINE, etc.)

    Returns:
        Dict with match info if found, None otherwise
        Dict keys: 'matched', 'groups', 'span', 'string'

    Example:
        result = match(r"^Hello", "Hello World")
        if result:
            print(result['matched'])  # "Hello"
    """
    m = re.match(pattern, string, flags)
    if m is None:
        return None

    return {
        'matched': m.group(0),
        'groups': m.groups(),
        'groupdict': m.groupdict(),
        'span': m.span(),
        'string': string,
        'start': m.start(),
        'end': m.end()
    }


def search(pattern: str, string: str, flags: int = 0) -> Optional[Dict[str, Any]]:
    r"""
    Search for pattern anywhere in string.

    Args:
        pattern: Regular expression pattern
        string: String to search
        flags: Optional regex flags

    Returns:
        Dict with match info if found, None otherwise

    Example:
        result = search(r"World", "Hello World")
        if result:
            print(result['matched'])  # "World"
    """
    m = re.search(pattern, string, flags)
    if m is None:
        return None

    return {
        'matched': m.group(0),
        'groups': m.groups(),
        'groupdict': m.groupdict(),
        'span': m.span(),
        'string': string,
        'start': m.start(),
        'end': m.end()
    }


def findall(pattern: str, string: str, flags: int = 0) -> List[Any]:
    r"""
    Find all non-overlapping matches of pattern in string.

    Args:
        pattern: Regular expression pattern
        string: String to search
        flags: Optional regex flags

    Returns:
        List of matched strings (or tuples if pattern has groups)

    Example:
        words = findall(r"\w+", "Hello, World!")
        # Returns: ["Hello", "World"]
    """
    return re.findall(pattern, string, flags)


def finditer(pattern: str, string: str, flags: int = 0) -> List[Dict[str, Any]]:
    r"""
    Find all matches and return iterator of match dicts.

    Args:
        pattern: Regular expression pattern
        string: String to search
        flags: Optional regex flags

    Returns:
        List of match dicts (similar to match() return value)

    Example:
        matches = finditer(r"\d+", "Phone: 123 and 456")
        for m in matches:
            print(m['matched'])  # "123", then "456"
    """
    results = []
    for m in re.finditer(pattern, string, flags):
        results.append({
            'matched': m.group(0),
            'groups': m.groups(),
            'groupdict': m.groupdict(),
            'span': m.span(),
            'string': string,
            'start': m.start(),
            'end': m.end()
        })
    return results


# ============================================================================
# Substitution Functions
# ============================================================================

def sub(pattern: str, repl: str, string: str, count: int = 0, flags: int = 0) -> str:
    r"""
    Replace occurrences of pattern with repl in string.

    Args:
        pattern: Regular expression pattern to match
        repl: Replacement string (can include \\1, \\2 for groups)
        string: String to perform substitution on
        count: Maximum number of replacements (0 = all)
        flags: Optional regex flags

    Returns:
        String with replacements made

    Example:
        result = sub(r"\d+", "X", "Phone: 123-456")
        # Returns: "Phone: X-X"
    """
    return re.sub(pattern, repl, string, count=count, flags=flags)


def subn(pattern: str, repl: str, string: str, count: int = 0, flags: int = 0) -> Dict[str, Any]:
    r"""
    Replace occurrences and return both result and count.

    Args:
        pattern: Regular expression pattern
        repl: Replacement string
        string: String to perform substitution on
        count: Maximum number of replacements (0 = all)
        flags: Optional regex flags

    Returns:
        Dict with 'result' (modified string) and 'count' (number of replacements)

    Example:
        info = subn(r"\d+", "X", "Phone: 123-456")
        print(info['result'])  # "Phone: X-X"
        print(info['count'])   # 2
    """
    result, n = re.subn(pattern, repl, string, count=count, flags=flags)
    return {'result': result, 'count': n}


# ============================================================================
# Splitting Functions
# ============================================================================

def split(pattern: str, string: str, maxsplit: int = 0, flags: int = 0) -> List[str]:
    r"""
    Split string by occurrences of pattern.

    Args:
        pattern: Regular expression pattern to split on
        string: String to split
        maxsplit: Maximum number of splits (0 = all)
        flags: Optional regex flags

    Returns:
        List of substrings

    Example:
        parts = split(r"\s+", "Hello   World  Test")
        # Returns: ["Hello", "World", "Test"]
    """
    return re.split(pattern, string, maxsplit=maxsplit, flags=flags)


# ============================================================================
# Pattern Compilation and Info
# ============================================================================

# Cache for compiled patterns
_pattern_cache: Dict[str, Pattern[str]] = {}


def compile(pattern: str, flags: int = 0) -> Dict[str, Any]:
    r"""
    Compile a regular expression pattern for reuse.

    Args:
        pattern: Regular expression pattern
        flags: Optional regex flags

    Returns:
        Dict containing pattern info (pattern string, flags)
        Note: Actual compiled pattern is cached internally

    Example:
        p = compile(r"\d+")
        # Use with match_compiled(), search_compiled(), etc.
    """
    cache_key = f"{pattern}:{flags}"
    if cache_key not in _pattern_cache:
        _pattern_cache[cache_key] = re.compile(pattern, flags)

    return {
        'pattern': pattern,
        'flags': flags,
        'groups': _pattern_cache[cache_key].groups,
        'groupindex': dict(_pattern_cache[cache_key].groupindex)
    }


def escape(pattern: str) -> str:
    r"""
    Escape special characters in pattern.

    Args:
        pattern: String that might contain special regex characters

    Returns:
        Escaped string safe to use in regex

    Example:
        escaped = escape("1 + 1 = 2")
        # Returns: "1\\ \\+\\ 1\\ =\\ 2"
    """
    return re.escape(pattern)


def purge() -> None:
    r"""
    Clear the internal regex cache.

    This function clears both the module's pattern cache and
    Python's internal regex cache.

    Example:
        purge()  # Free up memory
    """
    _pattern_cache.clear()
    re.purge()


# ============================================================================
# Compiled Pattern Methods
# ============================================================================

def match_compiled(pattern_info: Dict[str, Any], string: str) -> Optional[Dict[str, Any]]:
    r"""
    Match using a previously compiled pattern.

    Args:
        pattern_info: Dict returned from compile()
        string: String to search

    Returns:
        Match dict if found, None otherwise

    Example:
        p = compile(r"^Hello")
        result = match_compiled(p, "Hello World")
    """
    cache_key = f"{pattern_info['pattern']}:{pattern_info['flags']}"
    pattern_obj = _pattern_cache.get(cache_key)

    if pattern_obj is None:
        # Recompile if not in cache
        pattern_obj = re.compile(pattern_info['pattern'], pattern_info['flags'])
        _pattern_cache[cache_key] = pattern_obj

    m = pattern_obj.match(string)
    if m is None:
        return None

    return {
        'matched': m.group(0),
        'groups': m.groups(),
        'groupdict': m.groupdict(),
        'span': m.span(),
        'string': string,
        'start': m.start(),
        'end': m.end()
    }


def search_compiled(pattern_info: Dict[str, Any], string: str) -> Optional[Dict[str, Any]]:
    r"""
    Search using a previously compiled pattern.

    Args:
        pattern_info: Dict returned from compile()
        string: String to search

    Returns:
        Match dict if found, None otherwise

    Example:
        p = compile(r"World")
        result = search_compiled(p, "Hello World")
    """
    cache_key = f"{pattern_info['pattern']}:{pattern_info['flags']}"
    pattern_obj = _pattern_cache.get(cache_key)

    if pattern_obj is None:
        pattern_obj = re.compile(pattern_info['pattern'], pattern_info['flags'])
        _pattern_cache[cache_key] = pattern_obj

    m = pattern_obj.search(string)
    if m is None:
        return None

    return {
        'matched': m.group(0),
        'groups': m.groups(),
        'groupdict': m.groupdict(),
        'span': m.span(),
        'string': string,
        'start': m.start(),
        'end': m.end()
    }


def fullmatch(pattern: str, string: str, flags: int = 0) -> Optional[Dict[str, Any]]:
    r"""
    Match pattern against entire string (must match from start to end).

    Args:
        pattern: Regular expression pattern
        string: String to match
        flags: Optional regex flags

    Returns:
        Match dict if entire string matches, None otherwise

    Example:
        result = fullmatch(r"\d+", "12345")  # Matches
        result2 = fullmatch(r"\d+", "123abc")  # None (doesn't match entire string)
    """
    m = re.fullmatch(pattern, string, flags)
    if m is None:
        return None

    return {
        'matched': m.group(0),
        'groups': m.groups(),
        'groupdict': m.groupdict(),
        'span': m.span(),
        'string': string,
        'start': m.start(),
        'end': m.end()
    }


# ============================================================================
# Utility Functions
# ============================================================================

def groups_count(pattern_info: Dict[str, Any]) -> int:
    r"""
    Get number of capturing groups in compiled pattern.

    Args:
        pattern_info: Dict returned from compile()

    Returns:
        Number of capturing groups

    Example:
        p = compile(r"(\w+):(\d+)")
        count = groups_count(p)  # Returns: 2
    """
    return pattern_info['groups']


def group_names(pattern_info: Dict[str, Any]) -> List[str]:
    r"""
    Get names of named capturing groups in compiled pattern.

    Args:
        pattern_info: Dict returned from compile()

    Returns:
        List of group names

    Example:
        p = compile(r"(?P<word>\w+):(?P<num>\d+)")
        names = group_names(p)  # Returns: ["word", "num"]
    """
    return list(pattern_info['groupindex'].keys())


# Export all public functions
__all__ = [
    # Constants
    'IGNORECASE', 'MULTILINE', 'DOTALL', 'VERBOSE', 'ASCII', 'LOCALE',
    # Pattern matching
    'match', 'search', 'findall', 'finditer', 'fullmatch',
    # Substitution
    'sub', 'subn',
    # Splitting
    'split',
    # Compilation
    'compile', 'match_compiled', 'search_compiled',
    # Utilities
    'escape', 'purge', 'groups_count', 'group_names'
]
