# Lint Rules Reference (generated)
This file is generated from the linter's built-in rule metadata. Do not edit by hand.

| Code | Default | Fixable | Description |
|------|---------|---------|-------------|
| L1001 | error | no | Undefined name |
| L2001 | warning | no | Unused local in function |
| L2002 | warning | no | Shadowed variable |
| L2005 | warning | no | Shadows builtin |
| L2006 | warning | yes | Unused import |
| L2007 | warning | no | Redefines imported name at module scope |
| L2008 | warning | no | Shadows imported name in inner scope |
| L2009 | warning | no | Unused module variable |
| L2010 | warning | no | Unused comprehension variable |
| L2011 | warning | no | Duplicate parameter name |
| L3001 | warning | no | Duplicate dict key in literal |
| L3002 | warning | no | Unreachable match case |
| L3003 | warning | no | Constant condition in if/while |
| L3004 | warning | no | Unreachable code after terminator |
| L3005 | warning | no | Unreachable elif/else after constant-true branch |
| L3006 | warning | no | Duplicate literal in OR-pattern |
| L3007 | warning | no | Inconsistent return paths in function |
| L3008 | warning | no | Duplicate literal across match cases |
| L3009 | error | no | Zero slice step (invalid) |
| L3010 | error | no | Duplicate keyword argument in call |
| L3011 | error | no | Duplicate keyword from '**' mapping in call |
| L3012 | error | no | Conflicting keys across multiple '**' mappings in call |
| L3013 | error | no | Positional argument after keyword argument in call |
| L3014 | error | no | Too many positional arguments for call (messages include a concise signature when available) |
| L3015 | error | no | Missing required argument(s) for call (messages include a concise signature when available) |
| L3016 | error | no | Unexpected keyword argument for call (messages include a concise signature when available) |
| L3017 | error | no | Multiple values for argument in call (messages include a concise signature when available) |
| L3018 | error | no | Unknown method or invalid method call (suggests close matches when possible) |
| L3020 | warning | yes | Redundant boolean comparison |
| L3021 | warning | yes | Unnecessary else after terminator |
| L3022 | warning | yes | Dead store: value overwritten before it's read |
| L3023 | warning | yes | Useless expression statement (literal value) |
| L3024 | warning | yes | Return-boolean if/else can be simplified (return cond or return not cond) |
| L3025 | warning | yes | Double negation can be simplified |
| L3026 | warning | yes | Redundant parentheses in trivial if condition |
| L3027 | warning | yes | Redundant parentheses in trivial while condition |
| L3028 | warning | yes | Redundant parentheses in trivial return |
| L3029 | warning | yes | Redundant parentheses in trivial assignment |
| L3030 | warning | yes | Redundant parentheses in trivial for-in iterable |
| L3031 | warning | yes | Redundant parentheses in trivial with statement |
| L3032 | warning | yes | Redundant pass statement |
| L3033 | warning | yes | Empty else block |
| L3034 | warning | yes | Empty except block |
| L3035 | warning | yes | Empty finally block |
| L3036 | warning | yes | Empty try-else block |
| L3037 | warning | yes | Empty elif block |

## Hints and examples

### L1001

Name isn't defined in any visible scope; check for typos or missing imports. Suggestions are shown when a close match exists.

Example:

```el
print(x)  # x is not defined
```

### L3009

Slice steps of zero are invalid; use a nonzero integer step.

Example:

```el
xs[::0]  # step can't be zero
```

### L3014

Too many positional arguments; check the callable's signature shown in the message.

Example:

```el
def f(a): pass
f(1, 2)  # too many positionals
```

### L3015

Some required parameters weren't provided; supply them by position or keyword.

Example:

```el
def f(a, b): pass
f(1)  # missing required 'b'
```

### L3016

An unexpected keyword was provided; remove it or correct the name.

Example:

```el
def f(a): pass
f(a=1, z=2)  # unexpected keyword 'z'
```

### L3017

A parameter was given more than once (e.g., both by position and keyword).

Example:

```el
def f(a): pass
f(1, a=2)  # multiple values for 'a'
```

### L3018

Unknown method on a known class/instance; suggestions include close matches across the class and its bases.

Example:

```el
class C:
    def m(x): pass
c = C()
c.n(1)  # unknown method 'n' (did you mean 'm'?)
```

### L3021

Example:

```el
if cond:
    return 1
else:
    return 2  # unnecessary else after return
```

### L3022

A value is written and then overwritten before being read; consider removing the first write.

Example:

```el
x = 1
x = 2  # first assignment is a dead store
```

### L3023

A literal-only expression statement has no effect; remove it or assign its value.

Example:

```el
'hello'  # literal-only statement has no effect
```

### L3033

Else block has no real statements (only pass/comments); it can be removed.

Example:

```el
if x:
    do()
else:
    pass
```

### L3034

Except handler has no real statements; remove it only when other handlers remain or a finally exists.

Example:

```el
try:
    do()
except E:
    pass
except F:
    handle()
```

### L3035

Finally block has no real statements; remove it only when the try also has at least one except.

Example:

```el
try:
    do()
except E:
    handle()
finally:
    pass
```

### L3036

Try-else block's else has no real statements; the else can be removed.

Example:

```el
try:
    do()
except E:
    handle()
else:
    pass
```

### L3037

Elif block has no real statements (only pass/comments); it can be removed.

Example:

```el
if a:
    do()
elif b:
    pass
else:
    do2()
```


## Fix macros

These convenience aliases can be used with `--fix-rules` and in `el.toml` under `[lint].fix_rules`.

- @empty-branches -> L3033, L3034, L3035, L3036, L3037 — Remove empty else/elif/except/try-else/finally blocks (safely).
- @redundant-parens -> L3026, L3027, L3028, L3029, L3030, L3031 — Remove redundant parentheses in trivial headers and statements.
- @style-basics -> L3020, L3023, L3025, L3032 — Safe style fixes: redundant bool compare, useless literal expr, double negation, redundant pass.
- @all-parens-and-branches -> L3026, L3027, L3028, L3029, L3030, L3031, L3033, L3034, L3035, L3036, L3037 — Combine redundant-parens and empty-branches.
- @safe-default-fixes -> L2006, L3020, L3024, L3021, L3023, L3022, L3025, L3026, L3027, L3028, L3029, L3030, L3031, L3032, L3033, L3034, L3035, L3036, L3037 — Default safe fixes used by --fix.
