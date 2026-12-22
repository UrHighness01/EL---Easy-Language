# Demo: Scope-aware Find References
# The LSP server now distinguishes between local and global symbols.
#
# Try "Find References" on:
# - 'x' on line 6 (global) → finds all global x references, excluding function-scoped x
# - 'x' on line 10 (local in foo) → finds only x within foo function
# - 'y' on line 16 (local in bar) → finds only y within bar function

x = 10  # Global x

def foo():
    x = 5  # Local x (shadows global)
    print(x)  # References local x
    return x * 2

def bar():
    y = x + 1  # References global x (not shadowed here)
    print(y)  # References local y
    return y

# Global scope
print(x)  # References global x
result = foo()
print(result)
