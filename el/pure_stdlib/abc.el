# Pure EL implementation of Python's abc module: abstract base classes
# enforced at instantiation time (EL has no real metaclasses, so ABC
# enforces this itself via __new__ rather than a metaclass hook).

def abstractmethod(f):
    f.__isabstractmethod__ = true
    return f

def abstractproperty(f):
    # Deprecated since Python 3.3 (favor `@property @abstractmethod`
    # instead), but still a real, importable name in real Python's abc
    # module - equivalent to combining the two.
    return property(abstractmethod(f))

class ABC:
    def __new__(*args, **kwargs):
        abstract_names = set()
        for c in cls.__mro__:
            for name in c.__dict__:
                attr = c.__dict__[name]
                if hasattr(attr, "__isabstractmethod__") and attr.__isabstractmethod__:
                    abstract_names.add(name)

        unimplemented = []
        for name in abstract_names:
            resolved = getattr(cls, name)
            if hasattr(resolved, "__isabstractmethod__") and resolved.__isabstractmethod__:
                unimplemented.append(name)

        if unimplemented:
            unimplemented = sorted(unimplemented)
            plural = "s" if len(unimplemented) != 1 else ""
            names = ", ".join(["'" + n + "'" for n in unimplemented])
            raise TypeError("Can't instantiate abstract class " + cls.__name__ +
                             " with abstract method" + plural + " " + names)

        return object.__new__(cls)

class ABCMeta:
    pass

__all__ = ['ABC', 'ABCMeta', 'abstractmethod', 'abstractproperty']
