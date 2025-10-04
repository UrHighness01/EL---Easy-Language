# EL Language Specification (v0.2 - development)

EL is a minimal, Python-like language with significant indentation and a small set of features to keep it easy to learn.

This spec documents the syntax and semantics of EL v0.2-dev as implemented in this repository.
Recent additions: classes/instances with single inheritance and super(), with statement, match/case (OR-patterns and tuple rest), basic class patterns, dotted imports/packages, interpolated strings, and more built-ins (I/O, JSON, time, env, math & higher-order helpers).

## Lexical structure

- Whitespace: spaces and newlines are significant. Tabs are not recommended.
- Comments: start with `#` and continue to end of line.
- Strings: single or double quotes with escapes: `\n`, `\t`, `\\`, `\"`, `\'`.
    - Interpolated strings: `$"Hello {name}, {1+2}!"` evaluates expressions inside `{}` and concatenates into a single string.
- Numbers: integers (`123`) and floats (`3.14`).
- Booleans: `true`, `false`; null: `null`.
- Identifiers: `[A-Za-z_][A-Za-z0-9_]*`.
- Indentation: Blocks are delimited by indentation using spaces. The lexer emits `INDENT`/`DEDENT` tokens like Python.

## Data types

- int, float, str, bool, null
- list: `[1, 2, 3]` with zero-based indexing `a[0]` and slicing `a[start:end:step]` (omitted parts & negatives allowed)
        - List comprehension: `[expr for var in iterable]` and optional filter `[expr for var in iterable if condition]`.
            Multiple clauses are supported: `[expr for a in A if condA for b in B if condB]` (left-to-right nesting).
- dict: `{ key: value, other: value2 }` keys must be hashable (strings, numbers, bool). Duplicate keys overwrite earlier ones.
    - Dict comprehension: `{ key_expr: value_expr for var in iterable }` with optional filter `{ k: v for var in it if condition }`. If the same key appears more than once, the last wins. Multiple clauses are supported similarly to lists.
    Example:

    ```
    xs = [1,2,3,4]
    squares_even = { x: x*x for x in xs if x % 2 == 0 }
    # => {2: 4, 4: 16}
    ```
- tuple: `(a, b, c)` immutable ordered sequence. Empty `()` and multi-element with commas. Single element requires a trailing comma `(a,)`.
- set: `{1, 2, 3}` unordered collection of unique elements. Duplicates collapse. Empty set uses `set()` (since `{}` is a dict).
    - Set comprehension: `{ expr for var in iterable }` with optional filter `{ expr for var in it if cond }`. Multiple clauses are supported like lists.
    Examples:

    ```
    xs = {1, 2, 2, 3}
    # => {1, 2, 3}
    squares = { x*x for x in [1,2,3,3] }
    # => {1, 4, 9}
    combos = { a+b for a in [1,2] for b in [10,20] }
    # => {11, 12, 21, 22}
    ```
    - Destructuring with rest: a single `*name` may appear in a tuple pattern, e.g. `(a, *mid, b) = seq`. The star captures zero or more middle elements as a list. Only one `*` is allowed per pattern.
    Examples:

    ```
    (a, *rest, b) = (1,2,3,4,5)
    # a == 1, b == 5, rest == [2,3,4]

    (*all,) = (10, 20, 30)
    # all == [10,20,30]
    ```

## Operators

- Arithmetic: `+ - * / // % **`
- Comparison: `== != < <= > >=`
- Logical: `and or not`
- Grouping: `( )`
- Indexing: `[ ]`
- Augmented assignment: `+= -= *= /= //= %= **=`
    - Slices use same brackets with colons.

Operator precedence (high to low):
1. `**`
2. unary `-`, `not`
3. `* / // %`
4. `+ -`
5. `< <= > >=`
6. `== != in`  (membership groups with equality)
7. `and`
8. `or`

## Statements and blocks

- Expression statement: `expression`
- Assignment: `name = expression`
- Destructuring assignment: `(a, b) = some_sequence` and nested patterns `(a, (b, c)) = ...`. A single rest `*name` is supported in tuple patterns: `(a, *rest, b) = seq`.
- Exception handling: `try: ... except name: ... else: ... finally: ...` (name optional)
- Raising: `raise expr` where `expr` may be an exception instance or class call (`ValueError("msg")`). Bare `raise` inside an except re-raises the current exception.
- Import statements:
    - `import module` / `import module as alias`
    - Dotted imports: `import pkg.mod` and packages with `__init__.el`. Module metadata includes `__name__`, `__file__`, and packages also provide `__path__`.
    - Relative imports within packages: `from . import sub`, `from ..mod import name`.
    - `from module import name[, other][ as alias]` and `from pkg import *` (star-import). Lazy submodule loading on attribute access.
    - Extend search path with environment variable `EL_PATH` (use OS path separator) and the CLI flag `-I/--path` to add directories when invoking `el run`.
- If:

```
if condition:
    ...
elif other:
    ...
else:
    ...
```

- While:

```
while condition:
    ...
```

- For over `range` or lists:

```
for x in range(0, 5):
    ...
```

- Function definition and return:
- Class definition and instances:

```
class Point:
    def __init__(x, y):
        self.x = x
        self.y = y
    def norm():
        return (self.x*self.x + self.y*self.y) ** 0.5

p = Point(3, 4)
r = p.norm()
```

Notes:
- Methods do not declare `self`; it is injected automatically.
- Single inheritance: `class B(A): ...`.
- Use `super()` inside methods to access base methods.

