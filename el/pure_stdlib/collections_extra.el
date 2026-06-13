# Advanced collection types for EL.
# Implements Counter, defaultdict, OrderedDict, deque, and namedtuple.
# All implementations are pure EL with no Python dependencies.


# ============================================================================
# COUNTER - Dict subclass for counting hashable objects
# ============================================================================

def Counter(iterable=null):
    # Create a Counter object (dict with default 0 for missing keys).
    #
    # Args:
    #   iterable: Optional sequence to count
    #
    # Returns:
    #   Dict mapping elements to counts
    #
    # Example:
    #   c = Counter(["a", "b", "a", "c", "b", "a"])
    #   # Returns: {"a": 3, "b": 2, "c": 1}

    counts = {}

    if iterable != null:
        i = 0
        while i < len(iterable):
            item = iterable[i]
            if item in counts:
                counts[item] = counts[item] + 1
            else:
                counts[item] = 1
            i = i + 1

    return counts


def counter_most_common(counter, n=null):
    # Get n most common elements with their counts.
    #
    # Args:
    #   counter: Counter dict
    #   n: Optional number of elements (null = all)
    #
    # Returns:
    #   List of (element, count) tuples, sorted by count descending
    #
    # Example:
    #   c = Counter(["a", "a", "b", "c", "c", "c"])
    #   counter_most_common(c, 2)  # [("c", 3), ("a", 2)]

    # Convert to list of tuples
    items = []
    for key in counter:
        items = items + [(key, counter[key])]

    # Sort by count (descending)
    items = _counter_sort_by_count(items)

    # Return top n if specified
    if n != null:
        return items[:n]
    return items


def _counter_sort_by_count(items):
    # Sort list of (element, count) tuples by count descending.
    # Uses simple bubble sort for pure EL implementation.

    if len(items) <= 1:
        return items

    result = items[:]  # Copy list
    n = len(result)

    i = 0
    while i < n - 1:
        j = 0
        while j < n - i - 1:
            # Compare counts (index 1 of tuple)
            if result[j][1] < result[j + 1][1]:
                # Swap
                temp = result[j]
                result[j] = result[j + 1]
                result[j + 1] = temp
            j = j + 1
        i = i + 1

    return result


def counter_update(counter, iterable):
    # Update counter with elements from iterable.
    #
    # Args:
    #   counter: Counter dict to update
    #   iterable: Sequence of elements to count
    #
    # Returns:
    #   Updated counter (modifies in place)
    #
    # Example:
    #   c = Counter(["a", "b"])
    #   counter_update(c, ["a", "c"])  # {"a": 2, "b": 1, "c": 1}

    i = 0
    while i < len(iterable):
        item = iterable[i]
        if item in counter:
            counter[item] = counter[item] + 1
        else:
            counter[item] = 1
        i = i + 1

    return counter


def counter_subtract(counter, iterable):
    # Subtract counts from iterable (can go negative).
    #
    # Args:
    #   counter: Counter dict to update
    #   iterable: Sequence of elements to subtract
    #
    # Returns:
    #   Updated counter (modifies in place)
    #
    # Example:
    #   c = Counter(["a", "a", "b"])
    #   counter_subtract(c, ["a", "c"])  # {"a": 1, "b": 1, "c": -1}

    i = 0
    while i < len(iterable):
        item = iterable[i]
        if item in counter:
            counter[item] = counter[item] - 1
        else:
            counter[item] = -1
        i = i + 1

    return counter


def counter_total(counter):
    # Sum of all counts.
    #
    # Args:
    #   counter: Counter dict
    #
    # Returns:
    #   Total of all counts
    #
    # Example:
    #   c = Counter(["a", "a", "b"])
    #   counter_total(c)  # 3

    total = 0
    for key in counter:
        total = total + counter[key]
    return total


# ============================================================================
# DEFAULTDICT - Dict with default factory function
# ============================================================================

def defaultdict(default_factory):
    # Create a defaultdict-like object (dict + default factory).
    #
    # Args:
    #   default_factory: Function to call for missing keys
    #
    # Returns:
    #   Tuple of (dict, default_factory) representing defaultdict
    #
    # Example:
    #   dd = defaultdict(lambda: 0)
    #   value = defaultdict_get(dd, "missing")  # Returns: 0

    return [{}, default_factory]


def defaultdict_get(dd, key):
    # Get value from defaultdict, using factory if missing.
    #
    # Args:
    #   dd: Defaultdict tuple (dict, factory)
    #   key: Key to look up
    #
    # Returns:
    #   Value for key, or default from factory
    #
    # Example:
    #   dd = defaultdict(lambda: [])
    #   defaultdict_get(dd, "new")  # Returns: []

    dict_obj = dd[0]
    factory = dd[1]

    if key in dict_obj:
        return dict_obj[key]
    else:
        # Call factory function
        default_val = factory()
        dict_obj[key] = default_val
        return default_val


