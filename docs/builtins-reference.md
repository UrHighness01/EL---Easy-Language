# EL Builtins Reference - File I/O & OS Operations

## Overview
This document lists all file I/O and OS-related builtins available in EL for pure stdlib modules.

## File System Operations

### file_exists(path) → bool
Check if a file or directory exists.

```el
exists = file_exists("README.md")      # true
missing = file_exists("no_file.txt")   # false
```

### file_size(path) → int
Get the size of a file in bytes.

```el
size = file_size("README.md")  # e.g., 15234
```

**Raises:** Error if file doesn't exist

---

### is_file(path) → bool
Check if path is a file (not a directory).

```el
assert is_file("README.md") == true
assert is_file("docs") == false
```

---

### is_dir(path) → bool
Check if path is a directory (not a file).

```el
assert is_dir("docs") == true
assert is_dir("README.md") == false
```

---

### list_dir(path=".") → list[str]
List contents of a directory. Returns list of filenames (not full paths).

```el
files = list_dir(".")           # ["README.md", "setup.py", "el", ...]
docs = list_dir("docs")         # ["api.md", "language.md", ...]
```

**Raises:** Error if directory doesn't exist

---

### mkdir(path, parents=false, exist_ok=false) → null
Create a directory.

**Parameters:**
- `path`: Directory path to create
- `parents`: If true, create parent directories as needed
- `exist_ok`: If true, don't error if directory already exists

```el
# Simple directory
mkdir("test_dir")

# Nested directories
mkdir("a/b/c", parents=true)

# Idempotent creation
mkdir("test_dir", exist_ok=true)
```

**Raises:** Error if directory exists (unless `exist_ok=true`)

---

### remove_file(path) → null
Remove a file.

```el
write_text("temp.txt", "test")
remove_file("temp.txt")
assert file_exists("temp.txt") == false
```

**Raises:** Error if file doesn't exist or is a directory

---

## OS Operations

### os_sep() → str
Return the OS-specific path separator.

```el
sep = os_sep()  # "\\" on Windows, "/" on Unix/Linux/macOS
path = "dir" + sep + "file.txt"
```

---

### getenv(name, default=null) → str | null
Get an environment variable value.

```el
home = getenv("HOME")           # "/home/user" or null
path = getenv("PATH", "")       # Get PATH or empty string if not set
```

---

## Text I/O Operations

### read_text(path, encoding="utf-8") → str
Read entire file as text.

```el
content = read_text("README.md")
utf16 = read_text("data.txt", encoding="utf-16")
```

---

### write_text(path, data, encoding="utf-8") → null
Write text to file (overwrites existing content).

```el
write_text("output.txt", "Hello, world!")
write_text("utf16.txt", "Data", encoding="utf-16")
```

---

## JSON Operations

### read_json(path, encoding="utf-8") → any
Read and parse JSON file.

```el
config = read_json("config.json")
settings = config["settings"]
```

---

### write_json(path, obj, encoding="utf-8") → null
Write object to file as JSON.

```el
data = {"name": "EL", "version": "0.2.0"}
write_json("data.json", data)
```

---

## String Operations

### json_loads(text) → any
Parse JSON string to EL value.

```el
obj = json_loads('{"key": "value"}')
assert obj["key"] == "value"
```

---

### json_dumps(obj) → str
Convert EL value to JSON string.

```el
text = json_dumps({"a": 1, "b": [2, 3]})
# '{"a": 1, "b": [2, 3]}'
```

---

## Time Operations

### sleep(seconds) → null
Sleep for specified seconds (float).

```el
sleep(1.5)  # Sleep for 1.5 seconds
```

---

### time_now() → float
Get current Unix timestamp (seconds since epoch).

```el
start = time_now()
# ... do work ...
elapsed = time_now() - start
```

---

## Usage in Pure Stdlib

Pure EL stdlib modules use these builtins to avoid Python imports:

```el
# el/pure_stdlib/fs.el
def _os_sep():
    return os_sep()  # Uses builtin instead of importing os

def exists(path):
    return file_exists(path)  # Uses builtin

# el/pure_stdlib/io.el (hypothetical)
def load_config(path):
    if file_exists(path):
        return read_json(path)
    return null
```

---

## Environment Variables for Pure Stdlib

- `EL_PURE_STDLIB=1` - Enable all pure stdlib modules
- `EL_PURE_STD_MATH=1` - Enable pure math module only
- `EL_PURE_STD_FS=1` - Enable pure fs module only
- `EL_PURE_STD_DATETIME=1` - Enable pure datetime module only
- `EL_PURE_STD_TEXT=1` - Enable pure text module only
- `EL_PURE_STD_REGEX=1` - Enable pure regex module only

---

## Complete Builtin List

### Core Types & Operations
- `print()`, `len()`, `range()`, `int()`, `float()`, `str()`
- `input()`, `sum()`, `min()`, `max()`
- `append()`, `pop()`, `join()`, `split()`, `replace()`
- `strip()`, `lstrip()`, `rstrip()`, `upper()`, `lower()`
- `startswith()`, `endswith()`, `contains()`
- `sorted()`, `map()`, `filter()`, `reduce()`
- `enumerate()`, `zip()`, `all()`, `any()`
- `abs()`, `round()`, `pow()`, `divmod()`

### Async
- `async_gather()` - Run multiple coroutines concurrently

### FFI (Python Interop)
- `py_import()`, `py_type()`, `py_isinstance()`, `py_dir()`

### Constants
- `math_pi` - Value of π (3.141592653589793)

### File I/O (New - October 2025)
- `file_exists()`, `file_size()`, `is_file()`, `is_dir()`
- `list_dir()`, `mkdir()`, `remove_file()`
- `read_text()`, `write_text()`
- `read_json()`, `write_json()`
- `json_loads()`, `json_dumps()`

### OS Operations (New - October 2025)
- `os_sep()`, `getenv()`

### Time
- `sleep()`, `time_now()`

---

**Total Builtins: ~60 functions**

Last updated: October 7, 2025
