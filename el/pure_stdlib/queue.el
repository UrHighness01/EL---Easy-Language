# Pure EL Queue Module
# Thread-safe-like queue implementation without Python FFI

def create():
    q = _Queue()
    q._items = []
    return q

class _Queue:
    def put(item):
        self._items = append(self._items, item)

    def get():
        if len(self._items) == 0:
            return null
        item = self._items[0]
        self._items = self._items[1:]
        return item

    def peek():
        if len(self._items) == 0:
            return null
        return self._items[0]

    def size():
        return len(self._items)

    def empty():
        return len(self._items) == 0

    def clear():
        self._items = []

    def list():
        return self._items

    def put_front(item):
        self._items = [item] + self._items

    def remove(item):
        new_items = []
        i = 0
        while i < len(self._items):
            if self._items[i] != item:
                new_items = append(new_items, self._items[i])
            i = i + 1
        self._items = new_items

class Empty:
    # Can't subclass the builtin Exception (a known EL limitation on
    # native-type subclassing) - a plain class works fine as a `raise`/
    # `except` target on its own, which is all real Python's queue
    # module needs these two exception classes for.
    pass

class Full:
    pass

def Queue(maxsize=0):
    # Matches real Python's queue.Queue API (put/get/qsize/empty/full),
    # as opposed to create()'s own established put/get/size/empty
    # naming above - both exist since changing create()'s existing
    # naming would break its own tests.
    q = _QueueClass()
    q._items = []
    q._maxsize = maxsize
    return q

class _QueueClass:
    def put(item):
        if self.full():
            raise Full()
        self._items = append(self._items, item)

    def get():
        if len(self._items) == 0:
            raise Empty()
        item = self._items[0]
        self._items = self._items[1:]
        return item

    def get_nowait():
        return self.get()

    def put_nowait(item):
        self.put(item)

    def qsize():
        return len(self._items)

    def empty():
        return len(self._items) == 0

    def full():
        return self._maxsize > 0 and len(self._items) >= self._maxsize

class _LifoQueueClass:
    def put(item):
        if self.full():
            raise Full()
        self._items = append(self._items, item)

    def get():
        if len(self._items) == 0:
            raise Empty()
        item = self._items[len(self._items) - 1]
        self._items = self._items[0:len(self._items) - 1]
        return item

    def get_nowait():
        return self.get()

    def put_nowait(item):
        self.put(item)

    def qsize():
        return len(self._items)

    def empty():
        return len(self._items) == 0

    def full():
        return self._maxsize > 0 and len(self._items) >= self._maxsize

def LifoQueue(maxsize=0):
    q = _LifoQueueClass()
    q._items = []
    q._maxsize = maxsize
    return q

def PriorityQueue(maxsize=0):
    q = _PriorityQueue()
    q._items = []
    q._maxsize = maxsize
    return q

class _PriorityQueue:
    def put(priority, item):
        # Matches Queue/LifoQueue's maxsize/full()/Full-raising behavior
        # above - previously this had no maxsize, no full(), returned
        # null from get() on empty instead of raising Empty, and had no
        # qsize/put_nowait/get_nowait, unlike its siblings in this file.
        if self.full():
            raise Full()
        inserted = false
        new_items = []
        i = 0
        while i < len(self._items):
            if not inserted and priority < self._items[i]["pri"]:
                new_items = append(new_items, {"pri": priority, "val": item})
                inserted = true
            new_items = append(new_items, self._items[i])
            i = i + 1
        if not inserted:
            new_items = append(new_items, {"pri": priority, "val": item})
        self._items = new_items

    def get():
        if len(self._items) == 0:
            raise Empty()
        item = self._items[0]["val"]
        self._items = self._items[1:]
        return item

    def get_nowait():
        return self.get()

    def put_nowait(priority, item):
        self.put(priority, item)

    def size():
        return len(self._items)

    def qsize():
        return len(self._items)

    def empty():
        return len(self._items) == 0

    def full():
        return self._maxsize > 0 and len(self._items) >= self._maxsize

def Stack():
    s = _Stack()
    s._items = []
    return s

class _Stack:
    def push(item):
        self._items = append(self._items, item)

    def pop():
        if len(self._items) == 0:
            return null
        item = self._items[len(self._items) - 1]
        self._items = self._items[0:len(self._items) - 1]
        return item

    def peek():
        if len(self._items) == 0:
            return null
        return self._items[len(self._items) - 1]

    def size():
        return len(self._items)

    def empty():
        return len(self._items) == 0


def SimpleQueue():
    # Python's queue.SimpleQueue: unbounded FIFO with put/put_nowait/
    # get/get_nowait/empty/qsize (no maxsize/full) - missing from this
    # module entirely before.
    q = _SimpleQueueClass()
    q._items = []
    return q

class _SimpleQueueClass:
    def put(item):
        self._items = append(self._items, item)

    def put_nowait(item):
        self._items = append(self._items, item)

    def get():
        if len(self._items) == 0:
            raise Empty()
        item = self._items[0]
        self._items = self._items[1:]
        return item

    def get_nowait():
        return self.get()

    def empty():
        return len(self._items) == 0

    def qsize():
        return len(self._items)
