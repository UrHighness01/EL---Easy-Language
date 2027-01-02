"""
EL Difflib Standard Library Module

Sequence comparison helpers, backed by Python's difflib. All public
functions here take plain sequences of strings - no EL callables are
involved, so they can delegate straight to the real module.
"""

import difflib as _difflib_module


def get_close_matches(word, possibilities, n=3, cutoff=0.6):
    """Return a list of the best "good enough" matches for word."""
    return _difflib_module.get_close_matches(word, possibilities, n, cutoff)


def unified_diff(a, b, fromfile='', tofile='', fromfiledate='',
                  tofiledate='', n=3, lineterm='\n'):
    """Compare two sequences of lines; return a unified diff as a list of lines."""
    return list(_difflib_module.unified_diff(
        a, b, fromfile=fromfile, tofile=tofile,
        fromfiledate=fromfiledate, tofiledate=tofiledate,
        n=n, lineterm=lineterm))


def context_diff(a, b, fromfile='', tofile='', fromfiledate='',
                  tofiledate='', n=3, lineterm='\n'):
    """Compare two sequences of lines; return a context diff as a list of lines."""
    return list(_difflib_module.context_diff(
        a, b, fromfile=fromfile, tofile=tofile,
        fromfiledate=fromfiledate, tofiledate=tofiledate,
        n=n, lineterm=lineterm))


def ndiff(a, b):
    """Compare two sequences of lines; return a human-readable delta as a list of lines."""
    return list(_difflib_module.ndiff(a, b))


def SequenceMatcher(isjunk=None, a='', b='', autojunk=True):
    """Return a difflib.SequenceMatcher for comparing a and b."""
    return _difflib_module.SequenceMatcher(isjunk, a, b, autojunk)


# Tagged with the real type each constructs, matching el/stdlib/
# datetime.py's date/datetime convention - lets isinstance()/
# issubclass() see the real type through the wrapper instead of
# raising "arg 2 must be a class or tuple of classes".
SequenceMatcher._python_type = _difflib_module.SequenceMatcher  # type: ignore[attr-defined]


def ratio(a, b):
    """Return a similarity ratio (0.0-1.0) between two sequences."""
    return _difflib_module.SequenceMatcher(None, a, b).ratio()


def Differ(linejunk=None, charjunk=None):
    """Return a difflib.Differ for human-readable line-by-line diffs."""
    return _difflib_module.Differ(linejunk, charjunk)


Differ._python_type = _difflib_module.Differ  # type: ignore[attr-defined]


def IS_LINE_JUNK(line, pat=None):
    """True for a line that's "junk" for diffing purposes (blank or comment-only)."""
    if pat is None:
        return _difflib_module.IS_LINE_JUNK(line)
    return _difflib_module.IS_LINE_JUNK(line, pat)


def IS_CHARACTER_JUNK(ch, ws=' \t'):
    """True for a character that's "junk" for diffing purposes (whitespace)."""
    return _difflib_module.IS_CHARACTER_JUNK(ch, ws)


def restore(sequence, which):
    """Return one of the two sequences that generated a delta."""
    return list(_difflib_module.restore(sequence, which))


def diff_bytes(dfunc, a, b, fromfile=b'', tofile=b'',
                fromfiledate=b'', tofiledate=b'', n=3, lineterm=b'\n'):
    """Compare byte sequences, decoding/re-encoding around a text-based diff function."""
    return list(_difflib_module.diff_bytes(
        dfunc, a, b, fromfile=fromfile, tofile=tofile,
        fromfiledate=fromfiledate, tofiledate=tofiledate,
        n=n, lineterm=lineterm))


Match = _difflib_module.Match
HtmlDiff = _difflib_module.HtmlDiff


__all__ = [
    'get_close_matches',
    'unified_diff',
    'context_diff',
    'ndiff',
    'SequenceMatcher',
    'Differ',
    'ratio',
    'IS_LINE_JUNK',
    'IS_CHARACTER_JUNK',
    'restore',
    'diff_bytes',
    'Match',
    'HtmlDiff',
]
