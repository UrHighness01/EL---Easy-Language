"""
EL Itertools Standard Library Module

Provides iterator building blocks via Python's itertools module.
Functions for creating efficient iterators for looping.

Examples:
    import itertools

    # Infinite iterators
    counter = itertools.count(10, 2)  # 10, 12, 14, 16, ...
    cycler = itertools.cycle([1, 2, 3])  # 1, 2, 3, 1, 2, 3, ...
    repeater = itertools.repeat("A", 3)  # "A", "A", "A"

    # Combinatoric iterators
    perms = list(itertools.permutations([1, 2, 3], 2))
    # [(1, 2), (1, 3), (2, 1), (2, 3), (3, 1), (3, 2)]

    combos = list(itertools.combinations([1, 2, 3], 2))
    # [(1, 2), (1, 3), (2, 3)]

    prod = list(itertools.product([1, 2], ['a', 'b']))
    # [(1, 'a'), (1, 'b'), (2, 'a'), (2, 'b')]

    # Terminating iterators
    accumulated = list(itertools.accumulate([1, 2, 3, 4]))
    # [1, 3, 6, 10] (running sum)

    chained = list(itertools.chain([1, 2], [3, 4]))
    # [1, 2, 3, 4]

    grouped = itertools.groupby([1, 1, 2, 2, 3])
    for key, group in grouped:
        print(key, list(group))  # 1 [1, 1], 2 [2, 2], 3 [3]
"""

import itertools as _itertools_module

# _interp_ref is injected by the EL module loader when available
_interp_ref = None


def _is_el_callable(f):
    """Check if f is an EL-native callable (Function, BuiltinFunction, etc.)."""
    type_name = type(f).__name__
    return type_name in ('Function', 'AsyncFunction', 'GeneratorFunction',
                         'BuiltinFunction', 'PythonFunction', 'PythonMethod')


def _el_call(func, args):
    """Call func with EL's (interp, args) calling convention if it's an EL
    callable, otherwise call it as a plain Python callable. Needed because
    functions like starmap() that star-unpack arguments (func(*args)) use
    the plain-Python convention, which an EL Function object does not
    natively accept."""
    if _is_el_callable(func) and _interp_ref is not None:
        return func(_interp_ref, list(args))
    return func(*args)


def _el_unary(func):
    """Wrap a single-argument EL/Python callable so it's safe to hand to a
    Python itertools function that will call it as plain_fn(x). Needed for
    the same reason as _el_call: an EL Function object only accepts the
    (interp, args) calling convention."""
    if func is None or not _is_el_callable(func):
        return func
    return lambda x: _el_call(func, [x])


def _el_binary(func):
    """Same as _el_unary, but for a two-argument callable (e.g.
    accumulate's func(a, b))."""
    if func is None or not _is_el_callable(func):
        return func
    return lambda a, b: _el_call(func, [a, b])


def _raw_to_python(value):
    # Like el_to_python, but leaves an ELInstance (at any nesting
    # depth inside a list/tuple) alone instead of flattening it to a
    # plain dict of its fields - every function below that accepts an
    # "iterable" argument is tagged _el_raw_args so its elements keep
    # their real identity/class, instead of the generic FFI argument
    # conversion silently reducing each one to a lossy dict copy
    # before the real itertools function ever sees them.
    if type(value).__name__ == 'ELInstance':
        return value
    if isinstance(value, list):
        return [_raw_to_python(v) for v in value]
    if isinstance(value, tuple):
        return tuple(_raw_to_python(v) for v in value)
    if isinstance(value, dict):
        return {k: _raw_to_python(v) for k, v in value.items()}
    from el.ffi import el_to_python
    return el_to_python(value)


def _raw_iterable(iterable):
    # Only lists/tuples need the recursive treatment - any other
    # iterable (a generator, a real Python iterator, an already-tagged
    # raw result from another itertools call, etc.) is passed through
    # untouched.
    if isinstance(iterable, (list, tuple)):
        return _raw_to_python(iterable)
    return iterable


