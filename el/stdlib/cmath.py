"""
EL cmath Standard Library Module

Thin FFI wrapper around Python's real cmath module, providing
complex-number math functions matching Python's actual API.
"""

import cmath as _cmath_module


# Constants
pi = _cmath_module.pi
e = _cmath_module.e
tau = _cmath_module.tau
inf = _cmath_module.inf
nan = _cmath_module.nan
infj = _cmath_module.infj
nanj = _cmath_module.nanj


def sqrt(z):
    return _cmath_module.sqrt(z)


def exp(z):
    return _cmath_module.exp(z)


def log(z, base=None):
    if base is None:
        return _cmath_module.log(z)
    return _cmath_module.log(z, base)


def log10(z):
    return _cmath_module.log10(z)


def phase(z):
    return _cmath_module.phase(z)


def polar(z):
    return _cmath_module.polar(z)


def rect(r, phi):
    return _cmath_module.rect(r, phi)


def sin(z):
    return _cmath_module.sin(z)


def cos(z):
    return _cmath_module.cos(z)


def tan(z):
    return _cmath_module.tan(z)


def asin(z):
    return _cmath_module.asin(z)


def acos(z):
    return _cmath_module.acos(z)


def atan(z):
    return _cmath_module.atan(z)


def sinh(z):
    return _cmath_module.sinh(z)


def cosh(z):
    return _cmath_module.cosh(z)


def tanh(z):
    return _cmath_module.tanh(z)


def asinh(z):
    return _cmath_module.asinh(z)


def acosh(z):
    return _cmath_module.acosh(z)


def atanh(z):
    return _cmath_module.atanh(z)


def isfinite(z):
    return _cmath_module.isfinite(z)


def isinf(z):
    return _cmath_module.isinf(z)


def isnan(z):
    return _cmath_module.isnan(z)


def isclose(a, b, rel_tol=1e-09, abs_tol=0.0):
    return _cmath_module.isclose(a, b, rel_tol=rel_tol, abs_tol=abs_tol)


__all__ = [
    'pi', 'e', 'tau', 'inf', 'nan', 'infj', 'nanj',
    'sqrt', 'exp', 'log', 'log10', 'phase', 'polar', 'rect',
    'sin', 'cos', 'tan', 'asin', 'acos', 'atan',
    'sinh', 'cosh', 'tanh', 'asinh', 'acosh', 'atanh',
    'isfinite', 'isinf', 'isnan', 'isclose',
]
