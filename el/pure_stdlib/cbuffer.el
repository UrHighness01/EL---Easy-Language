# Pure EL Circular Buffer / Ring Buffer Module

def create(size):
    buf = _CircularBuffer()
    buf._size = int(size)
    buf._buffer = []
    buf._start = 0
    buf._count = 0
    return buf

class _CircularBuffer:
    def push(item):
        if self._count < self._size:
            # The physical array can be longer than _count after a pop()
            # (pop only shrinks the logical count, it never truncates the
            # backing array). Reuse that still-existing slot instead of
            # always appending - appending here would grow the array past
            # _size while _count stays small, and every other method's
            # (start + i) % size indexing would then read stale values and
            # never see the freshly pushed item.
            idx = (self._start + self._count) % self._size
            if idx < len(self._buffer):
                self._buffer[idx] = item
            else:
                self._buffer = append(self._buffer, item)
            self._count = self._count + 1
        else:
            self._buffer[self._start] = item
            self._start = (self._start + 1) % self._size

    def get(index):
        if int(index) >= self._count:
            return null
        idx = (self._start + int(index)) % self._size
        return self._buffer[idx]

    def pop():
        if self._count == 0:
            return null
        idx = (self._start + self._count - 1) % self._size
        val = self._buffer[idx]
        self._count = self._count - 1
        return val

    def shift():
        if self._count == 0:
            return null
        val = self._buffer[self._start]
        self._start = (self._start + 1) % self._size
        self._count = self._count - 1
        return val

    def first():
        if self._count == 0:
            return null
        return self._buffer[self._start]

    def last():
        if self._count == 0:
            return null
        idx = (self._start + self._count - 1) % self._size
        return self._buffer[idx]

    def size():
        return self._count

    def capacity():
        return self._size

    def full():
        return self._count >= self._size

    def empty():
        return self._count == 0

    def clear():
        self._buffer = []
        self._start = 0
        self._count = 0

    def list():
        result = []
        i = 0
        while i < self._count:
            result = append(result, self._buffer[(self._start + i) % self._size])
            i = i + 1
        return result