# Infinite iterators
def count(start=0, step=1):
    """
    Return count iterator starting from start with given step.

    Args:
        start: Starting value (default: 0)
        step: Step size (default: 1)

    Returns:
        Infinite iterator

    Example:
        for i in itertools.count(10, 2):
            if i > 20: break
            print(i)  # 10, 12, 14, 16, 18, 20
    """
    return _itertools_module.count(start, step)

count._python_type = _itertools_module.count

def cycle(interp, iterable):
    """
    Return iterator that cycles through iterable indefinitely.

    Args:
        iterable: Sequence to cycle through

    Returns:
        Infinite iterator

    Example:
        cycler = itertools.cycle([1, 2, 3])
        # Yields: 1, 2, 3, 1, 2, 3, ...
    """
    return _itertools_module.cycle(_raw_iterable(iterable))


cycle._el_raw_args = True
cycle._python_type = _itertools_module.cycle

def repeat(obj, times=None):
    """
    Return iterator that repeats object.

    Args:
        obj: Object to repeat
        times: Number of times to repeat (None = infinite)

    Returns:
        Iterator

    Example:
        list(itertools.repeat("A", 3))  # ['A', 'A', 'A']
    """
    if times is None:
        return _itertools_module.repeat(obj)
    return _itertools_module.repeat(obj, times)

repeat._python_type = _itertools_module.repeat

# Combinatoric iterators
def product(interp, *iterables, repeat=1):
    """
    Cartesian product of input iterables.

    Args:
        *iterables: Variable number of iterables
        repeat: Number of times to repeat (default: 1)

    Returns:
        Iterator of tuples

    Example:
        list(itertools.product([1, 2], ['a', 'b']))
        # [(1, 'a'), (1, 'b'), (2, 'a'), (2, 'b')]
    """
    return _itertools_module.product(*[_raw_iterable(it) for it in iterables], repeat=repeat)


product._el_raw_args = True
product._python_type = _itertools_module.product


def permutations(interp, iterable, r=None):
    """
    Return successive r-length permutations of elements from iterable.

    Args:
        iterable: Input sequence
        r: Length of permutations (None = length of iterable)

    Returns:
        Iterator of tuples

    Example:
        list(itertools.permutations([1, 2, 3], 2))
        # [(1, 2), (1, 3), (2, 1), (2, 3), (3, 1), (3, 2)]
    """
    return _itertools_module.permutations(_raw_iterable(iterable), r)


permutations._el_raw_args = True
permutations._python_type = _itertools_module.permutations


def combinations(interp, iterable, r):
    """
    Return r-length combinations of elements from iterable.

    Args:
        iterable: Input sequence
        r: Length of combinations

    Returns:
        Iterator of tuples

    Example:
        list(itertools.combinations([1, 2, 3], 2))
        # [(1, 2), (1, 3), (2, 3)]
    """
    return _itertools_module.combinations(_raw_iterable(iterable), r)


combinations._el_raw_args = True
combinations._python_type = _itertools_module.combinations


def combinations_with_replacement(interp, iterable, r):
    """
    Return r-length combinations with replacement from iterable.

    Args:
        iterable: Input sequence
        r: Length of combinations

    Returns:
        Iterator of tuples

    Example:
        list(itertools.combinations_with_replacement([1, 2], 2))
        # [(1, 1), (1, 2), (2, 2)]
    """
    return _itertools_module.combinations_with_replacement(_raw_iterable(iterable), r)


combinations_with_replacement._el_raw_args = True
combinations_with_replacement._python_type = _itertools_module.combinations_with_replacement


# Terminating iterators
def accumulate(interp, iterable, func=None, initial=None):
    """
    Return iterator of accumulated results (running totals by default).

    Args:
        iterable: Input sequence
        func: Binary function (default: addition)
        initial: Initial value (Python 3.8+)

    Returns:
        Iterator

    Example:
        list(itertools.accumulate([1, 2, 3, 4]))
        # [1, 3, 6, 10]
    """
    iterable = _raw_iterable(iterable)
    func = _el_binary(func)
    if initial is not None:
        return _itertools_module.accumulate(iterable, func, initial=initial)
    elif func is not None:
        return _itertools_module.accumulate(iterable, func)
    else:
        return _itertools_module.accumulate(iterable)


accumulate._el_raw_args = True
accumulate._python_type = _itertools_module.accumulate


