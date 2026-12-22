"""
EL Operator Standard Library Module

Function equivalents of Python's operators, backed by Python's operator
module. Useful as callbacks for functions like sorted(key=...),
functools.reduce, map, etc.
"""

import operator as _operator_module


def add(a, b):
    return _operator_module.add(a, b)


def sub(a, b):
    return _operator_module.sub(a, b)


def mul(a, b):
    return _operator_module.mul(a, b)


def truediv(a, b):
    return _operator_module.truediv(a, b)


def floordiv(a, b):
    return _operator_module.floordiv(a, b)


def mod(a, b):
    return _operator_module.mod(a, b)


def pow(a, b):
    return _operator_module.pow(a, b)


def neg(a):
    return _operator_module.neg(a)


def pos(a):
    return _operator_module.pos(a)


def abs(a):
    return _operator_module.abs(a)


def eq(a, b):
    return _operator_module.eq(a, b)


def ne(a, b):
    return _operator_module.ne(a, b)


def lt(a, b):
    return _operator_module.lt(a, b)


def le(a, b):
    return _operator_module.le(a, b)


def gt(a, b):
    return _operator_module.gt(a, b)


def ge(a, b):
    return _operator_module.ge(a, b)


def and_(a, b):
    return _operator_module.and_(a, b)


def or_(a, b):
    return _operator_module.or_(a, b)


def xor(a, b):
    return _operator_module.xor(a, b)


def not_(a):
    return _operator_module.not_(a)


def truth(a):
    return _operator_module.truth(a)


def is_(a, b):
    return _operator_module.is_(a, b)


def is_not(a, b):
    return _operator_module.is_not(a, b)


def contains(a, b):
    return _operator_module.contains(a, b)


def getitem(obj, key):
    return _operator_module.getitem(obj, key)


def setitem(obj, key, value):
    return _operator_module.setitem(obj, key, value)


def delitem(obj, key):
    return _operator_module.delitem(obj, key)


def concat(a, b):
    return _operator_module.concat(a, b)


def itemgetter(*items):
    return _operator_module.itemgetter(*items)


def attrgetter(*attrs):
    return _operator_module.attrgetter(*attrs)


__all__ = [
    'add', 'sub', 'mul', 'truediv', 'floordiv', 'mod', 'pow', 'neg', 'pos', 'abs',
    'eq', 'ne', 'lt', 'le', 'gt', 'ge',
    'and_', 'or_', 'xor', 'not_', 'truth',
    'is_', 'is_not', 'contains',
    'getitem', 'setitem', 'delitem', 'concat',
    'itemgetter', 'attrgetter',
]
