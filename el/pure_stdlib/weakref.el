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
    def clear():
        self._data.clear()
    def pop(key, default=null):
        if default is null:
            return self._data.pop(key)
        return self._data.pop(key, default)
    def popitem():
        return self._data.popitem()
    def setdefault(key, default=null):
        return self._data.setdefault(key, default)
    def update(other=null):
        if other is null:
            return null
        if hasattr(other, "items"):
            for k, v in other.items():
                self._data[k] = v
        else:
            for k, v in other:
                self._data[k] = v
    def copy():
        new = self.__class__()
        new._data = self._data.copy()
        return new
    def __repr__():
        return "<WeakValueDictionary at " + str(id(self)) + ">"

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
    def remove(item):
        self._data.remove(item)
    def pop():
        return self._data.pop()
    def clear():
        self._data.clear()
    def copy():
        return WeakSet(self._data)
    def update(items):
        for item in items:
            self._data.add(item)
    def __contains__(item):
        return item in self._data
    def __len__():
        return len(self._data)
    def __iter__():
        return iter(self._data)

def getweakrefcount(obj):
    return 0

def getweakrefs(obj):
    # Real Python's getweakrefs() lists every live weakref.ref pointing
    # at obj - this module doesn't track that registry at all (see the
    # module-level comment on why true weak references aren't possible
    # here), so there's nothing meaningful to return.
    return []

class WeakMethod(ref):
    # Like plain ref(), but callable like a bound method - real
    # Python's WeakMethod exists so a weakly-referenced bound method
    # doesn't keep its instance alive just because the method object
    # itself holds a strong reference to it; since this module keeps
    # every referent alive regardless, WeakMethod and ref behave
    # identically here.
    pass

ReferenceType = ref
ProxyType = proxy
CallableProxyType = proxy
ProxyTypes = (proxy,)

class finalize:
    # Real Python's finalize(obj, func, *args, **kwargs) registers func
    # to run automatically when obj is garbage-collected - with no real
    # GC hook available here, this only supports the explicit, portable
    # usage: calling the finalize object directly (or via __call__) runs
    # the callback once, matching real finalize()'s own return value
    # and idempotency (calling it again after it's already run is a
    # no-op, returning null).
    def __init__(obj, func, *args, **kwargs):
        self._obj = obj
        self._func = func
        self._args = args
        self._kwargs = kwargs
        self.alive = true
        self.atexit = true

    def __call__():
        if not self.alive:
            return null
        self.alive = false
        return self._func(*self._args, **self._kwargs)

    def detach():
        if not self.alive:
            return null
        self.alive = false
        return (self._obj, self._func, self._args, self._kwargs)

    def peek():
        if not self.alive:
            return null
        return (self._obj, self._func, self._args, self._kwargs)

__all__ = ['ref', 'proxy', 'WeakValueDictionary', 'WeakKeyDictionary', 'WeakSet',
           'getweakrefcount', 'getweakrefs', 'WeakMethod', 'finalize',
           'ReferenceType', 'ProxyType', 'CallableProxyType', 'ProxyTypes']
