"""
EL Regular Expressions Standard Library Module

Provides regular expression matching operations via Python's re module.
Supports pattern compilation, searching, matching, and substitution.

Examples:
    import re

    # Simple matching
    match = re.match(r"\\d+", "123abc")
    if match:
        print(match.group())  # "123"

    # Search in string
    result = re.search(r"world", "hello world")
    if result:
        print("Found at:", result.span())

    # Find all matches
    numbers = re.findall(r"\\d+", "There are 3 apples and 5 oranges")
    print(numbers)  # ['3', '5']

    # Substitution
    text = re.sub(r"\\d+", "X", "Room 101 and 202")
    print(text)  # "Room X and X"

    # Split by pattern
    words = re.split(r"\\s+", "hello   world  test")
    print(words)  # ['hello', 'world', 'test']

    # Compile for reuse
    pattern = re.compile(r"\\w+@\\w+\\.\\w+")
    emails = pattern.findall("Contact: alice@example.com or bob@test.org")
"""

import re as _re_module

# Injected by the EL module loader when available (see functools.py for
# the same pattern), needed to call an EL-native `repl` callback in
# sub()/subn() with EL's (interp, args) calling convention.
_interp_ref = None


def _is_el_callable(f):
    type_name = type(f).__name__
    return type_name in ('Function', 'AsyncFunction', 'GeneratorFunction',
                          'BuiltinFunction', 'PythonFunction', 'PythonMethod')


def _wrap_repl(repl):
    if repl is None or not _is_el_callable(repl) or _interp_ref is None:
        return repl

    def wrapped(*args):
        return repl(_interp_ref, list(args))
    return wrapped

class _ELPattern:
    """Thin wrapper around a compiled re.Pattern.

    compile() previously returned the raw re.Pattern, whose own
    sub()/subn() accept a callable `repl` but call it directly as a
    plain Python function - an EL Function used as `repl` crashed with
    "Function.__call__() missing 1 required positional argument:
    'args'", since the module-level re.sub()/re.subn() wrap EL
    callbacks via _wrap_repl() but the compiled-pattern methods
    bypassed that entirely.
    """

    def __init__(self, pattern):
        self._pattern = pattern

    @property
    def pattern(self):
        return self._pattern.pattern

    @property
    def flags(self):
        return self._pattern.flags

    @property
    def groups(self):
        return self._pattern.groups

    @property
    def groupindex(self):
        return self._pattern.groupindex

    def sub(self, repl, string, count=0):
        return self._pattern.sub(_wrap_repl(repl), string, count)

    def subn(self, repl, string, count=0):
        return self._pattern.subn(_wrap_repl(repl), string, count)

    def __getattr__(self, name):
        return getattr(self._pattern, name)


def _unwrap_pattern(pattern):
    if isinstance(pattern, _ELPattern):
        return pattern._pattern
    return pattern


def compile(pattern, flags=0):
    """
    Compile a regular expression pattern into a pattern object.

    Args:
        pattern: Regular expression string
        flags: Optional regex flags (e.g., re.IGNORECASE)

    Returns:
        Compiled pattern object

    Example:
        pattern = re.compile(r"\\d+")
        match = pattern.search("abc123def")
    """
    return _ELPattern(_re_module.compile(pattern, flags))

def search(pattern, string, flags=0):
    """
    Scan through string looking for first location where pattern matches.

    Args:
        pattern: Regular expression string
        string: String to search
        flags: Optional regex flags

    Returns:
        Match object if found, None otherwise

    Example:
        match = re.search(r"world", "hello world")
        if match:
            print(match.group())  # "world"
    """
    return _re_module.search(_unwrap_pattern(pattern), string, flags)

def match(pattern, string, flags=0):
    """
    Try to match pattern at the beginning of string.

    Args:
        pattern: Regular expression string
        string: String to match
        flags: Optional regex flags

    Returns:
        Match object if pattern matches at start, None otherwise

    Example:
        match = re.match(r"\\d+", "123abc")
        if match:
            print(match.group())  # "123"
    """
    return _re_module.match(_unwrap_pattern(pattern), string, flags)

