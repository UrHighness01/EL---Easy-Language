# FFI Example: Using Python's math module

print("=== Python FFI Example: Math ===\n")

# Import Python's math module
math = py_import("math")

# Mathematical constants
print("Pi:", math.pi)
print("E:", math.e)
print("Tau:", math.tau)

# Basic functions
print("\n--- Basic Functions ---")
print("sqrt(16):", math.sqrt(16))
print("pow(2, 10):", math.pow(2, 10))
print("abs(-42):", math.fabs(-42))

# Trigonometric functions
print("\n--- Trigonometric Functions ---")
print("sin(pi/2):", math.sin(math.pi / 2))
print("cos(0):", math.cos(0))
print("tan(pi/4):", math.tan(math.pi / 4))

# Logarithmic functions
print("\n--- Logarithmic Functions ---")
print("log(10):", math.log(10))
print("log10(100):", math.log10(100))
print("log2(8):", math.log2(8))

# Rounding functions
print("\n--- Rounding Functions ---")
print("ceil(4.2):", math.ceil(4.2))
print("floor(4.8):", math.floor(4.8))
print("trunc(4.567):", math.trunc(4.567))

# Special functions
print("\n--- Special Functions ---")
print("factorial(5):", math.factorial(5))
print("gcd(48, 18):", math.gcd(48, 18))

print("\n=== Math Example Complete ===")
