# Pure EL types module - minimal subset of Python's types module.

class MappingProxyType:
    # Read-only view over a dict - mutating methods (__setitem__/
    # __delitem__/...) are simply not defined, so attempting one falls
    # through to the instance's normal "attribute not found" handling
    # rather than actually writing through; __setitem__/__delitem__ need
    # to raise TypeError specifically (matching CPython) rather than a
    # generic AttributeError, so they're defined here to do just that.
    def __init__(mapping):
        self._data = mapping

    def __getitem__(key):
        return self._data[key]

    def __setitem__(key, value):
        raise TypeError("'mappingproxy' object does not support item assignment")

    def __delitem__(key):
        raise TypeError("'mappingproxy' object does not support item deletion")

    def __contains__(key):
        return key in self._data

    def __iter__():
        return iter(self._data)

    def __len__():
        return len(self._data)

    def __eq__(other):
        if isinstance(other, MappingProxyType):
            return self._data == other._data
        return self._data == other

    def __repr__():
        return "mappingproxy(" + repr(self._data) + ")"

    def get(key, default=null):
        return self._data.get(key, default)

    def keys():
        return self._data.keys()

    def values():
        return self._data.values()

    def items():
        return self._data.items()

    def copy():
        return dict(self._data)


class SimpleNamespace:
    def __init__(**kwargs):
        for key in kwargs:
            setattr(self, key, kwargs[key])

    def __eq__(other):
        if not isinstance(other, SimpleNamespace):
            return NotImplemented
        return vars(self) == vars(other)

    def __repr__():
        items = vars(self)
        keys = sorted(items.keys())
        parts = []
        for key in keys:
            parts.append(key + "=" + repr(items[key]))
        return "namespace(" + ", ".join(parts) + ")"
