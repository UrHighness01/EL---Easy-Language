# Test file I/O builtins

import fs

# Test file_exists
print("Testing file_exists...")
assert file_exists("README.md") == true, "README.md should exist"
assert file_exists("nonexistent_file_xyz.txt") == false, "nonexistent file should not exist"
print("file_exists OK")

# Test is_file and is_dir
print("Testing is_file and is_dir...")
assert is_file("README.md") == true, "README.md should be a file"
assert is_dir("README.md") == false, "README.md should not be a directory"
assert is_dir("el") == true, "el/ should be a directory"
assert is_file("el") == false, "el/ should not be a file"
print("is_file and is_dir OK")

# Test list_dir
print("Testing list_dir...")
items = list_dir(".")
assert len(items) > 0, "Current directory should have items"
has_readme = false
i = 0
while i < len(items):
    if items[i] == "README.md":
        has_readme = true
    i = i + 1
assert has_readme == true, "Should find README.md in listing"
print("list_dir OK")

# Test mkdir and remove_file with temporary file
print("Testing mkdir and remove_file...")
test_dir = "__test_temp_dir__"
test_file = "__test_temp_file__.txt"

# Try to create directory (may already exist)
mkdir(test_dir, exist_ok=true)

assert file_exists(test_dir) == true, "Directory should exist"
assert is_dir(test_dir) == true, "Path should be a directory"

# Create a file
write_text(test_file, "test content")
assert file_exists(test_file) == true, "Created file should exist"
assert is_file(test_file) == true, "Created path should be a file"

# Test file_size
size = file_size(test_file)
assert size > 0, "File should have non-zero size"
assert size == 12, "File size should be 12 bytes (test content)"
print("file_size OK")

# Clean up
remove_file(test_file)
assert file_exists(test_file) == false, "Removed file should not exist"
print("mkdir and remove_file OK")

# Test mkdir with parents
sep = os_sep()
test_nested = "__test_nested__" + sep + "sub1" + sep + "sub2"
mkdir("__test_nested__", parents=true, exist_ok=true)
mkdir(test_nested, parents=true, exist_ok=true)
assert file_exists(test_nested) == true, "Nested directory should exist"
assert is_dir(test_nested) == true, "Nested path should be a directory"
print("mkdir with parents OK")

print("\nAll file I/O builtin tests passed!")
