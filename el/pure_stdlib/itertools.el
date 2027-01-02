# Pure EL itertools - drop-in-style replacement for Python's itertools
# module. Functions whose real Python counterpart yields tuples
# (product/permutations/combinations/combinations_with_replacement/
# zip_longest) match that here too; functions that yield a single item
# per iteration (chain, filterfalse, ...) are unaffected either way.

def chain(*iterables):
    for iterable in iterables:
        for item in iterable:
            yield item

def _chain_from_iterable(iterables):
    for iterable in iterables:
        for item in iterable:
            yield item

chain.from_iterable = _chain_from_iterable

def count(start=0, step=1):
    n = start
    while true:
        yield n
        n = n + step

def cycle(iterable):
    saved = []
    for item in iterable:
        yield item
        saved.append(item)
    while len(saved) > 0:
        for item in saved:
            yield item

def repeat(obj, times=null):
    if times is null:
        while true:
            yield obj
    else:
        i = 0
        while i < times:
            yield obj
            i = i + 1

def islice(iterable, *args):
    if len(args) == 1:
        start = 0
        stop = args[0]
        step = 1
    elif len(args) == 2:
        start = args[0]
        stop = args[1]
        step = 1
    else:
        start = args[0]
        stop = args[1]
        step = args[2]
        if step is null:
            step = 1
    if start is null:
        start = 0
    # A `for item in iterable: if i >= stop: break` loop pulls the
    # next item from `iterable` *before* checking the stop condition,
    # so it over-consumes exactly one extra item past the slice - a
    # caller still holding `iterable` (e.g. `it = iter(...); islice(it,
    # 2); list(it)`) then sees one fewer item than real Python's
    # itertools.islice leaves behind. Driving the iterator by hand
    # with next()/StopIteration instead stops it at exactly the right
    # point.
    it = iter(iterable)
    i = 0
    while stop is null or i < stop:
        try:
            item = next(it)
        except StopIteration:
            return
        if i >= start and (i - start) % step == 0:
            yield item
        i = i + 1

def accumulate(iterable, func=null, initial=null):
    total = null
    first = true
    if initial is not null:
        total = initial
        first = false
        yield total
    for item in iterable:
        if first:
            total = item
            first = false
        else:
            if func is null:
                total = total + item
            else:
                total = func(total, item)
        yield total

def pairwise(iterable):
    # Returns real tuples, matching Python's itertools.pairwise exactly
    # (as do product()/permutations()/combinations()/
    # combinations_with_replacement()/zip_longest() below).
    items = list(iterable)
    i = 0
    while i < len(items) - 1:
        yield (items[i], items[i + 1])
        i = i + 1

def batched(iterable, n, strict=false):
    # Python 3.12+'s itertools.batched: yields successive n-length
    # tuples, with a shorter final batch if the iterable doesn't divide
    # evenly - or raises ValueError on that short final batch if
    # strict=true, matching real Python.
    if n < 1:
        raise ValueError("n must be at least one")
    items = list(iterable)
    i = 0
    while i < len(items):
        batch = tuple(items[i:i + n])
        if strict and len(batch) < n:
            raise ValueError("batched(): incomplete batch")
        yield batch
        i = i + n

def compress(data, selectors):
    data_list = list(data)
    sel_list = list(selectors)
    i = 0
    while i < len(data_list) and i < len(sel_list):
        if sel_list[i]:
            yield data_list[i]
        i = i + 1

def dropwhile(predicate, iterable):
    dropping = true
    for item in iterable:
        if dropping and predicate(item):
            continue
        dropping = false
        yield item

def takewhile(predicate, iterable):
    for item in iterable:
        if not predicate(item):
            break
        yield item

def filterfalse(predicate, iterable):
    for item in iterable:
        if not predicate(item):
            yield item

def starmap(func, iterable):
    for args in iterable:
        yield func(*args)

def product(*iterables, repeat=1):
    pools = []
    i = 0
    while i < repeat:
        for it in iterables:
            pools.append(list(it))
        i = i + 1
    result = [[]]
    for pool in pools:
        new_result = []
        for partial in result:
            for item in pool:
                new_result.append(partial + [item])
        result = new_result
    for combo in result:
        yield tuple(combo)

def permutations(iterable, r=null):
    items = list(iterable)
    n = len(items)
    if r is null:
        r = n

    def backtrack(chosen, used):
        if len(chosen) == r:
            yield tuple(chosen)
            return
        i = 0
        while i < n:
            if not used[i]:
                used[i] = true
                chosen.append(items[i])
                for combo in backtrack(chosen, used):
                    yield combo
                chosen.pop()
                used[i] = false
            i = i + 1

    used = [false] * n
    for combo in backtrack([], used):
        yield combo

def combinations(iterable, r):
    items = list(iterable)
    n = len(items)

    def backtrack(start, chosen):
        if len(chosen) == r:
            yield tuple(chosen)
            return
        i = start
        while i < n:
            chosen.append(items[i])
            for combo in backtrack(i + 1, chosen):
                yield combo
            chosen.pop()
            i = i + 1

    for combo in backtrack(0, []):
        yield combo

def combinations_with_replacement(iterable, r):
    items = list(iterable)
    n = len(items)

    def backtrack(start, chosen):
        if len(chosen) == r:
            yield tuple(chosen)
            return
        i = start
        while i < n:
            chosen.append(items[i])
            for combo in backtrack(i, chosen):
                yield combo
            chosen.pop()
            i = i + 1

    for combo in backtrack(0, []):
        yield combo

def zip_longest(*iterables, fillvalue=null):
    iters = [list(it) for it in iterables]
    if len(iters) == 0:
        return
    maxlen = 0
    for it in iters:
        if len(it) > maxlen:
            maxlen = len(it)
    i = 0
    while i < maxlen:
        row = []
        for it in iters:
            if i < len(it):
                row.append(it[i])
            else:
                row.append(fillvalue)
        yield tuple(row)
        i = i + 1

def groupby(iterable, key=null):
    items = list(iterable)
    groups = []
    i = 0
    while i < len(items):
        item = items[i]
        k = item if key is null else key(item)
        current = [item]
        j = i + 1
        while j < len(items):
            next_k = items[j] if key is null else key(items[j])
            if next_k == k:
                current.append(items[j])
                j = j + 1
            else:
                break
        groups.append([k, current])
        i = j
    for pair in groups:
        yield pair

def tee(iterable, n=2):
    # Each of the n returned handles must be its own independent
    # *iterator* (supporting next()/StopIteration), not a plain list -
    # real Python's itertools.tee() returns n separate tee objects
    # that advance independently even though they share the same
    # underlying data.
    items = list(iterable)
    result = []
    i = 0
    while i < n:
        result.append(iter(list(items)))
        i = i + 1
    return tuple(result)

__all__ = ['chain', 'count', 'cycle', 'repeat', 'islice', 'accumulate', 'pairwise', 'batched', 'compress', 'dropwhile', 'takewhile', 'filterfalse', 'starmap', 'product', 'permutations', 'combinations', 'combinations_with_replacement', 'zip_longest', 'groupby', 'tee']
