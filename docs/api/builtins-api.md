# Built-in Functions API Reference

This document provides a complete reference for all EL built-in functions.

## Table of Contents

- [Type Conversion](#type-conversion)
- [I/O Functions](#io-functions)
- [Numeric Functions](#numeric-functions)
- [Sequence Functions](#sequence-functions)
- [String Functions](#string-functions)
- [Dictionary Functions](#dictionary-functions)
- [Set Functions](#set-functions)
- [Higher-Order Functions](#higher-order-functions)
- [Utility Functions](#utility-functions)
- [Decorators](#decorators)

---

## Type Conversion

### `int(x)`
Convert value to integer.

**Parameters:**
- `x` - Value to convert (string, float, or int)

**Returns:** Integer value

**Examples:**
```python
int("42")      # 42
int(3.14)      # 3
int(True)      # 1
```

### `float(x)`
Convert value to floating point.

**Parameters:**
- `x` - Value to convert

**Returns:** Float value

### `str(x)`
Convert value to string.

**Parameters:**
- `x` - Value to convert

**Returns:** String representation

### `bool(x)`
Convert value to boolean.

**Parameters:**
- `x` - Value to convert

**Returns:** Boolean value

**Truthiness Rules:**
- `False`, `None`, `0`, `0.0`, `""`, `[]`, `{}` → `False`
- All other values → `True`

### `list(x=None)`
Convert iterable to list or create empty list.

**Parameters:**
- `x` - Iterable to convert (optional)

**Returns:** List

**Examples:**
```python
list()              # []
list("abc")         # ["a", "b", "c"]
list(range(3))      # [0, 1, 2]
```

### `set(x=None)`
Convert iterable to set or create empty set.

**Parameters:**
- `x` - Iterable to convert (optional)

**Returns:** Set

### `type(x)`
Get the type name of a value.

**Parameters:**
- `x` - Value to inspect

**Returns:** String representation of type name

**Examples:**
```python
type(42)        # "int"
type("hello")   # "str"
type([1, 2])    # "list"
```

---

## I/O Functions

### `print(*args)`
Print values to standard output.

**Parameters:**
- `*args` - Values to print (variadic)

**Returns:** None

**Examples:**
```python
print("Hello")              # Hello
print("x =", 42)           # x = 42
print(1, 2, 3)             # 1 2 3
```

### `input(prompt="")`
Read a line from standard input.

**Parameters:**
- `prompt` - Optional prompt to display

**Returns:** String (user input)

**Examples:**
```python
name = input("Enter name: ")
age = int(input("Enter age: "))
```

---

## Numeric Functions

### `abs(x)`
Return absolute value.

**Parameters:**
- `x` - Numeric value

**Returns:** Absolute value

**Examples:**
```python
abs(-5)     # 5
abs(3.14)   # 3.14
```

### `min(*args)` or `min(iterable)`
Return minimum value.

**Parameters:**
- `*args` - Multiple values OR
- `iterable` - Single iterable

**Returns:** Minimum value

**Examples:**
```python
min(1, 5, 3)        # 1
min([1, 5, 3])      # 1
```

### `max(*args)` or `max(iterable)`
Return maximum value.

**Parameters:**
- `*args` - Multiple values OR
- `iterable` - Single iterable

**Returns:** Maximum value

### `sum(iterable)`
Return sum of numeric iterable.

**Parameters:**
- `iterable` - Sequence of numbers

**Returns:** Sum

**Examples:**
```python
sum([1, 2, 3, 4])   # 10
sum(range(5))       # 10
```

---

## Sequence Functions

### `len(x)`
Return length of a sequence.

**Parameters:**
- `x` - Sequence (list, string, dict, set, etc.)

**Returns:** Integer length

**Examples:**
```python
len([1, 2, 3])      # 3
len("hello")        # 5
len({"a": 1})       # 1
```

### `range(*args)`
Generate range of integers.

**Signatures:**
- `range(stop)` - 0 to stop-1
- `range(start, stop)` - start to stop-1
- `range(start, stop, step)` - start to stop-1 by step

**Returns:** List of integers

**Examples:**
```python
range(5)            # [0, 1, 2, 3, 4]
range(2, 5)         # [2, 3, 4]
range(0, 10, 2)     # [0, 2, 4, 6, 8]
```

### `enumerate(seq)`
Return list of (index, value) tuples.

**Parameters:**
- `seq` - Sequence to enumerate

**Returns:** List of tuples

**Examples:**
```python
enumerate(["a", "b", "c"])  # [(0, "a"), (1, "b"), (2, "c")]
```

### `zip(a, b)`
Combine two sequences into list of tuples.

**Parameters:**
- `a` - First sequence
- `b` - Second sequence

**Returns:** List of tuples (pairs)

**Examples:**
```python
zip([1, 2, 3], ["a", "b", "c"])  # [(1, "a"), (2, "b"), (3, "c")]
```

### `reversed(x)`
Return reversed list.

**Parameters:**
- `x` - Sequence to reverse

**Returns:** Reversed list

**Examples:**
```python
reversed([1, 2, 3])     # [3, 2, 1]
reversed("abc")         # ["c", "b", "a"]
```

### `append(lst, item)`
Append item to list (functional style).

**Parameters:**
- `lst` - List to modify
- `item` - Item to append

**Returns:** Modified list

**Examples:**
```python
x = [1, 2]
append(x, 3)    # [1, 2, 3]
```

### `pop(lst, idx=None)`
Remove and return item from list.

**Parameters:**
- `lst` - List to modify
- `idx` - Index to pop (default: last item)

**Returns:** Popped item

**Examples:**
```python
x = [1, 2, 3]
pop(x)          # 3 (x is now [1, 2])
pop(x, 0)       # 1 (x is now [2])
```

---

## String Functions

### `join(sep, items)`
Join sequence with separator.

**Parameters:**
- `sep` - Separator string
- `items` - Sequence of items to join

**Returns:** Joined string

**Examples:**
```python
join(", ", [1, 2, 3])       # "1, 2, 3"
join("", ["a", "b"])        # "ab"
```

### `split(s, sep=None)`
Split string into list.

**Parameters:**
- `s` - String to split
- `sep` - Separator (default: whitespace)

**Returns:** List of strings

**Examples:**
```python
split("a b c")              # ["a", "b", "c"]
split("a,b,c", ",")         # ["a", "b", "c"]
```

### `replace(s, old, new)`
Replace substring.

**Parameters:**
- `s` - Original string
- `old` - Substring to replace
- `new` - Replacement

**Returns:** Modified string

**Examples:**
```python
replace("hello", "l", "L")  # "heLLo"
```

### `strip(s)`, `lstrip(s)`, `rstrip(s)`
Remove whitespace from string.

**Parameters:**
- `s` - String to strip

**Returns:** Stripped string

**Examples:**
```python
strip("  hello  ")      # "hello"
lstrip("  hello  ")     # "hello  "
rstrip("  hello  ")     # "  hello"
```

### `upper(s)`, `lower(s)`, `title(s)`
Change string case.

**Parameters:**
- `s` - String to modify

**Returns:** Modified string

**Examples:**
```python
upper("hello")      # "HELLO"
lower("HELLO")      # "hello"
title("hello")      # "Hello"
```

### `find(s, sub)`
Find substring position.

**Parameters:**
- `s` - String to search
- `sub` - Substring to find

**Returns:** Index of first occurrence, or -1 if not found

**Examples:**
```python
find("hello", "ll")     # 2
find("hello", "x")      # -1
```

### `count(s, sub)`
Count substring occurrences.

**Parameters:**
- `s` - String to search
- `sub` - Substring to count

**Returns:** Number of occurrences

### `splitlines(s)`
Split string at line breaks.

**Parameters:**
- `s` - String to split

**Returns:** List of lines

### `isdigit(s)`, `isalpha(s)`, `isspace(s)`
Check string character type.

**Parameters:**
- `s` - String to check

**Returns:** Boolean

**Examples:**
```python
isdigit("123")      # True
isalpha("abc")      # True
isspace("   ")      # True
```

---

## Dictionary Functions

### `dict_keys(d)`
Get dictionary keys.

**Parameters:**
- `d` - Dictionary

**Returns:** List of keys

**Examples:**
```python
dict_keys({"a": 1, "b": 2})     # ["a", "b"]
```

### `dict_values(d)`
Get dictionary values.

**Parameters:**
- `d` - Dictionary

**Returns:** List of values

### `dict_items(d)`
Get dictionary items as (key, value) tuples.

**Parameters:**
- `d` - Dictionary

**Returns:** List of tuples

**Examples:**
```python
dict_items({"a": 1, "b": 2})    # [("a", 1), ("b", 2)]
```

### `dict_get(d, key, default=None)`
Get dictionary value with default.

**Parameters:**
- `d` - Dictionary
- `key` - Key to lookup
- `default` - Default value if key not found

**Returns:** Value or default

**Examples:**
```python
d = {"a": 1}
dict_get(d, "a")        # 1
dict_get(d, "b", 0)     # 0
```

---

## Set Functions

### `set_union(a, b)`
Union of two sets.

**Parameters:**
- `a`, `b` - Sets or iterables

**Returns:** Set union

**Examples:**
```python
set_union({1, 2}, {2, 3})   # {1, 2, 3}
```

### `set_intersection(a, b)`
Intersection of two sets.

**Parameters:**
- `a`, `b` - Sets or iterables

**Returns:** Set intersection

**Examples:**
```python
set_intersection({1, 2}, {2, 3})    # {2}
```

### `set_difference(a, b)`
Difference of two sets.

**Parameters:**
- `a`, `b` - Sets or iterables

**Returns:** Set difference (items in a but not in b)

**Examples:**
```python
set_difference({1, 2}, {2, 3})      # {1}
```

---

## Higher-Order Functions

### `map(fn, seq)`
Apply function to each element.

**Parameters:**
- `fn` - Function to apply
- `seq` - Sequence to map over

**Returns:** List of results

**Examples:**
```python
map(lambda x: x * 2, [1, 2, 3])     # [2, 4, 6]
```

### `filter(fn, seq)`
Filter sequence by predicate.

**Parameters:**
- `fn` - Predicate function (returns bool)
- `seq` - Sequence to filter

**Returns:** List of matching elements

**Examples:**
```python
filter(lambda x: x > 2, [1, 2, 3, 4])   # [3, 4]
```

### `sorted(seq, key=None, reverse=False)`
Return sorted list.

**Parameters:**
- `seq` - Sequence to sort
- `key` - Key function for sorting (optional)
- `reverse` - Sort descending if True

**Returns:** Sorted list

**Examples:**
```python
sorted([3, 1, 2])                       # [1, 2, 3]
sorted([3, 1, 2], reverse=True)         # [3, 2, 1]
sorted(["ab", "abc", "a"], key=len)    # ["a", "ab", "abc"]
```

### `reduce(fn, seq, initial=None)`
Reduce sequence to single value.

**Parameters:**
- `fn` - Binary function (takes 2 args)
- `seq` - Sequence to reduce
- `initial` - Initial accumulator value (optional)

**Returns:** Reduced value

**Examples:**
```python
reduce(lambda a, b: a + b, [1, 2, 3, 4])    # 10
```

---

## Utility Functions

### `any(seq)`
Return True if any element is truthy.

**Parameters:**
- `seq` - Sequence to check

**Returns:** Boolean

**Examples:**
```python
any([False, True, False])   # True
any([False, False])         # False
```

### `all(seq)`
Return True if all elements are truthy.

**Parameters:**
- `seq` - Sequence to check

**Returns:** Boolean

**Examples:**
```python
all([True, True, True])     # True
all([True, False])          # False
```

### `isinstance(obj, cls)`
Check if object is instance of class.

**Parameters:**
- `obj` - Object to check
- `cls` - Class to check against

**Returns:** Boolean

**Examples:**
```python
class Point:
    pass

p = Point()
isinstance(p, Point)    # True
```

### `gather(*coros)`
Run async coroutines concurrently (async context only).

**Parameters:**
- `*coros` - Coroutines to run

**Returns:** List of results

**Examples:**
```python
async def fetch(n):
    return n * 2

async def main():
    results = await gather(fetch(1), fetch(2), fetch(3))
    # results = [2, 4, 6]
```

---

## Decorators

### `@property`
Create property descriptor with getter/setter/deleter.

**Usage:**
```python
class Circle:
    def __init__(self, radius):
        self._radius = radius
    
    @property
    def area(self):
        return 3.14 * self._radius ** 2
    
    @area.setter
    def area(self, value):
        self._radius = (value / 3.14) ** 0.5

c = Circle(5)
print(c.area)       # 78.5
c.area = 100
print(c._radius)    # ~5.64
```

### `@staticmethod`
Create static method (no self parameter).

**Usage:**
```python
class Math:
    @staticmethod
    def add(a, b):
        return a + b

Math.add(2, 3)      # 5
```

### `@classmethod`
Create class method (receives class as first parameter).

**Usage:**
```python
class MyClass:
    count = 0
    
    @classmethod
    def increment(cls):
        cls.count += 1

MyClass.increment()
print(MyClass.count)    # 1
```

---

## Performance Notes

**Fast operations** (O(1) or O(n)):
- Type conversions: `int()`, `str()`, `bool()`
- Basic functions: `len()`, `type()`, `abs()`
- List operations: `append()`, `pop()`

**Moderate operations** (O(n log n)):
- `sorted()` - uses Python's Timsort

**Potentially slow operations**:
- `reversed()` - creates copy
- String operations - create new strings
- `map()`, `filter()` - process entire sequence

---

## See Also

- **[interpreter-api.md](interpreter-api.md)** - Core interpreter API
- **[docs/language.md](../language.md)** - Language specification
- **[docs/examples/](../examples/)** - Code examples

---

**Last Updated**: Documentation Phase (October 2025)
