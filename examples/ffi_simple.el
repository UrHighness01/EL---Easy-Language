# Simple FFI test - JSON module

# Import json
json = py_import("json")
print("Imported json module:", json)

# Test dumps
data = {"name": "Alice", "age": 30}
json_str = json.dumps(data)
print("JSON:", json_str)

# Test loads
parsed = json.loads(json_str)
print("Parsed:", parsed)
print("Name:", parsed["name"])
