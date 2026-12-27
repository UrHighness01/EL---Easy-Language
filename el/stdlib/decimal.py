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

DecimalException = _decimal_module.DecimalException
Clamped = _decimal_module.Clamped
ConversionSyntax = _decimal_module.ConversionSyntax
DivisionImpossible = _decimal_module.DivisionImpossible
DivisionUndefined = _decimal_module.DivisionUndefined
Inexact = _decimal_module.Inexact
InvalidContext = _decimal_module.InvalidContext
Rounded = _decimal_module.Rounded
Subnormal = _decimal_module.Subnormal
FloatOperation = _decimal_module.FloatOperation

BasicContext = _decimal_module.BasicContext
DefaultContext = _decimal_module.DefaultContext
ExtendedContext = _decimal_module.ExtendedContext

MAX_PREC = _decimal_module.MAX_PREC
MAX_EMAX = _decimal_module.MAX_EMAX
MIN_EMIN = _decimal_module.MIN_EMIN
MIN_ETINY = _decimal_module.MIN_ETINY
HAVE_THREADS = _decimal_module.HAVE_THREADS
HAVE_CONTEXTVAR = _decimal_module.HAVE_CONTEXTVAR
DecimalTuple = _decimal_module.DecimalTuple
if hasattr(_decimal_module, 'IEEEContext'):
    IEEEContext = _decimal_module.IEEEContext
if hasattr(_decimal_module, 'IEEE_CONTEXT_MAX_BITS'):
    IEEE_CONTEXT_MAX_BITS = _decimal_module.IEEE_CONTEXT_MAX_BITS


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
    'DecimalException', 'Clamped', 'ConversionSyntax', 'DivisionImpossible',
    'DivisionUndefined', 'Inexact', 'InvalidContext', 'Rounded', 'Subnormal',
    'FloatOperation', 'BasicContext', 'DefaultContext', 'ExtendedContext',
    'MAX_PREC', 'MAX_EMAX', 'MIN_EMIN', 'MIN_ETINY', 'HAVE_THREADS',
    'HAVE_CONTEXTVAR', 'DecimalTuple',
    'getcontext', 'setcontext', 'localcontext',
]

if hasattr(_decimal_module, 'IEEEContext'):
    __all__.append('IEEEContext')
if hasattr(_decimal_module, 'IEEE_CONTEXT_MAX_BITS'):
    __all__.append('IEEE_CONTEXT_MAX_BITS')
