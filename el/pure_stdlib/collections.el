# Pure EL collections - drop-in-style replacement for Python's collections
# module. Unlike collections_extra.el (free-function API), these are real
# EL classes supporting the same method-call syntax as Python's objects
# (c["x"] += 1, dq.append(x), d["missing"].append(1), etc.).

_MISSING = {}

class Counter:
    def __init__(iterable=null, **kwargs):
        self.data = {}
        if iterable is not null:
            for item in iterable:
                if item in self.data:
                    self.data[item] = self.data[item] + 1
                else:
                    self.data[item] = 1
        for k in kwargs:
            self.data[k] = kwargs[k]

    def __getitem__(key):
        if key in self.data:
            return self.data[key]
        return 0

    def __setitem__(key, value):
        self.data[key] = value

    def __contains__(key):
        return key in self.data

    def __iter__():
        return iter(self.data)

    def __len__():
        return len(self.data)

    def __eq__(other):
        # Real Python: Counter IS a dict subclass, so Counter == Counter
        # and Counter == a plain dict both compare by content (unlike
        # deque/OrderedDict's crash-or-False behavior against a
        # different type) - accessing `other.data` unconditionally
        # raised AttributeError whenever `other` wasn't also a Counter.
        if isinstance(other, Counter):
            return self.data == other.data
        if isinstance(other, dict):
            return self.data == other
        return NotImplemented

    def keys():
        # list(dict) yields its keys, like Python - avoids calling the
        # keys()/values()/items() free builtins by name, which would
        # resolve to these very same-named methods (EL's implicit-self
        # convention binds every method of a class into each method's
        # own scope, shadowing a same-named global for the whole class).
        return list(self.data)

    def values():
        result = []
        for k in self.data:
            result.append(self.data[k])
        return result

    def items():
        result = []
        for k in self.data:
            result.append((k, self.data[k]))
        return result

    def get(key, default=0):
        if key in self.data:
            return self.data[key]
        return default

    def clear():
        self.data = {}

    def copy():
        result = Counter()
        for k in self.data:
            result.data[k] = self.data[k]
        return result

    def pop(key, default=_MISSING):
        if key in self.data:
            value = self.data[key]
            del self.data[key]
            return value
        if default is _MISSING:
            raise KeyError(key)
        return default

    def popitem():
        keys = list(self.data)
        if len(keys) == 0:
            raise KeyError("popitem(): Counter is empty")
        key = keys[len(keys) - 1]
        value = self.data[key]
        del self.data[key]
        return (key, value)

    def setdefault(key, default=0):
        if key in self.data:
            return self.data[key]
        self.data[key] = default
        return default

    def update(iterable):
        # A Counter or plain dict argument merges actual counts (e.g.
        # Counter(a=3).update(Counter(a=2)) -> a: 5), not +1 per key -
        # iterating a Counter via `for item in iterable` only yields
        # its keys (via __iter__), losing the counts entirely.
        if isinstance(iterable, Counter):
            for k in iterable.data:
                self.data[k] = self.__getitem__(k) + iterable.data[k]
        elif isinstance(iterable, dict):
            for k in iterable:
                self.data[k] = self.__getitem__(k) + iterable[k]
        else:
            for item in iterable:
                if item in self.data:
                    self.data[item] = self.data[item] + 1
                else:
                    self.data[item] = 1

    def subtract(iterable):
        if isinstance(iterable, Counter):
            for k in iterable.data:
                self.data[k] = self.__getitem__(k) - iterable.data[k]
        elif isinstance(iterable, dict):
            for k in iterable:
                self.data[k] = self.__getitem__(k) - iterable[k]
        else:
            for item in iterable:
                if item in self.data:
                    self.data[item] = self.data[item] - 1
                else:
                    self.data[item] = -1

    def total():
        s = 0
        for k in self.data:
            s = s + self.data[k]
        return s

    def elements():
        # Yields each key repeated by its count - counts <= 0 are
        # omitted, matching Python's Counter.elements().
        for k in self.data:
            n = self.data[k]
            i = 0
            while i < n:
                yield k
                i = i + 1

    def most_common(n=null):
        pairs = []
        for k in self.data:
            pairs.append((k, self.data[k]))
        pairs = sorted(pairs, key=lambda p: -p[1])
        if n is not null:
            return pairs[0:n]
        return pairs

    def _all_keys(other):
        keys = list(self.data)
        for k in other.data:
            if k not in self.data:
                keys = keys + [k]
        return keys

    def __add__(other):
        if not isinstance(other, Counter):
            return NotImplemented
        result = Counter()
        for k in self._all_keys(other):
            v = self.__getitem__(k) + other[k]
            if v > 0:
                result[k] = v
        return result

    def __sub__(other):
        if not isinstance(other, Counter):
            return NotImplemented
        result = Counter()
        for k in self._all_keys(other):
            v = self.__getitem__(k) - other[k]
            if v > 0:
                result[k] = v
        return result

    def __and__(other):
        if not isinstance(other, Counter):
            return NotImplemented
        result = Counter()
        for k in self._all_keys(other):
            v = min(self.__getitem__(k), other[k])
            if v > 0:
                result[k] = v
        return result

    def __or__(other):
        if not isinstance(other, Counter):
            return NotImplemented
        result = Counter()
        for k in self._all_keys(other):
            v = max(self.__getitem__(k), other[k])
            if v > 0:
                result[k] = v
        return result

    def __pos__():
        result = Counter()
        for k in self.data:
            if self.data[k] > 0:
                result[k] = self.data[k]
        return result

    def __neg__():
        result = Counter()
        for k in self.data:
            if self.data[k] < 0:
                result[k] = -self.data[k]
        return result

    def __repr__():
        # Real Python's Counter.__repr__ displays entries in
        # most_common() order (count descending, ties broken by
        # insertion order) rather than the underlying dict's own
        # insertion order.
        ordered = {}
        for k, v in self.most_common():
            ordered[k] = v
        return "Counter(" + str(ordered) + ")"


