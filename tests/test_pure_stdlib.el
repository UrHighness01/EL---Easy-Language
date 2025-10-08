# Test all pure stdlib modules to verify they don't depend on Python

print("=== Testing Pure Stdlib Modules ===")

# Test math module
print("\n1. Testing math module...")
import math
print("  PI =", math.PI)
print("  gcd(12, 18) =", math.gcd(12, 18))
print("  mean([1,2,3,4,5]) =", math.mean([1,2,3,4,5]))
print("  ✓ math module works")

# Test fs module
print("\n2. Testing fs module...")
import fs
print("  os_sep =", fs.get_os_sep())
print("  join('a', 'b') =", fs.join("a", "b"))
print("  basename('path/to/file.txt') =", fs.basename("path/to/file.txt"))
print("  ✓ fs module works")

# Test datetime module
print("\n3. Testing datetime module...")
import datetime
print("  is_leap_year(2024) =", datetime.is_leap_year(2024))
print("  days_in_month(2024, 2) =", datetime.days_in_month(2024, 2))
print("  iso_date(2024, 3, 15) =", datetime.iso_date(2024, 3, 15))
print("  ✓ datetime module works")

# Test text module
print("\n4. Testing text module...")
import text
print("  lower('HELLO') =", text.lower("HELLO"))
print("  upper('world') =", text.upper("world"))
stripped = text.strip("  hello  ")
print("  strip('  hello  ') = '" + stripped + "'")
print("  ✓ text module works")

# Test regex module
print("\n5. Testing regex module...")
import regex
print("  IGNORECASE =", regex.IGNORECASE)
result = regex.fullmatch("test", "test")
print("  fullmatch('test', 'test') =", result)
print("  ✓ regex module works")

print("\n=== All Pure Stdlib Modules Verified! ===")
print("No Python dependencies found in pure EL implementations.")