def defaultdict_set(dd, key, value):
    # Set value in defaultdict.
    #
    # Args:
    #   dd: Defaultdict tuple (dict, factory)
    #   key: Key to set
    #   value: Value to store
    #
    # Returns:
    #   The defaultdict (for chaining)
    #
    # Example:
    #   dd = defaultdict(lambda: 0)
    #   defaultdict_set(dd, "key", 42)

    dd[0][key] = value
    return dd


def defaultdict_dict(dd):
    # Get underlying dict from defaultdict.
    #
    # Args:
    #   dd: Defaultdict tuple
    #
    # Returns:
    #   The underlying dictionary
    #
    # Example:
    #   dd = defaultdict(lambda: 0)
    #   d = defaultdict_dict(dd)

    return dd[0]


# ============================================================================
# ORDEREDDICT - Dict that remembers insertion order
# ============================================================================

def OrderedDict(items=null):
    # Create an OrderedDict (dict + keys list for order).
    #
    # Args:
    #   items: Optional list of (key, value) tuples
    #
    # Returns:
    #   Tuple of (dict, keys_list) representing OrderedDict
    #
    # Example:
    #   od = OrderedDict([("a", 1), ("b", 2)])
    #   # Keys will be in order: ["a", "b"]

    dict_obj = {}
    keys_list = []

    if items != null:
        i = 0
        while i < len(items):
            pair = items[i]
            key = pair[0]
            value = pair[1]

            if key not in dict_obj:
                keys_list = keys_list + [key]

            dict_obj[key] = value
            i = i + 1

    return [dict_obj, keys_list]


def ordereddict_set(od, key, value):
    # Set value in OrderedDict.
    #
    # Args:
    #   od: OrderedDict tuple (dict, keys)
    #   key: Key to set
    #   value: Value to store
    #
    # Returns:
    #   The OrderedDict (for chaining)
    #
    # Example:
    #   od = OrderedDict()
    #   ordereddict_set(od, "a", 1)

    dict_obj = od[0]
    keys_list = od[1]

    if key not in dict_obj:
        od[1] = keys_list + [key]

    dict_obj[key] = value
    return od


def ordereddict_get(od, key, default=null):
    # Get value from OrderedDict.
    #
    # Args:
    #   od: OrderedDict tuple
    #   key: Key to look up
    #   default: Value if key not found
    #
    # Returns:
    #   Value for key or default
    #
    # Example:
    #   od = OrderedDict([("a", 1)])
    #   ordereddict_get(od, "a")  # 1

    dict_obj = od[0]
    if key in dict_obj:
        return dict_obj[key]
    return default


def ordereddict_keys(od):
    # Get keys in insertion order.
    #
    # Args:
    #   od: OrderedDict tuple
    #
    # Returns:
    #   List of keys in insertion order
    #
    # Example:
    #   od = OrderedDict([("b", 2), ("a", 1)])
    #   ordereddict_keys(od)  # ["b", "a"]

    return od[1]


def ordereddict_values(od):
    # Get values in insertion order.
    #
    # Args:
    #   od: OrderedDict tuple
    #
    # Returns:
    #   List of values in key insertion order
    #
    # Example:
    #   od = OrderedDict([("b", 2), ("a", 1)])
    #   ordereddict_values(od)  # [2, 1]

    dict_obj = od[0]
    keys_list = od[1]

    values = []
    i = 0
    while i < len(keys_list):
        key = keys_list[i]
        values = values + [dict_obj[key]]
        i = i + 1

    return values


def ordereddict_items(od):
    # Get (key, value) tuples in insertion order.
    #
    # Args:
    #   od: OrderedDict tuple
    #
    # Returns:
    #   List of (key, value) tuples
    #
    # Example:
    #   od = OrderedDict([("b", 2), ("a", 1)])
    #   ordereddict_items(od)  # [("b", 2), ("a", 1)]

    dict_obj = od[0]
    keys_list = od[1]

    items = []
    i = 0
    while i < len(keys_list):
        key = keys_list[i]
        items = items + [(key, dict_obj[key])]
        i = i + 1

    return items