class defaultdict:
    def __init__(default_factory=null):
        self.default_factory = default_factory
        self.data = {}

    def __getitem__(key):
        if key in self.data:
            return self.data[key]
        if self.default_factory is null:
            raise KeyError(key)
        value = self.default_factory()
        self.data[key] = value
        return value

    def __setitem__(key, value):
        self.data[key] = value

    def __contains__(key):
        return key in self.data

    def __iter__():
        return iter(self.data)

    def __len__():
        return len(self.data)

    def __eq__(other):
        # Real Python: defaultdict IS a dict subclass, so defaultdict ==
        # a plain dict (or another defaultdict, regardless of
        # default_factory) compares by content - accessing `other.data`
        # unconditionally raised AttributeError whenever `other` wasn't
        # also a defaultdict.
        if isinstance(other, defaultdict):
            return self.data == other.data
        if isinstance(other, dict):
            return self.data == other
        return NotImplemented

    def keys():
        return list(self.data)

    def values():
        result = []
        for k in self.data:
            result.append(self.data[k])
        return result

    def items():
        result = []
        for k in self.data:
            result.append((k, self.data[k]))
        return result

    def get(key, default=null):
        if key in self.data:
            return self.data[key]
        return default

    def __repr__():
        return "defaultdict(" + str(self.default_factory) + ", " + str(self.data) + ")"


