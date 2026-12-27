# Pure EL heapq - drop-in replacement for Python's heapq module.
# Min-heap on a plain list, same algorithm/invariants as CPython's heapq.
# _siftdown moves an element UP the tree, _siftup moves it DOWN (CPython naming).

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
    returnitem = heap[0]
    heap[0] = item
    _siftup(heap, 0)
    return returnitem

def heapify(x):
    n = len(x)
    i = n // 2 - 1
    while i >= 0:
        _siftup(x, i)
        i = i - 1

def nsmallest(n, iterable, key=null):
    # Sort-based rather than the heap-negation trick: negating items only
    # works for plain numbers, not arbitrary objects/key functions.
    items = list(iterable)
    if n <= 0:
        return []
    if key is null:
        items_sorted = sorted(items)
    else:
        items_sorted = sorted(items, key=key)
    return items_sorted[:n]

def nlargest(n, iterable, key=null):
    items = list(iterable)
    if n <= 0:
        return []
    if key is null:
        items_sorted = sorted(items, reverse=true)
    else:
        items_sorted = sorted(items, key=key, reverse=true)
    return items_sorted[:n]

def _siftdown_max(heap, startpos, pos):
    newitem = heap[pos]
    while pos > startpos:
        parentpos = (pos - 1) // 2
        parent = heap[parentpos]
        if parent < newitem:
            heap[pos] = parent
            pos = parentpos
            continue
        break
    heap[pos] = newitem

def _siftup_max(heap, pos):
    endpos = len(heap)
    startpos = pos
    newitem = heap[pos]
    childpos = 2 * pos + 1
    while childpos < endpos:
        rightpos = childpos + 1
        if rightpos < endpos and not (heap[rightpos] < heap[childpos]):
            childpos = rightpos
        heap[pos] = heap[childpos]
        pos = childpos
        childpos = 2 * pos + 1
    heap[pos] = newitem
    _siftdown_max(heap, startpos, pos)

def heapify_max(x):
    n = len(x)
    i = n // 2 - 1
    while i >= 0:
        _siftup_max(x, i)
        i = i - 1

def heappush_max(heap, item):
    append(heap, item)
    _siftdown_max(heap, 0, len(heap) - 1)

def heappop_max(heap):
    lastelt = pop(heap)
    if len(heap) > 0:
        returnitem = heap[0]
        heap[0] = lastelt
        _siftup_max(heap, 0)
        return returnitem
    return lastelt

def heapreplace_max(heap, item):
    returnitem = heap[0]
    heap[0] = item
    _siftup_max(heap, 0)
    return returnitem

def heappushpop_max(heap, item):
    if len(heap) > 0 and item < heap[0]:
        result = heap[0]
        heap[0] = item
        _siftup_max(heap, 0)
        return result
    return item

def merge(*iterables, key=null, reverse=false):
    # Simplified k-way merge: not a true lazy generator like CPython's
    # (which streams one element at a time via a heap of iterator
    # heads), but produces the same sorted output by collecting every
    # iterable fully and delegating to sorted() - acceptable since EL
    # has no generator-based use case that depends on merge() being lazy.
    items = []
    for it in iterables:
        for x in it:
            items = items + [x]
    if key is null:
        return sorted(items, reverse=reverse)
    return sorted(items, key=key, reverse=reverse)

__all__ = ['heappush', 'heappop', 'heappushpop', 'heapreplace', 'heapify', 'nsmallest', 'nlargest',
           'heapify_max', 'heappush_max', 'heappop_max', 'heapreplace_max', 'heappushpop_max', 'merge']