def pairwise(interp, iterable):
    """
    Return successive overlapping pairs from an iterable.

    Args:
        iterable: Input sequence

    Returns:
        Iterator of 2-tuples

    Example:
        list(itertools.pairwise([1, 2, 3, 4]))
        # [(1, 2), (2, 3), (3, 4)]
    """
    iterable = _raw_iterable(iterable)
    if hasattr(_itertools_module, 'pairwise'):
        return _itertools_module.pairwise(iterable)
    return _pairwise_fallback(iterable)


pairwise._el_raw_args = True
if hasattr(_itertools_module, 'pairwise'):
    pairwise._python_type = _itertools_module.pairwise


def _pairwise_fallback(iterable):
    it = iter(iterable)
    try:
        prev = next(it)
    except StopIteration:
        return
    for item in it:
        yield (prev, item)
        prev = item

def batched(interp, iterable, n, strict=False):
    """
    Batch data from the iterable into tuples of length n (Python 3.12+).
    The last batch may be shorter than n unless strict is true, in which
    case a ValueError is raised if the length of iterable isn't
    divisible by n.

    Example:
        list(itertools.batched([1, 2, 3, 4, 5], 2))
        # [(1, 2), (3, 4), (5,)]
    """
    iterable = _raw_iterable(iterable)
    if hasattr(_itertools_module, 'batched'):
        try:
            return _itertools_module.batched(iterable, n, strict=strict)
        except TypeError:
            return _itertools_module.batched(iterable, n)
    return _batched_fallback(iterable, n, strict)


batched._el_raw_args = True


def _batched_fallback(iterable, n, strict):
    if n < 1:
        raise ValueError('n must be at least one')
    it = iter(iterable)
    while True:
        batch = tuple(_itertools_module.islice(it, n))
        if not batch:
            return
        if strict and len(batch) != n:
            raise ValueError('batched(): incomplete batch')
        yield batch


def chain(interp, *iterables):
    """
    Chain multiple iterables into single iterator.

    Args:
        *iterables: Variable number of iterables

    Returns:
        Iterator

    Example:
        list(itertools.chain([1, 2], [3, 4]))
        # [1, 2, 3, 4]
    """
    return _itertools_module.chain(*[_raw_iterable(it) for it in iterables])


chain._el_raw_args = True
chain._python_type = _itertools_module.chain


def chain_from_iterable(interp, iterable):
    """
    Chain iterables from a single iterable of iterables.

    Args:
        iterable: Iterable of iterables

    Returns:
        Iterator

    Example:
        list(itertools.chain.from_iterable([[1, 2], [3, 4]]))
        # [1, 2, 3, 4]
    """
    iterable = _raw_iterable(iterable)
    if isinstance(iterable, list):
        iterable = [_raw_iterable(it) for it in iterable]
    return _itertools_module.chain.from_iterable(iterable)


chain_from_iterable._el_raw_args = True


# Real Python exposes this as itertools.chain.from_iterable(...), not a
# separate top-level chain_from_iterable() function (kept above too, for
# anyone already calling it that way) - PythonFunction.__getattr__
# proxies attribute access on the EL-visible `chain` through to this
# plain function object, so setting the attribute here is enough to make
# `itertools.chain.from_iterable(...)` work from EL code.
chain.from_iterable = chain_from_iterable


def compress(interp, data, selectors):
    """
    Filter data using selector values.

    Args:
        data: Input sequence
        selectors: Boolean selector sequence

    Returns:
        Iterator

    Example:
        list(itertools.compress([1, 2, 3, 4], [1, 0, 1, 0]))
        # [1, 3]
    """
    return _itertools_module.compress(_raw_iterable(data), _raw_iterable(selectors))


compress._el_raw_args = True
compress._python_type = _itertools_module.compress


def dropwhile(interp, predicate, iterable):
    """
    Drop elements from iterable while predicate is true.

    Args:
        predicate: Function returning boolean
        iterable: Input sequence

    Returns:
        Iterator

    Example:
        list(itertools.dropwhile(lambda x: x < 5, [1, 4, 6, 3, 8]))
        # [6, 3, 8]
    """
    return _itertools_module.dropwhile(_el_unary(predicate), _raw_iterable(iterable))


