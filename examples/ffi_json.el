# FFI Example: Using Python's json module

print("=== Python FFI Example: JSON ===\n")

# Import Python's json module
json = py_import("json")

# Test data
data = {
    "name": "Alice",
    "age": 30,
    "hobbies": ["reading", "coding", "hiking"]
}

print("Original data:", data)

# Convert to JSON string
json_str = json.dumps(data)
print("JSON string:", json_str)

# Parse JSON back
parsed = json.loads(json_str)
print("Parsed back:", parsed)

# Pretty print
pretty = json.dumps(data, indent=2)
print("\nPretty JSON:")
print(pretty)

print("\n=== JSON Example Complete ===")
