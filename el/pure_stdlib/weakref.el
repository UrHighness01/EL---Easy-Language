# Pure EL weakref - a simplified stand-in for Python's weakref module.
#
# EL's tree-walking interpreter has no access to the host's real garbage
# collector, so a true weak reference (one that lets its referent be
# collected and then reports null) isn't implementable. This module
# keeps the common, portable usage pattern working - ref(obj)() returns
# obj, proxy(obj) forwards attribute access/calls to obj - but the
# referent is always kept alive for as long as the ref/proxy object is,
# unlike real weakref semantics.

class ref:
    def __init__(obj, callback=null):
        self._obj = obj
        self._callback = callback
    def __call__():
        return self._obj
    def __eq__(other):
        if isinstance(other, ref):
            return self._obj is other._obj
        return NotImplemented
    def __hash__():
        return hash(id(self._obj))
    def __repr__():
        return "<weakref at " + str(id(self)) + "; to '" + str(type(self._obj)) + "'>"

class proxy:
    def __init__(obj):
        self._obj = obj
    def __getattr__(name):
        return getattr(self._obj, name)
    def __repr__():
        return repr(self._obj)
    def __str__():
        return str(self._obj)
    def __eq__(other):
        if isinstance(other, proxy):
            return self._obj == other._obj
        return self._obj == other
    def __bool__():
        return bool(self._obj)

class WeakValueDictionary:
    def __init__():
        self._data = {}
    def __setitem__(key, value):
        self._data[key] = value
    def __getitem__(key):
        return self._data[key]
    def __delitem__(key):
        del self._data[key]
    def __contains__(key):
        return key in self._data
    def __len__():
        return len(self._data)
    def __iter__():
        return iter(self._data)
    def get(key, default=null):
        return self._data.get(key, default)
    def keys():
        return self._data.keys()
    def values():
        return self._data.values()
    def items():
        return self._data.items()

class WeakKeyDictionary(WeakValueDictionary):
    pass

class WeakSet:
    def __init__(items=null):
        self._data = set()
        if items is not null:
            for item in items:
                self._data.add(item)
    def add(item):
        self._data.add(item)
    def discard(item):
        self._data.discard(item)
    def __contains__(item):
        return item in self._data
    def __len__():
        return len(self._data)
    def __iter__():
        return iter(self._data)

def getweakrefcount(obj):
    return 0

__all__ = ['ref', 'proxy', 'WeakValueDictionary', 'WeakKeyDictionary', 'WeakSet', 'getweakrefcount']
