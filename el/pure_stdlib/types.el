# Pure EL types module - minimal subset of Python's types module.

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
