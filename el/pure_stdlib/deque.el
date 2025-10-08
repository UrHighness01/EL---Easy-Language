# Pure EL deque (double-ended queue) implementation
# Simplified version using a list

def deque(items):
    if items:
        return {"_items": items}
    return {"_items": []}

def deque_empty():
    return {"_items": []}

def appendright(d, item):
    append(d["_items"], item)

def appendleft(d, item):
    items = d["_items"]
    new_items = [item]
    i = 0
    while i < len(items):
        append(new_items, items[i])
        i = i + 1
    d["_items"] = new_items

def popright(d):
    if lendeque(d) == 0:
        raise RuntimeError("pop from empty deque")
    return pop(d["_items"])

def popleft(d):
    if lendeque(d) == 0:
        raise RuntimeError("pop from empty deque")
    items = d["_items"]
    if len(items) == 0:
        raise RuntimeError("pop from empty deque")
    item = items[0]
    new_items = []
    i = 1
    while i < len(items):
        append(new_items, items[i])
        i = i + 1
    d["_items"] = new_items
    return item

def peekright(d):
    if lendeque(d) == 0:
        raise RuntimeError("peek on empty deque")
    items = d["_items"]
    return items[len(items) - 1]

def peekleft(d):
    if lendeque(d) == 0:
        raise RuntimeError("peek on empty deque")
    return d["_items"][0]

def lendeque(d):
    return len(d["_items"])

def extendright(d, items):
    i = 0
    while i < len(items):
        appendright(d, items[i])
        i = i + 1

def extendleft(d, items):
    i = len(items) - 1
    while i >= 0:
        appendleft(d, items[i])
        i = i - 1

def rotate(d, n):
    size = lendeque(d)
    if size == 0:
        return
    n = n % size
    if n == 0:
        return
    if n > 0:
        i = 0
        while i < n:
            item = popright(d)
            appendleft(d, item)
            i = i + 1
    else:
        i = 0
        while i < -n:
            item = popleft(d)
            appendright(d, item)
            i = i + 1

def cleardeque(d):
    d["_items"] = []

def tolist(d):
    return d["_items"]

def reversedeque(d):
    items = d["_items"]
    new_items = []
    i = len(items) - 1
    while i >= 0:
        append(new_items, items[i])
        i = i - 1
    d["_items"] = new_items

def countitem(d, item):
    result = 0
    items = d["_items"]
    i = 0
    while i < len(items):
        if items[i] == item:
            result = result + 1
        i = i + 1
    return result

def removeitem(d, item):
    items = d["_items"]
    i = 0
    found = false
    while i < len(items):
        if items[i] == item:
            found = true
            break
        i = i + 1
    if not found:
        raise RuntimeError("deque.remove(x): x not in deque")
    new_items = []
    j = 0
    while j < len(items):
        if j != i:
            append(new_items, items[j])
        j = j + 1
    d["_items"] = new_items
