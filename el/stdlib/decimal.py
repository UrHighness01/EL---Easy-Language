"""
EL decimal Standard Library Module

Thin FFI wrapper exposing Python's real decimal.Decimal and getcontext,
for exact decimal floating-point arithmetic.
"""

import decimal as _decimal_module

Decimal = _decimal_module.Decimal
Context = _decimal_module.Context
InvalidOperation = _decimal_module.InvalidOperation
DivisionByZero = _decimal_module.DivisionByZero
Overflow = _decimal_module.Overflow
Underflow = _decimal_module.Underflow
ROUND_CEILING = _decimal_module.ROUND_CEILING
ROUND_DOWN = _decimal_module.ROUND_DOWN
ROUND_FLOOR = _decimal_module.ROUND_FLOOR
ROUND_HALF_DOWN = _decimal_module.ROUND_HALF_DOWN
ROUND_HALF_EVEN = _decimal_module.ROUND_HALF_EVEN
ROUND_HALF_UP = _decimal_module.ROUND_HALF_UP
ROUND_UP = _decimal_module.ROUND_UP
ROUND_05UP = _decimal_module.ROUND_05UP


def getcontext():
    return _decimal_module.getcontext()


def setcontext(context):
    return _decimal_module.setcontext(context)


def localcontext(ctx=None):
    if ctx is None:
        return _decimal_module.localcontext()
    return _decimal_module.localcontext(ctx)


__all__ = [
    'Decimal', 'Context', 'InvalidOperation', 'DivisionByZero', 'Overflow', 'Underflow',
    'ROUND_CEILING', 'ROUND_DOWN', 'ROUND_FLOOR', 'ROUND_HALF_DOWN', 'ROUND_HALF_EVEN',
    'ROUND_HALF_UP', 'ROUND_UP', 'ROUND_05UP',
    'getcontext', 'setcontext', 'localcontext',
]