- With statement:

```
class Ctx:
    def __enter__():
        return 42
    def __exit__(exc):
        return null  # return truthy to suppress exceptions

with Ctx() as x:
    print(x)
```

- Match/case statement:

```
match value:
    case 1:
        msg = 'one'
    case (a, b) if a < b:
        msg = 'tuple'
    case {"k": v}:
        msg = v
    case (a, *mid, b):
        # tuple rest binding into list mid
        msg = mid
    case 1 | 2 | 3:
        msg = 'small'
    case _:
        msg = 'other'
```

Basic class patterns:

```
class Point:
    def __init__(x, y):
        self.x = x
        self.y = y

p = Point(2, 5)
match p:
    case Point(a, b):  # positional binds to x, y (then z; else argN)
        total = a + b

class Rect:
    def __init__(w, h):
        self.w = w
        self.h = h

r = Rect(3, 4)
match r:
    case Rect(w: a, h: b):  # keyword binds by attribute name
        area = a * b
```

```
def add(a, b):
    return a + b

print(add(2, 3))
```

Blocks are introduced with `:` followed by a newline and an indented suite. Indentation must be consistent within a block.

`pass` is a no-op placeholder. `assert expr[, message]` raises an error if `expr` is falsy.
Membership: `x in collection` and `x not in collection` test containment for lists, strings, dict keys, and sets.

Loop control:

- `break` exits the nearest enclosing loop.
- `continue` jumps to the next iteration of the nearest enclosing loop.

## Functions

- Declared with `def name(params):` followed by an indented block.
- Parameters are positional; calls can use keyword arguments.
- Default values supported: `def add(a, b=10):` (evaluated at call time). Defaults are computed when the call happens, not at definition time.
- Keyword arguments: `greet("Ana", greeting="Hey")`.
- Varargs: `def f(x, *rest):` captures extra positional arguments into list `rest`.
- Keyword varargs: `def f(a, **kw):` captures extra unexpected keyword arguments into dict `kw`.
- Combination order: normal params, optional defaults, optional `*vararg`, optional `**kw`. `**kw` must be last. `*vararg` may be omitted.
- Call-site unpacking: `f(*seq, **mapping)` supported; multiple `*` and `**` are merged left-to-right; duplicate keys raise an error.
- Functions are first-class values. Closures over outer variables are supported.
- `return expr` exits the function with value. Bare `return` returns `null`.

## Built-in functions

- `print(*args)`
- `len(x)`
- `range(start, stop[, step])` returning a list
- `int(x)`, `float(x)`, `str(x)`
- `input(prompt="")`
- `sum(x)` — sum of an iterable
- `min(x)` / `min(a, b, ...)` — minimum
- `max(x)` / `max(a, b, ...)` — maximum
- `append(list, item)` — append and return list
- `pop(list[, idx])` — remove and return item
- `join(sep, items)` — join items into a string
- `split(s[, sep])` — split string into list
- `abs(x)` — absolute value
- `enumerate(list)` — list of (index, value)
- `zip(a, b)` — list of paired tuples
- `type(x)` — name of the underlying runtime type (`int`, `float`, `str`, `bool`, `list`, `dict`, `null` => `NoneType`)
 - `set([iterable])` — construct a set; `set()` yields empty set
- File I/O: `read_text(path, encoding='utf-8')`, `write_text(path, data, encoding='utf-8')`
- JSON: `json_loads(s)`, `json_dumps(obj)`
    - Convenience: `read_json(path)`, `write_json(path, obj)`
- Time: `sleep(seconds)`, `time_now()`
- OS: `getenv(name, default=None)`
 - Math: `math_pi`, `sqrt(x)`, `sin(x)`, `cos(x)`
 - Higher-order: `sorted(seq, key=None, reverse=false)`, `map(fn, seq)`, `filter(fn, seq)`
     - Logical/aggregation: `any(seq)`, `all(seq)`, `reduce(fn, seq[, initial])`
     - Strings: `replace`, `strip`, `lstrip`, `rstrip`, `find`, `count`, `upper`, `lower`, `title`, `splitlines`, `isdigit`, `isalpha`, `isspace`, `startswith`, `endswith`
     - Dicts: `keys(d)`, `values(d)`, `items(d)`
     - Sets: `union(a,b)`, `intersection(a,b)`, `difference(a,b)`

## Errors & Exceptions

- Lexing errors: invalid characters, unterminated strings
- Parse errors: unexpected tokens, missing punctuation
- Runtime errors: undefined variables, calling non-functions, indexing/slice errors, not iterable in `for`, duplicate keywords, bad unpacking.
- User exceptions: raised via `raise`; caught with `try/except`. Typed catching supported: `except ValueError as e:`. Available built-in classes: `BaseException`, `ValueError`, `RuntimeError`. Bare `raise` inside an except re-raises the current exception.
- Tracebacks: function call stack is shown on runtime errors and uncaught user exceptions. A small code excerpt (±1 line) is included for file-based scripts.

## Not yet implemented / Planned
- Generators / yield
- Richer class pattern features (nested keyword/positional combos, nested instance destructuring)
- Improved error tracebacks with expression-level positions
- Bytecode/VM backend for performance
- Standard library expansion (math functions, sorting, higher-order utils)

## Example

```
# Sum squares
sum = 0
for i in range(1, 6):
    sum = sum + i * i
print("sum:", sum)
```
