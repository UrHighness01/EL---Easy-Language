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

def abstractclassmethod(f):
    # Deprecated since Python 3.3 (favor `@classmethod @abstractmethod`
    # instead), but still a real, importable name.
    return classmethod(abstractmethod(f))

def abstractstaticmethod(f):
    # Deprecated since Python 3.3 (favor `@staticmethod @abstractmethod`
    # instead), but still a real, importable name.
    return staticmethod(abstractmethod(f))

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

    @classmethod
    def register(other):
        # Virtual subclass registration - EL has no real metaclass to
        # hook isinstance()/issubclass() through, but the interpreter's
        # own isinstance/issubclass checks already consult a class's
        # __subclasshook__ if one is defined (the same protocol real
        # Python's ABCMeta uses for this), so register() just needs to
        # record `other` somewhere __subclasshook__ can see it. Checked
        # via cls.__dict__ (not plain hasattr/getattr) so each ABC
        # subclass gets its own registry instead of silently sharing
        # (and mutating) one inherited from a sibling subclass.
        if "_registered" not in cls.__dict__:
            cls._registered = []
        cls._registered.append(other)
        return other

    @classmethod
    def __subclasshook__(C):
        for c in cls.__mro__:
            registered = c.__dict__.get("_registered", [])
            for r in registered:
                if C is r:
                    return true
                if hasattr(C, "__mro__") and r in C.__mro__:
                    return true
        return NotImplemented

class ABCMeta:
    pass

__all__ = ['ABC', 'ABCMeta', 'abstractmethod', 'abstractproperty']