def ordereddict_popitem(od, last=true):
    # Remove and return [key, value] pair.
    #
    # Args:
    #   od: OrderedDict tuple
    #   last: If true, pop last item (LIFO); if false, pop first (FIFO)
    #
    # Returns:
    #   Tuple of (key, value)
    #
    # Example:
    #   od = OrderedDict([("a", 1), ("b", 2)])
    #   ordereddict_popitem(od)  # ("b", 2)

    dict_obj = od[0]
    keys_list = od[1]

    if len(keys_list) == 0:
        raise Exception("OrderedDict is empty")

    if last:
        key = keys_list[-1]
        od[1] = keys_list[:-1]
    else:
        key = keys_list[0]
        od[1] = keys_list[1:]

    value = dict_obj[key]
    # Remove from dict - need to create new dict without the key
    new_dict = {}
    for k in dict_obj:
        if k != key:
            new_dict[k] = dict_obj[k]
    od[0] = new_dict

    return [key, value]


# ============================================================================
# DEQUE - Double-ended queue
# ============================================================================

def deque(iterable=null, maxlen=null):
    # Create a double-ended queue.
    #
    # Args:
    #   iterable: Optional initial elements
    #   maxlen: Optional max size (null = unbounded)
    #
    # Returns:
    #   Tuple of (list, maxlen) representing deque
    #
    # Example:
    #   dq = deque([1, 2, 3])
    #   dq = deque([], maxlen=5)

    items = []

    if iterable != null:
        items = list(iterable)

        # Enforce maxlen if specified
        if maxlen != null and len(items) > maxlen:
            items = items[-maxlen:]

    return [items, maxlen]


def deque_append(dq, item):
    # Add item to right end of deque.
    #
    # Args:
    #   dq: Deque tuple
    #   item: Item to append
    #
    # Returns:
    #   The deque (for chaining)
    #
    # Example:
    #   dq = deque([1, 2])
    #   deque_append(dq, 3)  # [1, 2, 3]

    items = dq[0]
    maxlen = dq[1]

    items = items + [item]

    # Enforce maxlen if specified
    if maxlen != null and len(items) > maxlen:
        items = items[1:]

    dq[0] = items
    return dq


def deque_appendleft(dq, item):
    # Add item to left end of deque.
    #
    # Args:
    #   dq: Deque tuple
    #   item: Item to prepend
    #
    # Returns:
    #   The deque (for chaining)
    #
    # Example:
    #   dq = deque([2, 3])
    #   deque_appendleft(dq, 1)  # [1, 2, 3]

    items = dq[0]
    maxlen = dq[1]

    items = [item] + items

    # Enforce maxlen if specified
    if maxlen != null and len(items) > maxlen:
        items = items[:-1]

    dq[0] = items
    return dq


def deque_pop(dq):
    # Remove and return item from right end.
    #
    # Args:
    #   dq: Deque tuple
    #
    # Returns:
    #   The rightmost item
    #
    # Example:
    #   dq = deque([1, 2, 3])
    #   deque_pop(dq)  # Returns 3, deque is [1, 2]

    items = dq[0]

    if len(items) == 0:
        raise Exception("pop from empty deque")

    item = items[-1]
    dq[0] = items[:-1]
    return item


def deque_popleft(dq):
    # Remove and return item from left end.
    #
    # Args:
    #   dq: Deque tuple
    #
    # Returns:
    #   The leftmost item
    #
    # Example:
    #   dq = deque([1, 2, 3])
    #   deque_popleft(dq)  # Returns 1, deque is [2, 3]

    items = dq[0]

    if len(items) == 0:
        raise Exception("pop from empty deque")

    item = items[0]
    dq[0] = items[1:]
    return item


def deque_extend(dq, iterable):
    # Extend right side with iterable.
    #
    # Args:
    #   dq: Deque tuple
    #   iterable: Items to append
    #
    # Returns:
    #   The deque (for chaining)
    #
    # Example:
    #   dq = deque([1, 2])
    #   deque_extend(dq, [3, 4])  # [1, 2, 3, 4]

    i = 0
    while i < len(iterable):
        deque_append(dq, iterable[i])
        i = i + 1

    return dq


def deque_extendleft(dq, iterable):
    # Extend left side with iterable (reverses order).
    #
    # Args:
    #   dq: Deque tuple
    #   iterable: Items to prepend
    #
    # Returns:
    #   The deque (for chaining)
    #
    # Example:
    #   dq = deque([3, 4])
    #   deque_extendleft(dq, [1, 2])  # [2, 1, 3, 4]

    i = 0
    while i < len(iterable):
        deque_appendleft(dq, iterable[i])
        i = i + 1

    return dq


