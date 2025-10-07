# Simple FFI test - Math module

# Import math
math = py_import("math")
print("Imported math module:", math)

# Test constants
print("Pi:", math.pi)
print("E:", math.e)

# Test functions
print("sqrt(16):", math.sqrt(16))
print("sin(pi/2):", math.sin(math.pi / 2))
print("factorial(5):", math.factorial(5))
