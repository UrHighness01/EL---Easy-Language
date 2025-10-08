import base64

print("Testing base64 module...")

# Test 1: Base64 encode simple string
print("\nTest 1: Base64 encode")
encoded = base64.b64encode_str("Hello")
print("Encoded 'Hello':", encoded)
assert encoded == "SGVsbG8=", "Base64 encoding failed"
print("✓ Base64 encode works")

# Test 2: Base64 decode
print("\nTest 2: Base64 decode")
decoded = base64.b64decode_str("SGVsbG8=")
print("Decoded:", decoded)
assert decoded == "Hello", "Base64 decoding failed"
print("✓ Base64 decode works")

# Test 3: Base64 round trip
print("\nTest 3: Base64 round trip")
original = "The quick brown fox jumps over the lazy dog"
encoded = base64.b64encode_str(original)
decoded = base64.b64decode_str(encoded)
print("Original:", original)
print("Round trip:", decoded)
assert decoded == original, "Round trip failed"
print("✓ Base64 round trip works")

# Test 4: Base64 with different lengths
print("\nTest 4: Base64 different lengths")
test1 = base64.b64encode_str("A")
test2 = base64.b64encode_str("AB")
test3 = base64.b64encode_str("ABC")
print("'A' encoded:", test1)
print("'AB' encoded:", test2)
print("'ABC' encoded:", test3)
assert base64.b64decode_str(test1) == "A", "Single char failed"
assert base64.b64decode_str(test2) == "AB", "Two chars failed"
assert base64.b64decode_str(test3) == "ABC", "Three chars failed"
print("✓ Different lengths work")

# Test 5: Base16 (hex) encode
print("\nTest 5: Base16 encode")
encoded = base64.b16encode("Hello")
print("Hex encoded 'Hello':", encoded)
assert encoded == "48656C6C6F", "Base16 encoding failed"
print("✓ Base16 encode works")

# Test 6: Base16 decode
print("\nTest 6: Base16 decode")
decoded_bytes = base64.b16decode("48656C6C6F")
decoded = ""
i = 0
while i < len(decoded_bytes):
    decoded = decoded + chr(decoded_bytes[i])
    i = i + 1
print("Decoded:", decoded)
assert decoded == "Hello", "Base16 decoding failed"
print("✓ Base16 decode works")

# Test 7: Base32 encode
print("\nTest 7: Base32 encode")
encoded = base64.b32encode("Hi")
print("Base32 encoded 'Hi':", encoded)
assert encoded == "JBSQ====", "Base32 encoding failed"
print("✓ Base32 encode works")

# Test 8: Base32 decode
print("\nTest 8: Base32 decode")
decoded_bytes = base64.b32decode("JBSQ====")
decoded = ""
i = 0
while i < len(decoded_bytes):
    decoded = decoded + chr(decoded_bytes[i])
    i = i + 1
print("Decoded:", decoded)
assert decoded == "Hi", "Base32 decoding failed"
print("✓ Base32 decode works")

# Test 9: Empty string
print("\nTest 9: Empty string")
encoded = base64.b64encode_str("")
decoded = base64.b64decode_str("")
assert encoded == "", "Empty encode failed"
assert decoded == "", "Empty decode failed"
print("✓ Empty string works")

print("\n✅ All base64 tests passed!")