dropwhile._el_raw_args = True
dropwhile._python_type = _itertools_module.dropwhile


def filterfalse(interp, predicate, iterable):
    """
    Filter elements where predicate returns false.

    Args:
        predicate: Function returning boolean (or None)
        iterable: Input sequence

    Returns:
        Iterator

    Example:
        list(itertools.filterfalse(lambda x: x % 2, [1, 2, 3, 4]))
        # [2, 4]
    """
    return _itertools_module.filterfalse(_el_unary(predicate), _raw_iterable(iterable))


filterfalse._el_raw_args = True
filterfalse._python_type = _itertools_module.filterfalse


def groupby(interp, iterable, key=None):
    """
    Group consecutive elements by key function.

    Args:
        iterable: Input sequence
        key: Key function (default: identity)

    Returns:
        Iterator of (key, group) tuples

    Example:
        data = [1, 1, 2, 2, 3]
        for k, g in itertools.groupby(data):
            print(k, list(g))  # 1 [1, 1], 2 [2, 2], 3 [3]
    """
    return _itertools_module.groupby(_raw_iterable(iterable), _el_unary(key))


groupby._el_raw_args = True
groupby._python_type = _itertools_module.groupby


def islice(interp, iterable, *args):
    """
    Return iterator with selected slice of iterable.

    Args:
        iterable: Input sequence
        *args: stop or (start, stop[, step])

    Returns:
        Iterator

    Example:
        list(itertools.islice([1, 2, 3, 4, 5], 2, 4))
        # [3, 4]
    """
    return _itertools_module.islice(_raw_iterable(iterable), *args)


islice._el_raw_args = True
islice._python_type = _itertools_module.islice


def starmap(interp, func, iterable):
    """
    Apply function using arguments from iterable.

    Args:
        func: Function to apply
        iterable: Iterable of argument tuples

    Returns:
        Iterator

    Example:
        list(itertools.starmap(pow, [(2, 3), (3, 2)]))
        # [8, 9]
    """
    return (_el_call(func, args) for args in _raw_iterable(iterable))


starmap._el_raw_args = True


def takewhile(interp, predicate, iterable):
    """
    Take elements from iterable while predicate is true.

    Args:
        predicate: Function returning boolean
        iterable: Input sequence

    Returns:
        Iterator

    Example:
        list(itertools.takewhile(lambda x: x < 5, [1, 4, 6, 3, 8]))
        # [1, 4]
    """
    return _itertools_module.takewhile(_el_unary(predicate), _raw_iterable(iterable))


takewhile._el_raw_args = True
takewhile._python_type = _itertools_module.takewhile


def tee(interp, iterable, n=2):
    """
    Return n independent iterators from single iterable.

    Args:
        iterable: Input sequence
        n: Number of iterators to create (default: 2)

    Returns:
        Tuple of n iterators

    Example:
        it1, it2 = itertools.tee([1, 2, 3])
        list(it1)  # [1, 2, 3]
        list(it2)  # [1, 2, 3]
    """
    return _itertools_module.tee(_raw_iterable(iterable), n)


tee._el_raw_args = True


def zip_longest(interp, *iterables, fillvalue=None):
    """
    Zip iterables with longest length, filling missing values.

    Args:
        *iterables: Variable number of iterables
        fillvalue: Value for missing elements (default: None)

    Returns:
        Iterator of tuples

    Example:
        list(itertools.zip_longest([1, 2], ['a', 'b', 'c'], fillvalue=0))
        # [(1, 'a'), (2, 'b'), (0, 'c')]
    """
    return _itertools_module.zip_longest(*[_raw_iterable(it) for it in iterables], fillvalue=fillvalue)


zip_longest._el_raw_args = True
zip_longest._python_type = _itertools_module.zip_longest

__all__ = [
    # Infinite iterators
    'count', 'cycle', 'repeat',
    # Combinatoric iterators
    'product', 'permutations', 'combinations', 'combinations_with_replacement',
    # Terminating iterators
    'accumulate', 'chain', 'chain_from_iterable', 'compress',
    'dropwhile', 'filterfalse', 'groupby', 'islice',
    'starmap', 'takewhile', 'tee', 'zip_longest', 'pairwise', 'batched'
]
