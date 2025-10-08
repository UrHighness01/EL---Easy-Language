# Pure EL heap (priority queue) implementation
# Min-heap implementation using list
# Note: _siftdown moves element UP tree, _siftup moves element DOWN tree (Python heapq naming)

def _siftdown(heap, startpos, pos):
    newitem = heap[pos]
    while pos > startpos:
        parentpos = (pos - 1) // 2
        parent = heap[parentpos]
        if newitem < parent:
            heap[pos] = parent
            pos = parentpos
            continue
        break
    heap[pos] = newitem

def _siftup(heap, pos):
    endpos = len(heap)
    startpos = pos
    newitem = heap[pos]
    childpos = 2 * pos + 1
    while childpos < endpos:
        rightpos = childpos + 1
        if rightpos < endpos and not (heap[childpos] < heap[rightpos]):
            childpos = rightpos
        heap[pos] = heap[childpos]
        pos = childpos
        childpos = 2 * pos + 1
    heap[pos] = newitem
    _siftdown(heap, startpos, pos)

def heappush(heap, item):
    append(heap, item)
    _siftdown(heap, 0, len(heap) - 1)

def heappop(heap):
    if len(heap) == 0:
        raise RuntimeError("pop from empty heap")
    lastelt = pop(heap)
    if len(heap) > 0:
        returnitem = heap[0]
        heap[0] = lastelt
        _siftup(heap, 0)
        return returnitem
    return lastelt

def heappushpop(heap, item):
    if len(heap) > 0 and heap[0] < item:
        result = heap[0]
        heap[0] = item
        _siftup(heap, 0)
        return result
    return item

def heapreplace(heap, item):
    if len(heap) == 0:
        raise RuntimeError("replace on empty heap")
    returnitem = heap[0]
    heap[0] = item
    _siftup(heap, 0)
    return returnitem

def heapify(items):
    n = len(items)
    i = n // 2 - 1
    while i >= 0:
        _siftup(items, i)
        i = i - 1

def nsmallest(n, items):
    if n < 0:
        return []
    h = []
    i = 0
    while i < len(items):
        heappush(h, items[i])
        i = i + 1
    result = []
    count = 0
    while count < n and len(h) > 0:
        append(result, heappop(h))
        count = count + 1
    return result

def nlargest(n, items):
    if n < 0:
        return []
    h = []
    i = 0
    while i < len(items):
        heappush(h, -items[i])
        i = i + 1
    result = []
    count = 0
    while count < n and len(h) > 0:
        append(result, -heappop(h))
        count = count + 1
    return result

def peek(heap):
    if len(heap) == 0:
        raise RuntimeError("peek on empty heap")
    return heap[0]

__all__ = ['heappush', 'heappop', 'heappushpop', 'heapreplace', 'heapify', 'nsmallest', 'nlargest', 'peek']
