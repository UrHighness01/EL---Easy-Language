# Pure EL Permissions Module - bitfield permission management

def create(*flags):
    p = _PermSet()
    p._bits = 0
    p._names = {}
    i = 0
    while i < len(flags):
        p._names[str(flags[i])] = i
        i = i + 1
    return p

class _PermSet:
    def grant(name):
        if name in self._names:
            self._bits = self._bits | (1 << self._names[name])

    def revoke(name):
        if name in self._names:
            self._bits = self._bits & ~(1 << self._names[name])

    def check(name):
        if name in self._names:
            return (self._bits & (1 << self._names[name])) != 0
        return false

    def grant_all():
        n = len(self._names)
        i = 0
        while i < n:
            self._bits = self._bits | (1 << i)
            i = i + 1

    def revoke_all():
        self._bits = 0

    def list():
        result = []
        for name in self._names:
            if self.check(name):
                result = append(result, name)
        return result

    def bits():
        return self._bits

    def names():
        result = []
        for name in self._names:
            result = append(result, name)
        return result

def union(a, b):
    p = _PermSet()
    p._names = a._names
    p._bits = a._bits | b._bits
    return p

def intersect(a, b):
    p = _PermSet()
    p._names = a._names
    p._bits = a._bits & b._bits
    return p