def deque_rotate(dq, n=1):
    # Rotate deque n steps to the right.
    #
    # Args:
    #   dq: Deque tuple
    #   n: Steps to rotate (negative = rotate left)
    #
    # Returns:
    #   The deque (for chaining)
    #
    # Example:
    #   dq = deque([1, 2, 3, 4])
    #   deque_rotate(dq, 1)  # [4, 1, 2, 3]

    items = dq[0]
    size = len(items)

    if size == 0:
        return dq

    # Normalize n to range [0, size)
    n = n % size

    if n == 0:
        return dq

    # Rotate by slicing
    dq[0] = items[-n:] + items[:-n]
    return dq


def deque_clear(dq):
    # Remove all elements.
    #
    # Args:
    #   dq: Deque tuple
    #
    # Returns:
    #   The deque (for chaining)
    #
    # Example:
    #   dq = deque([1, 2, 3])
    #   deque_clear(dq)  # []

    dq[0] = []
    return dq


def deque_list(dq):
    # Get underlying list.
    #
    # Args:
    #   dq: Deque tuple
    #
    # Returns:
    #   List of items
    #
    # Example:
    #   dq = deque([1, 2, 3])
    #   deque_list(dq)  # [1, 2, 3]

    return dq[0]


# ============================================================================
# NAMEDTUPLE - Factory for tuple subclasses with named fields
# ============================================================================

def namedtuple(typename, field_names):
    # Create a namedtuple factory (returns metadata dict).
    #
    # Args:
    #   typename: Name of the tuple type (for documentation)
    #   field_names: List of field names or space-separated string
    #
    # Returns:
    #   Metadata dict with typename and fields
    #
    # Example:
    #   Point = namedtuple("Point", ["x", "y"])
    #   p = namedtuple_make(Point, [3, 4])

    # Parse field names if string
    fields = field_names
    if type(field_names) == "str":
        fields = field_names.split(" ")
        # Remove empty strings
        cleaned = []
        i = 0
        while i < len(fields):
            if fields[i] != "":
                cleaned = cleaned + [fields[i]]
            i = i + 1
        fields = cleaned

    # Return metadata dict
    return {"_typename": typename, "_fields": fields}


def namedtuple_make(nt_type, values):
    # Create namedtuple instance from type and values.
    #
    # Args:
    #   nt_type: Namedtuple type (from namedtuple())
    #   values: List of field values
    #
    # Returns:
    #   Namedtuple instance dict
    #
    # Example:
    #   Point = namedtuple("Point", ["x", "y"])
    #   p = namedtuple_make(Point, [3, 4])

    typename = nt_type["_typename"]
    fields = nt_type["_fields"]

    if len(values) != len(fields):
        raise Exception("Expected " + str(len(fields)) + " arguments, got " + str(len(values)))

    # Create dict representation
    nt = {"_typename": typename, "_fields": fields}

    i = 0
    while i < len(fields):
        nt[fields[i]] = values[i]
        i = i + 1

    return nt


def namedtuple_get(nt, field):
    # Get field value from namedtuple.
    #
    # Args:
    #   nt: Namedtuple instance
    #   field: Field name
    #
    # Returns:
    #   Value of field
    #
    # Example:
    #   Point = namedtuple("Point", ["x", "y"])
    #   p = Point(3, 4)
    #   namedtuple_get(p, "x")  # 3

    if field not in nt:
        raise Exception("Field '" + field + "' not found")
    return nt[field]


def namedtuple_asdict(nt):
    # Convert namedtuple to regular dict.
    #
    # Args:
    #   nt: Namedtuple instance
    #
    # Returns:
    #   Dict with field names as keys
    #
    # Example:
    #   Point = namedtuple("Point", ["x", "y"])
    #   p = Point(3, 4)
    #   namedtuple_asdict(p)  # {"x": 3, "y": 4}

    result = {}
    fields = nt["_fields"]

    i = 0
    while i < len(fields):
        field = fields[i]
        result[field] = nt[field]
        i = i + 1

    return result


def namedtuple_astuple(nt):
    # Convert namedtuple to regular list (EL doesn't distinguish tuple/list).
    #
    # Args:
    #   nt: Namedtuple instance
    #
    # Returns:
    #   List of values in field order
    #
    # Example:
    #   Point = namedtuple("Point", ["x", "y"])
    #   p = namedtuple_make(Point, [3, 4])
    #   namedtuple_astuple(p)  # [3, 4]

    fields = nt["_fields"]
    values = []

    i = 0
    while i < len(fields):
        field = fields[i]
        values = values + [nt[field]]
        i = i + 1

    return values


def namedtuple_fields(nt):
    # Get field names.
    #
    # Args:
    #   nt: Namedtuple instance
    #
    # Returns:
    #   List of field names
    #
    # Example:
    #   Point = namedtuple("Point", ["x", "y"])
    #   p = Point(3, 4)
    #   namedtuple_fields(p)  # ["x", "y"]

    return nt["_fields"]