def fullmatch(pattern, string, flags=0):
    """
    Try to match pattern against entire string.

    Args:
        pattern: Regular expression string
        string: String to match
        flags: Optional regex flags

    Returns:
        Match object if pattern matches entire string, None otherwise

    Example:
        match = re.fullmatch(r"\\d+", "123")
        print(match is not None)  # True
    """
    return _re_module.fullmatch(_unwrap_pattern(pattern), string, flags)

def split(pattern, string, maxsplit=0, flags=0):
    """
    Split string by occurrences of pattern.

    Args:
        pattern: Regular expression string
        string: String to split
        maxsplit: Maximum number of splits (0 = unlimited)
        flags: Optional regex flags

    Returns:
        List of strings

    Example:
        words = re.split(r"\\s+", "hello   world")
        print(words)  # ['hello', 'world']
    """
    return _re_module.split(_unwrap_pattern(pattern), string, maxsplit, flags)

def findall(pattern, string, flags=0):
    """
    Return all non-overlapping matches of pattern in string.

    Args:
        pattern: Regular expression string
        string: String to search
        flags: Optional regex flags

    Returns:
        List of matching strings

    Example:
        numbers = re.findall(r"\\d+", "abc123def456")
        print(numbers)  # ['123', '456']
    """
    return _re_module.findall(_unwrap_pattern(pattern), string, flags)

def finditer(pattern, string, flags=0):
    """
    Return iterator yielding match objects for all matches.

    Args:
        pattern: Regular expression string
        string: String to search
        flags: Optional regex flags

    Returns:
        Iterator of match objects

    Example:
        for match in re.finditer(r"\\d+", "abc123def456"):
            print(match.group())  # "123", then "456"
    """
    return _re_module.finditer(_unwrap_pattern(pattern), string, flags)

def sub(pattern, repl, string, count=0, flags=0):
    """
    Replace occurrences of pattern in string with replacement.

    Args:
        pattern: Regular expression string
        repl: Replacement string or function
        string: String to process
        count: Maximum number of replacements (0 = unlimited)
        flags: Optional regex flags

    Returns:
        Modified string

    Example:
        text = re.sub(r"\\d+", "X", "Room 101")
        print(text)  # "Room X"
    """
    return _re_module.sub(_unwrap_pattern(pattern), _wrap_repl(repl), string, count, flags)

def subn(pattern, repl, string, count=0, flags=0):
    """
    Same as sub() but also returns number of substitutions made.

    Args:
        pattern: Regular expression string
        repl: Replacement string or function
        string: String to process
        count: Maximum number of replacements (0 = unlimited)
        flags: Optional regex flags

    Returns:
        Tuple of (modified_string, num_replacements)

    Example:
        text, n = re.subn(r"\\d+", "X", "Room 101 and 202")
        print(text, n)  # "Room X and X" 2
    """
    return _re_module.subn(_unwrap_pattern(pattern), _wrap_repl(repl), string, count, flags)

def escape(pattern):
    """
    Escape special characters in pattern.

    Args:
        pattern: String to escape

    Returns:
        String with regex metacharacters escaped

    Example:
        escaped = re.escape("example.com")
        print(escaped)  # "example\\.com"
    """
    return _re_module.escape(pattern)

# Flags
IGNORECASE = _re_module.IGNORECASE
I = _re_module.I
MULTILINE = _re_module.MULTILINE
M = _re_module.M
DOTALL = _re_module.DOTALL
S = _re_module.S
VERBOSE = _re_module.VERBOSE
X = _re_module.X
ASCII = _re_module.ASCII
A = _re_module.A

__all__ = [
    'compile', 'search', 'match', 'fullmatch', 'split',
    'findall', 'finditer', 'sub', 'subn', 'escape',
    'IGNORECASE', 'I', 'MULTILINE', 'M', 'DOTALL', 'S',
    'VERBOSE', 'X', 'ASCII', 'A'
]