class OrderedDict:
    # EL dicts are already insertion-ordered (like Python 3.7+'s plain
    # dict), so this is a thin wrapper for API compatibility rather than
    # a distinct ordering implementation.
    def __init__(iterable=null):
        self.data = {}
        if iterable is not null:
            for pair in iterable:
                self.data[pair[0]] = pair[1]

    def __getitem__(key):
        return self.data[key]

    def __setitem__(key, value):
        self.data[key] = value

    def __contains__(key):
        return key in self.data

    def __iter__():
        return iter(self.data)

    def __len__():
        return len(self.data)

    def __eq__(other):
        # Real Python: OrderedDict == OrderedDict is order-sensitive,
        # but OrderedDict == a plain dict (or anything else) falls back
        # to dict's own order-insensitive equality - comparing against
        # `other.data` unconditionally crashed (AttributeError) whenever
        # `other` wasn't an OrderedDict.
        if isinstance(other, OrderedDict):
            return list(self.data.items()) == list(other.data.items())
        if isinstance(other, dict):
            return self.data == other
        return NotImplemented

    def keys():
        return list(self.data)

    def values():
        result = []
        for k in self.data:
            result.append(self.data[k])
        return result

    def items():
        result = []
        for k in self.data:
            result.append((k, self.data[k]))
        return result

    def get(key, default=null):
        if key in self.data:
            return self.data[key]
        return default

    def pop(key, default=null):
        if key in self.data:
            value = self.data[key]
            del self.data[key]
            return value
        if default is null:
            raise KeyError(key)
        return default

    def move_to_end(key, last=true):
        # Moves an existing key to either end - relies on plain dict
        # assignment always appending at the end (EL dicts are
        # insertion-ordered), so re-inserting after deleting moves it
        # there; moving to the front instead requires rebuilding.
        if key not in self.data:
            raise KeyError(key)
        value = self.data[key]
        del self.data[key]
        if last:
            self.data[key] = value
        else:
            new_data = {key: value}
            for k in self.data:
                new_data[k] = self.data[k]
            self.data = new_data

    def popitem(last=true):
        if len(self.data) == 0:
            raise KeyError("dictionary is empty")
        keys = list(self.data)
        k = keys[-1] if last else keys[0]
        value = self.data[k]
        del self.data[k]
        return (k, value)

    def clear():
        self.data = {}

    def copy():
        new = self.__class__()
        new.data = dict(self.data)
        return new

    def setdefault(key, default=null):
        if key not in self.data:
            self.data[key] = default
        return self.data[key]

    def update(*args, **kwargs):
        if args:
            other = args[0]
            if hasattr(other, "items"):
                for k in other:
                    self.data[k] = other[k]
            else:
                for k, v in other:
                    self.data[k] = v
        for k in kwargs:
            self.data[k] = kwargs[k]

    def __repr__():
        return "OrderedDict(" + str(self.data) + ")"


class deque:
    def __init__(iterable=null, maxlen=null):
        self.maxlen = maxlen
        self.items = []
        if iterable is not null:
            for item in iterable:
                self.items.append(item)
        self._truncate()

    def _truncate():
        if self.maxlen is not null:
            while len(self.items) > self.maxlen:
                self.items.pop(0)

    def append(item):
        self.items.append(item)
        if self.maxlen is not null and len(self.items) > self.maxlen:
            self.items.pop(0)

    def appendleft(item):
        self.items.insert(0, item)
        if self.maxlen is not null and len(self.items) > self.maxlen:
            self.items.pop()

    def pop():
        if len(self.items) == 0:
            raise IndexError("pop from an empty deque")
        return self.items.pop()

    def popleft():
        if len(self.items) == 0:
            raise IndexError("pop from an empty deque")
        return self.items.pop(0)

    def extend(iterable):
        for item in iterable:
            self.append(item)

    def extendleft(iterable):
        for item in iterable:
            self.appendleft(item)

    def rotate(n=1):
        length = len(self.items)
        if length == 0:
            return
        n = n % length
        if n == 0:
            return
        self.items = self.items[length - n:length] + self.items[0:length - n]

    def clear():
        self.items = []

    def count(value):
        n = 0
        for item in self.items:
            if item == value:
                n = n + 1
        return n

    def remove(value):
        self.items.remove(value)

    def reverse():
        self.items.reverse()

    def index(value, start=0, stop=null):
        end = len(self.items) if stop is null else stop
        return self.items.index(value, start, end)

    def __getitem__(idx):
        return self.items[idx]

    def __setitem__(idx, value):
        self.items[idx] = value

    def __len__():
        return len(self.items)

    def __iter__():
        return iter(self.items)

    def __contains__(value):
        return value in self.items

    def __eq__(other):
        # Real Python: deque == deque compares contents, but deque ==
        # a plain list (or anything else) is always False - never a
        # crash. Accessing `other.items` unconditionally raised
        # AttributeError whenever `other` wasn't also a deque.
        if isinstance(other, deque):
            return self.items == other.items
        return NotImplemented

    def __repr__():
        if self.maxlen is not null:
            return "deque(" + str(self.items) + ", maxlen=" + str(self.maxlen) + ")"
        return "deque(" + str(self.items) + ")"


