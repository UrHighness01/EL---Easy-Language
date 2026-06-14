# Pure EL LRU Cache Module
# Least-Recently-Used cache without Python FFI
#
# API:
#   cache.lru_cache(maxsize=128) -> decorator
#   cache.LRU(maxsize=128) -> cache object
#   cache.get(key, default=null)
#   cache.put(key, value)
#   cache.has(key) -> bool
#   cache.size() -> int
#   cache.clear()
#   cache.keys() -> list
#   cache.values() -> list
#   cache.items() -> list of [key, value] pairs

def lru_cache(maxsize=128):
    return LRU(maxsize)

class _LRU:
    def size():
        return len(self._items)

    def has(key):
        return key in self._items

    def get(key, default=null):
        if key in self._items:
            # Move to front (most recently used)
            self._move_to_front(key)
            return self._items[key]
        return default

    def put(key, value):
        if self._maxsize <= 0:
            return
        if key in self._items:
            self._items[key] = value
            self._move_to_front(key)
        else:
            if len(self._items) >= self._maxsize:
                self._evict()
            self._items[key] = value
            self._order = [key] + self._order

    def clear():
        self._items = {}
        self._order = []

    def keys():
        return self._order

    def values():
        result = []
        i = 0
        while i < len(self._order):
            k = self._order[i]
            result = append(result, self._items[k])
            i = i + 1
        return result

    def items():
        result = []
        i = 0
        while i < len(self._order):
            k = self._order[i]
            result = append(result, [k, self._items[k]])
            i = i + 1
        return result

    def _move_to_front(key):
        new_order = [key]
        i = 0
        while i < len(self._order):
            if self._order[i] != key:
                new_order = append(new_order, self._order[i])
            i = i + 1
        self._order = new_order

    def _evict():
        if len(self._order) > 0:
            last = self._order[len(self._order) - 1]
            new_items = {}
            for k in self._items:
                if k != last:
                    new_items[k] = self._items[k]
            self._items = new_items
            self._order = self._order[0:len(self._order)-1]

def LRU(maxsize=128):
    c = _LRU()
    c._items = {}
    c._order = []
    ms = int(maxsize)
    if ms < 0:
        ms = 0
    c._maxsize = ms
    return c
