# Foreign Function Interface (FFI)

The EL language provides a Foreign Function Interface (FFI) that allows seamless interoperability with Python libraries. This enables EL programs to leverage the entire Python ecosystem.

## Overview

FFI in EL provides:
- **Import Python modules** - Access any Python standard library or third-party package
- **Call Python functions** - Invoke Python functions with automatic type conversion
- **Access Python objects** - Work with Python objects as if they were native EL values
- **Attribute access** - Get and set attributes on Python objects
- **Type introspection** - Query types and attributes of Python objects

## Core Functions

### `py_import(module_name)`

Imports a Python module and returns it as a Python module wrapper.

**Parameters:**
- `module_name` (string): The name of the Python module to import

**Returns:**
- PythonModule wrapper object

**Example:**
```el
json = py_import("json")
math = py_import("math")
datetime = py_import("datetime")
```

### `py_type(obj)`

Returns the Python type name of an object.

**Parameters:**
- `obj` (any): Any value (EL or Python object)

**Returns:**
- String representing the type name

**Example:**
```el
json = py_import("json")
data = {"name": "Alice"}
json_str = json.dumps(data)
print(py_type(json_str))  # Output: str
print(py_type(42))        # Output: int
```

### `py_isinstance(obj, type_name)`

Checks if an object is an instance of a specific Python type.

**Parameters:**
- `obj` (any): Object to check
- `type_name` (string): Name of the type to check against

**Returns:**
- Boolean indicating whether the object is an instance of the type

**Supported type names:**
- Built-in types: `int`, `float`, `str`, `bool`, `list`, `dict`, `tuple`, `set`, `NoneType`
- Any type from `builtins`

**Example:**
```el
x = "hello"
print(py_isinstance(x, "str"))    # true
print(py_isinstance(x, "int"))    # false
print(py_isinstance(42, "int"))   # true
```

### `py_dir(obj)`

Returns a list of attribute names on a Python object.

**Parameters:**
- `obj` (any): Object to introspect (Python module, class, or object)

**Returns:**
- List of attribute name strings

**Example:**
```el
json = py_import("json")
attrs = py_dir(json)
print("loads" in attrs)  # true
print("dumps" in attrs)  # true
```

## Type Conversion

FFI automatically converts values between EL and Python:

### EL → Python Conversion

| EL Type | Python Type |
|---------|-------------|
| `int` | `int` |
| `float` | `float` |
| `str` | `str` |
| `bool` | `bool` |
| `None` | `None` |
| `list` | `list` (recursive conversion) |
| `dict` | `dict` (recursive conversion) |
| `tuple` | `tuple` (recursive conversion) |
| PythonObject | Unwrapped Python object |

### Python → EL Conversion

| Python Type | EL Type |
|-------------|---------|
| `int` | `int` |
| `float` | `float` |
| `str` | `str` |
| `bool` | `bool` |
| `NoneType` | `None` |
| `list` | `list` (recursive conversion) |
| `dict` | `dict` (recursive conversion) |
| `tuple` | `tuple` (recursive conversion) |
| Python function | PythonFunction wrapper |
| Python method | PythonMethod wrapper |
| Python class | PythonClass wrapper |
| Other objects | PythonObject wrapper |

## Usage Examples

### JSON Processing

```el
# Import JSON module
json = py_import("json")

# Convert EL dict to JSON string
data = {"name": "Alice", "age": 30}
json_str = json.dumps(data)
print("JSON:", json_str)

# Parse JSON back to EL dict
parsed = json.loads(json_str)
print("Name:", parsed["name"])

# Pretty print JSON
pretty = json.dumps(data, indent=2)
print(pretty)
```

### Mathematical Functions

```el
# Import math module
math = py_import("math")

# Use constants
print("Pi:", math.pi)
print("E:", math.e)

# Use functions
print("sqrt(16):", math.sqrt(16))
print("sin(pi/2):", math.sin(math.pi / 2))
print("factorial(5):", math.factorial(5))

# Trigonometric functions
angle = math.pi / 4  # 45 degrees
print("sin(45°):", math.sin(angle))
print("cos(45°):", math.cos(angle))
```

### DateTime Operations

```el
# Import datetime module
dt = py_import("datetime")

# Get current datetime
now = dt.datetime.now()
print("Current datetime:", now)

# Get today's date
today = dt.date.today()
print("Today:", today)

# Create specific datetime
birthday = dt.datetime(1990, 5, 15, 14, 30)
print("Birthday:", birthday)

# Format datetime
formatted = birthday.strftime("%B %d, %Y at %I:%M %p")
print("Formatted:", formatted)

# Date arithmetic
delta = dt.timedelta(days=7)
next_week = today + delta
print("Next week:", next_week)
```

### Working with Python Classes

```el
# Import collections module
collections = py_import("collections")

# Create a Counter instance
counter = collections.Counter(["a", "b", "c", "a", "b", "a"])
print("Counter:", counter)
print("Most common:", counter.most_common(2))

# Access attributes
print("Count of 'a':", counter["a"])
```

### File Operations with Python