class ChainMap:
    def __init__(*maps):
        if len(maps) == 0:
            self.maps = [{}]
        else:
            self.maps = list(maps)

    def __getitem__(key):
        for m in self.maps:
            if key in m:
                return m[key]
        raise KeyError(key)

    def __setitem__(key, value):
        self.maps[0][key] = value

    def __delitem__(key):
        if key in self.maps[0]:
            del self.maps[0][key]
        else:
            raise KeyError(f"Key not found in the first mapping: {key!r}")

    def __contains__(key):
        for m in self.maps:
            if key in m:
                return true
        return false

    def __iter__():
        # Real Python builds this by iterating self.maps in *reverse*
        # order, dict.update()-ing a key-only dict each time (so a key
        # already seen from a later map keeps its original position
        # instead of moving) - meaning the last map's keys come first
        # in iteration order, with earlier (higher-priority) maps'
        # new keys appended after. Iterating maps in forward order (the
        # previous implementation here) produced a different, wrong
        # order whenever the maps' key sets overlapped only partially.
        d = {}
        for m in reversed(self.maps):
            for k in m:
                d[k] = null
        return iter(d)

    def __len__():
        return len(list(iter(self)))

    def get(key, default=null):
        if key in self:
            return self[key]
        return default

    def keys():
        return list(iter(self))

    def values():
        return [self[k] for k in self]

    def items():
        return [(k, self[k]) for k in self]

    def new_child(m=null):
        child = m if m is not null else {}
        return ChainMap(*([child] + self.maps))

    @property
    def parents():
        return ChainMap(*self.maps[1:])

    def pop(key, *args):
        try:
            return self.maps[0].pop(key, *args)
        except KeyError:
            raise KeyError("Key not found in the first mapping: " + repr(key))

    def popitem():
        try:
            return self.maps[0].popitem()
        except KeyError:
            raise KeyError("No keys found in the first mapping.")

    def clear():
        self.maps[0].clear()

    def copy():
        return ChainMap(self.maps[0].copy(), *self.maps[1:])

    def setdefault(key, default=null):
        if key not in self:
            self.maps[0][key] = default
        return self[key]

    def update(*args, **kwargs):
        if len(args) > 1:
            raise TypeError("update expected at most 1 positional argument, got " + str(len(args)))
        if len(args) == 1:
            other = args[0]
            if hasattr(other, "keys"):
                for k in other.keys():
                    self.maps[0][k] = other[k]
            else:
                for k, v in other:
                    self.maps[0][k] = v
        for k in kwargs:
            self.maps[0][k] = kwargs[k]

    def __repr__():
        return "ChainMap(" + ", ".join([str(m) for m in self.maps]) + ")"


