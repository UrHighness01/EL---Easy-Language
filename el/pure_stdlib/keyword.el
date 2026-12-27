# Pure EL keyword - drop-in for Python's keyword module (checking
# identifiers against Python's reserved words), built as a plain list
# of the real CPython 3.x keyword set rather than any EL-specific
# grammar introspection, since real Python code using this module is
# checking against *Python's* keywords, not EL's own.

kwlist = ["False", "None", "True", "and", "as", "assert", "async", "await",
          "break", "class", "continue", "def", "del", "elif", "else",
          "except", "finally", "for", "from", "global", "if", "import",
          "in", "is", "lambda", "nonlocal", "not", "or", "pass", "raise",
          "return", "try", "while", "with", "yield"]

softkwlist = ["_", "case", "match", "type"]

def iskeyword(s):
    return s in kwlist

def issoftkeyword(s):
    return s in softkwlist

__all__ = ['kwlist', 'softkwlist', 'iskeyword', 'issoftkeyword']
