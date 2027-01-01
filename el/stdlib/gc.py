"""EL gc Standard Library Module

Thin FFI wrapper around Python's real gc module (cyclic garbage
collector control/introspection).
"""

import gc as _gc_module


def collect(generation=2):
    return _gc_module.collect(generation)


def disable():
    _gc_module.disable()


def enable():
    _gc_module.enable()


def isenabled():
    return _gc_module.isenabled()


def get_count():
    return _gc_module.get_count()


def get_threshold():
    return _gc_module.get_threshold()


def set_threshold(threshold0, threshold1=None, threshold2=None):
    args = [threshold0]
    if threshold1 is not None:
        args.append(threshold1)
    if threshold2 is not None:
        args.append(threshold2)
    _gc_module.set_threshold(*args)


def get_objects(generation=None):
    if generation is None:
        return _gc_module.get_objects()
    return _gc_module.get_objects(generation)


def get_referrers(*objs):
    return _gc_module.get_referrers(*objs)


def get_referents(*objs):
    return _gc_module.get_referents(*objs)


def is_tracked(obj):
    return _gc_module.is_tracked(obj)


def is_finalized(obj):
    return _gc_module.is_finalized(obj)


def freeze():
    _gc_module.freeze()


def unfreeze():
    _gc_module.unfreeze()


def get_freeze_count():
    return _gc_module.get_freeze_count()


def set_debug(flags):
    _gc_module.set_debug(flags)


def get_debug():
    return _gc_module.get_debug()


DEBUG_STATS = _gc_module.DEBUG_STATS
DEBUG_COLLECTABLE = _gc_module.DEBUG_COLLECTABLE
DEBUG_UNCOLLECTABLE = _gc_module.DEBUG_UNCOLLECTABLE
DEBUG_SAVEALL = _gc_module.DEBUG_SAVEALL
DEBUG_LEAK = _gc_module.DEBUG_LEAK

__all__ = [
    'collect', 'disable', 'enable', 'isenabled', 'get_count',
    'get_threshold', 'set_threshold', 'get_objects', 'get_referrers',
    'get_referents', 'is_tracked', 'is_finalized', 'freeze', 'unfreeze',
    'get_freeze_count', 'set_debug', 'get_debug',
    'DEBUG_STATS', 'DEBUG_COLLECTABLE', 'DEBUG_UNCOLLECTABLE',
    'DEBUG_SAVEALL', 'DEBUG_LEAK',
]