class UserDict:
    # Wraps a plain dict in self.data - the point of UserDict over a
    # plain dict subclass (which EL can't do - subclassing a builtin
    # type isn't supported) is exactly this: override one method
    # (__setitem__, say) and every other dict-like operation still
    # routes through it via self.data, unlike trying to wrap a raw
    # dict object directly.
    def __init__(initial=null, **kwargs):
        self.data = {}
        if initial is not null:
            if hasattr(initial, "items"):
                for k in initial:
                    self.data[k] = initial[k]
            else:
                for k, v in initial:
                    self.data[k] = v
        for k in kwargs:
            self.data[k] = kwargs[k]

    def __len__():
        return len(self.data)

    def __getitem__(key):
        return self.data[key]

    def __setitem__(key, value):
        self.data[key] = value

    def __delitem__(key):
        del self.data[key]

    def __contains__(key):
        return key in self.data

    def __iter__():
        return iter(self.data)

    def __eq__(other):
        if isinstance(other, UserDict):
            return self.data == other.data
        return self.data == other

    def __repr__():
        return repr(self.data)

    def get(key, default=null):
        return self.data.get(key, default)

    def keys():
        return self.data.keys()

    def values():
        return self.data.values()

    def items():
        return self.data.items()

    def copy():
        new = self.__class__()
        new.data = dict(self.data)
        return new

    def update(*args, **kwargs):
        if args:
            other = args[0]
            if hasattr(other, "items"):
                for k in other:
                    self[k] = other[k]
            else:
                for k, v in other:
                    self[k] = v
        for k in kwargs:
            self[k] = kwargs[k]

    def pop(key, default=_MISSING):
        if key in self.data:
            v = self.data[key]
            del self.data[key]
            return v
        if default is not _MISSING:
            return default
        raise KeyError(key)

    def setdefault(key, default=null):
        if key not in self.data:
            self.data[key] = default
        return self.data[key]

    def clear():
        self.data = {}

    def popitem():
        keys = list(self.data)
        if len(keys) == 0:
            raise KeyError("popitem(): dictionary is empty")
        key = keys[len(keys) - 1]
        value = self.data[key]
        del self.data[key]
        return (key, value)

    def fromkeys(iterable, value=null):
        new = UserDict()
        for k in iterable:
            new.data[k] = value
        return new

    def __or__(other):
        other_data = other.data if isinstance(other, UserDict) else other
        new = self.__class__()
        new.data = dict(self.data)
        for k in other_data:
            new.data[k] = other_data[k]
        return new

    def __ror__(other):
        other_data = other.data if isinstance(other, UserDict) else other
        new = self.__class__()
        new.data = dict(other_data)
        for k in self.data:
            new.data[k] = self.data[k]
        return new

    def __ior__(other):
        other_data = other.data if isinstance(other, UserDict) else other
        for k in other_data:
            self.data[k] = other_data[k]
        return self

class UserList:
    # Same idea as UserDict, but wrapping a plain list in self.data.
    def __init__(initial=null):
        self.data = list(initial) if initial is not null else []

    def __len__():
        return len(self.data)

    def __getitem__(i):
        return self.data[i]

    def __setitem__(i, value):
        self.data[i] = value

    def __delitem__(i):
        del self.data[i]

    def __contains__(item):
        return item in self.data

    def __iter__():
        return iter(self.data)

    def __eq__(other):
        if isinstance(other, UserList):
            return self.data == other.data
        return self.data == other

    def __add__(other):
        other_data = other.data if isinstance(other, UserList) else other
        result = self.__class__()
        result.data = self.data + list(other_data)
        return result

    def __repr__():
        return repr(self.data)

    def append(item):
        self.data.append(item)

    def extend(other):
        other_data = other.data if isinstance(other, UserList) else other
        self.data.extend(other_data)

    def insert(i, item):
        self.data.insert(i, item)

    def pop(i=-1):
        return self.data.pop(i)

    def remove(item):
        self.data.remove(item)

    def index(item):
        return self.data.index(item)

    def count(item):
        return self.data.count(item)

    def sort(**kwargs):
        self.data.sort(**kwargs)

    def reverse():
        self.data.reverse()

    def copy():
        new = self.__class__()
        new.data = list(self.data)
        return new

    def clear():
        self.data = []

    def __mul__(n):
        result = self.__class__()
        result.data = self.data * n
        return result

    def __rmul__(n):
        result = self.__class__()
        result.data = self.data * n
        return result

    def __imul__(n):
        self.data = self.data * n
        return self

    def __iadd__(other):
        other_data = other.data if isinstance(other, UserList) else other
        self.data = self.data + list(other_data)
        return self

