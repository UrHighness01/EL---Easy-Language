"""
EL secrets Standard Library Module

Thin FFI wrapper around Python's real secrets module, for generating
cryptographically strong random numbers/tokens.
"""

import secrets as _secrets_module


def token_bytes(nbytes=None):
    return _secrets_module.token_bytes(nbytes)


def token_hex(nbytes=None):
    return _secrets_module.token_hex(nbytes)


def token_urlsafe(nbytes=None):
    return _secrets_module.token_urlsafe(nbytes)


def choice(seq):
    return _secrets_module.choice(seq)


def randbelow(n):
    return _secrets_module.randbelow(n)


def randbits(k):
    return _secrets_module.randbits(k)


def compare_digest(a, b):
    return _secrets_module.compare_digest(a, b)


def SystemRandom():
    return _secrets_module.SystemRandom()


# Tagged with the real type it constructs, matching el/stdlib/
# datetime.py's date/datetime convention - lets isinstance()/
# issubclass() see the real type through this wrapper instead of
# raising "arg 2 must be a class or tuple of classes".
SystemRandom._python_type = _secrets_module.SystemRandom  # type: ignore[attr-defined]


DEFAULT_ENTROPY = _secrets_module.DEFAULT_ENTROPY


__all__ = [
    'token_bytes', 'token_hex', 'token_urlsafe',
    'choice', 'randbelow', 'randbits', 'compare_digest', 'SystemRandom',
    'DEFAULT_ENTROPY',
]