```el
# Import os module
os = py_import("os")

# Get current directory
cwd = os.getcwd()
print("Current directory:", cwd)

# List directory contents
files = os.listdir(".")
print("Files:", files)

# Check if path exists
exists = os.path.exists("README.md")
print("README exists:", exists)
```

### Regular Expressions

```el
# Import re module
re = py_import("re")

# Compile pattern
pattern = re.compile(r"\d+")

# Find all numbers
text = "There are 123 apples and 456 oranges"
numbers = pattern.findall(text)
print("Numbers found:", numbers)

# Replace with regex
result = pattern.sub("X", text)
print("Replaced:", result)
```

## Advanced Features

### Calling Methods with Arguments

```el
# Import string module
string = py_import("string")

# Use string methods
text = "hello world"
print(text.upper())           # HELLO WORLD
print(text.replace("l", "L")) # heLLo worLd
print(text.split())           # ["hello", "world"]
```

### Working with Keyword Arguments

Many Python functions accept keyword arguments. Pass them as named arguments:

```el
json = py_import("json")
data = {"name": "Alice", "age": 30}

# Use keyword argument for pretty printing
pretty = json.dumps(data, indent=2)
print(pretty)

# Multiple keyword arguments
result = json.dumps(data, indent=2, sort_keys=true)
```

### Chaining Method Calls

You can chain method calls naturally:

```el
text = "  Hello World  "
result = text.strip().lower().replace(" ", "_")
print(result)  # hello_world
```

### Type Checking and Introspection

```el
json = py_import("json")

# Check what attributes are available
attrs = py_dir(json)
print("Available functions:", attrs)

# Type checking
data = {"key": "value"}
json_str = json.dumps(data)
print("Is string?", py_isinstance(json_str, "str"))
```

## Limitations

### Current Limitations

1. **Module-level imports only** - FFI works at module level, not within classes
2. **No Python callbacks** - Cannot pass EL functions to Python code (yet)
3. **Synchronous only** - Python async functions not yet supported with EL async/await
4. **Limited error handling** - Python exceptions are converted to EL RuntimeErrors

### Future Enhancements

Planned improvements include:
- Support for Python async functions with EL async/await
- Ability to pass EL functions as callbacks
- Better error messages with Python stack traces
- Support for Python context managers (`with` statement)
- NumPy/Pandas integration examples
- Performance optimizations for frequent FFI calls

## Performance Considerations

### Best Practices

1. **Cache imported modules** - Import once, reuse throughout your program
   ```el
   # Good
   json = py_import("json")
   for item in items {
       result = json.dumps(item)
   }
   
   # Bad - reimports every iteration
   for item in items {
       json = py_import("json")
       result = json.dumps(item)
   }
   ```

2. **Minimize type conversions** - Large data structures have conversion overhead
   ```el
   # For large datasets, consider processing in Python
   pandas = py_import("pandas")
   df = pandas.read_csv("large_file.csv")
   # Work with DataFrame directly
   result = df.groupby("category").sum()
   ```

3. **Batch operations** - Use Python's batch processing when possible
   ```el
   math = py_import("math")
   # Better to use list comprehension in Python
   values = [1, 2, 3, 4, 5]
   # Instead of: for v in values { print(math.sqrt(v)) }
   ```

## Integration with Async/Await

FFI can be used with EL's async/await for concurrent I/O:

```el
async def fetch_and_parse(url) {
    # Use Python's requests library
    requests = py_import("requests")
    response = await requests.get(url)
    
    # Parse JSON response
    json = py_import("json")
    data = json.loads(response.text)
    return data
}

# Note: Currently synchronous - full async support coming soon
```

## Troubleshooting

### Module Not Found

**Problem:** `RuntimeError: No module named 'xyz'`

**Solution:** Ensure the Python module is installed:
```bash
pip install xyz
```

### Attribute Not Found

**Problem:** `RuntimeError: 'module' object has no attribute 'xyz'`

**Solution:** Check available attributes with `py_dir()`:
```el
module = py_import("modulename")
print(py_dir(module))
```

### Type Conversion Errors

**Problem:** Unexpected behavior when passing complex objects

**Solution:** Check types with `py_type()` and ensure compatibility:
```el
obj = some_python_call()
print("Type:", py_type(obj))
print("Is dict?", py_isinstance(obj, "dict"))
```

## Security Considerations

⚠️ **Warning:** FFI allows execution of arbitrary Python code. When using FFI:

1. **Validate module names** - Don't import user-provided module names without validation
2. **Sanitize inputs** - Always validate data before passing to Python functions
3. **Limit permissions** - Run with appropriate OS-level permissions
4. **Review dependencies** - Check Python packages for security issues

## Summary

The FFI system provides powerful Python interoperability:

✅ **Easy to use** - Simple `py_import()` function
✅ **Automatic conversion** - Seamless type conversion between EL and Python
✅ **Full access** - Use any Python standard library or third-party package
✅ **Natural syntax** - Attribute access and method calls work as expected
✅ **Type-safe** - Type checking and introspection available

FFI enables EL to leverage Python's rich ecosystem while maintaining EL's clean syntax and async capabilities.