class UserString:
    # Same idea again, but wrapping a plain str in self.data -
    # immutable like a real str, so every method returns a new
    # UserString rather than mutating in place.
    def __init__(seq):
        self.data = seq.data if isinstance(seq, UserString) else str(seq)

    def __len__():
        return len(self.data)

    def __getitem__(i):
        return self.data[i]

    def __contains__(item):
        return str(item) in self.data

    def __iter__():
        return iter(self.data)

    def __eq__(other):
        if isinstance(other, UserString):
            return self.data == other.data
        return self.data == other

    def __lt__(other):
        other_data = other.data if isinstance(other, UserString) else other
        return self.data < other_data

    def __hash__():
        return hash(self.data)

    def __add__(other):
        other_data = other.data if isinstance(other, UserString) else other
        return self.__class__(self.data + other_data)

    def __radd__(other):
        other_data = other.data if isinstance(other, UserString) else other
        return self.__class__(other_data + self.data)

    def __mul__(n):
        return self.__class__(self.data * n)

    def __str__():
        return self.data

    def __repr__():
        return repr(self.data)

    def upper():
        return self.__class__(self.data.upper())

    def lower():
        return self.__class__(self.data.lower())

    def strip(chars=null):
        return self.__class__(self.data.strip(chars) if chars is not null else self.data.strip())

    def split(*args, **kwargs):
        return self.data.split(*args, **kwargs)

    def replace(old, new, count=-1):
        return self.__class__(self.data.replace(old, new, count))

    def startswith(prefix):
        return self.data.startswith(prefix)

    def endswith(suffix):
        return self.data.endswith(suffix)

    def lstrip(chars=null):
        return self.__class__(self.data.lstrip(chars) if chars is not null else self.data.lstrip())

    def rstrip(chars=null):
        return self.__class__(self.data.rstrip(chars) if chars is not null else self.data.rstrip())

    def find(sub, *args):
        return self.data.find(str(sub) if isinstance(sub, UserString) else sub, *args)

    def rfind(sub, *args):
        return self.data.rfind(str(sub) if isinstance(sub, UserString) else sub, *args)

    def index(sub, *args):
        return self.data.index(str(sub) if isinstance(sub, UserString) else sub, *args)

    def rindex(sub, *args):
        return self.data.rindex(str(sub) if isinstance(sub, UserString) else sub, *args)

    def count(sub, *args):
        return self.data.count(str(sub) if isinstance(sub, UserString) else sub, *args)

    def title():
        return self.__class__(self.data.title())

    def capitalize():
        return self.__class__(self.data.capitalize())

    def center(width, fillchar=" "):
        return self.__class__(self.data.center(width, fillchar))

    def ljust(width, fillchar=" "):
        return self.__class__(self.data.ljust(width, fillchar))

    def rjust(width, fillchar=" "):
        return self.__class__(self.data.rjust(width, fillchar))

    def zfill(width):
        return self.__class__(self.data.zfill(width))

    def partition(sep):
        parts = self.data.partition(str(sep) if isinstance(sep, UserString) else sep)
        return (self.__class__(parts[0]), self.__class__(parts[1]), self.__class__(parts[2]))

    def rpartition(sep):
        parts = self.data.rpartition(str(sep) if isinstance(sep, UserString) else sep)
        return (self.__class__(parts[0]), self.__class__(parts[1]), self.__class__(parts[2]))

    def join(iterable):
        return self.__class__(self.data.join([str(x) for x in iterable]))

    def splitlines(*args, **kwargs):
        return self.data.splitlines(*args, **kwargs)

    def isalpha():
        return self.data.isalpha()

    def isdigit():
        return self.data.isdigit()

    def isalnum():
        return self.data.isalnum()

    def isspace():
        return self.data.isspace()

    def isupper():
        return self.data.isupper()

    def islower():
        return self.data.islower()

    def istitle():
        return self.data.istitle()

    def isnumeric():
        return self.data.isnumeric()

    def isdecimal():
        return self.data.isdecimal()

    def isidentifier():
        return self.data.isidentifier()

    def isprintable():
        return self.data.isprintable()

    def translate(table):
        return self.__class__(self.data.translate(table))

    def swapcase():
        return self.__class__(self.data.swapcase())

    def expandtabs(tabsize=8):
        return self.__class__(self.data.expandtabs(tabsize))

    def format(*args, **kwargs):
        return self.__class__(self.data.format(*args, **kwargs))

    def encode(*args, **kwargs):
        return self.data.encode(*args, **kwargs)


