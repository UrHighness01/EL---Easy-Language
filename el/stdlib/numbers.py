"""
EL numbers Standard Library Module

Thin FFI wrapper around Python's real numbers module (the numeric tower
ABCs: Number, Complex, Real, Rational, Integral), usable with
isinstance()/issubclass().
"""

import numbers as _numbers_module

Number = _numbers_module.Number
Complex = _numbers_module.Complex
Real = _numbers_module.Real
Rational = _numbers_module.Rational
Integral = _numbers_module.Integral

__all__ = ['Number', 'Complex', 'Real', 'Rational', 'Integral']