__all__ = ['Counter', 'defaultdict', 'deque', 'OrderedDict', 'ChainMap', 'UserDict', 'UserList', 'UserString']

class _NamedTupleBase:
    # Base class whose instances behave like a Python namedtuple:
    # supports attribute access by field name, positional indexing,
    # iteration/unpacking, length, equality, and repr - built on top
    # of EL's existing __iter__/__getitem__ dispatch rather than a
    # real native tuple subclass.
    def __init__(*args, **kwargs):
        field_names = self.__class__._fields
        field_set = set(field_names)
        for k in kwargs:
            if k not in field_set:
                raise TypeError(self.__class__.__name__ + ".__new__() got an unexpected keyword argument '" + k + "'")
        if len(args) > len(field_names):
            raise TypeError(self.__class__.__name__ + ".__new__() takes " + str(len(field_names)) + " positional argument(s) but " + str(len(args)) + " were given")
        field_defaults = getattr(self.__class__, "_field_defaults", {})
        i = 0
        while i < len(field_names):
            fname = field_names[i]
            if i < len(args):
                if fname in kwargs:
                    raise TypeError(self.__class__.__name__ + ".__new__() got multiple values for argument '" + fname + "'")
                self.__dict__[fname] = args[i]
            elif fname in kwargs:
                self.__dict__[fname] = kwargs[fname]
            elif fname in field_defaults:
                self.__dict__[fname] = field_defaults[fname]
            else:
                raise TypeError(self.__class__.__name__ + ".__new__() missing required argument: '" + fname + "'")
            i = i + 1
    def __setattr__(name, value):
        # Real namedtuple is immutable (tuple subclass).
        raise AttributeError("can't set attribute")
    @classmethod
    def _make(items):
        return cls(*list(items))
    def _astuple():
        return tuple([getattr(self, f) for f in self.__class__._fields])
    def __iter__():
        return iter(self._astuple())
    def __getitem__(i):
        return self._astuple()[i]
    def __len__():
        return len(self.__class__._fields)
    def __eq__(other):
        # A real namedtuple is a tuple subclass, so it compares equal
        # to a plain tuple - or another namedtuple of a different
        # typename - with the same values too, not just another
        # instance of the exact same namedtuple class (but not to a
        # list - real tuple == list is always False).
        if isinstance(other, _NamedTupleBase):
            return self._astuple() == other._astuple()
        if isinstance(other, tuple):
            return self._astuple() == other
        return NotImplemented
    def __hash__():
        return hash(self._astuple())
    def __repr__():
        parts = [f + "=" + repr(getattr(self, f)) for f in self.__class__._fields]
        return self.__class__.__name__ + "(" + ", ".join(parts) + ")"
    def _asdict():
        result = {}
        for f in self.__class__._fields:
            result[f] = getattr(self, f)
        return result
    def _replace(**kwargs):
        # Returns a new instance with the given fields replaced,
        # matching Python's namedtuple._replace - raises on an unknown
        # field name, the same way the real one does.
        values = {}
        for f in self.__class__._fields:
            values[f] = getattr(self, f)
        for k in kwargs:
            if k not in values:
                raise ValueError("Got unexpected field names: [" + repr(k) + "]")
            values[k] = kwargs[k]
        return self.__class__(**values)

def namedtuple(typename, field_names, rename=false, defaults=null, module=null):
    if type(field_names) == "str":
        field_names = field_names.replace(",", " ").split()
    field_names = list(field_names)
    cls = type(typename, (_NamedTupleBase,), {})
    cls._fields = tuple(field_names)
    cls.__match_args__ = tuple(field_names)
    field_defaults = {}
    if defaults is not null:
        if len(defaults) > len(field_names):
            raise TypeError("got more defaults than fields")
        start = len(field_names) - len(defaults)
        i = 0
        while i < len(defaults):
            field_defaults[field_names[start + i]] = defaults[i]
            i = i + 1
    cls._field_defaults = field_defaults
    return cls
