# File System Operations (fs.el)

The `fs` module provides comprehensive file system operations for the EL language. All functions are cross-platform and handle errors gracefully.

## Quick Start

```python
from el.stdlib.fs import fs

# Read a file
content = fs.read('data.txt')

# Write a file
fs.write('output.txt', 'Hello, World!')

# Check if file exists
if fs.exists('config.json'):
    config = fs.read('config.json')

# List directory contents
files = fs.listdir('.')
```

## API Reference

### Reading Files

#### `fs.read(path, encoding='utf-8') -> str`

Read entire file contents as a string.

**Arguments:**
- `path`: Path to the file to read
- `encoding`: Text encoding (default: 'utf-8')

**Returns:** File contents as a string

**Raises:**
- `FileNotFoundError` if file doesn't exist
- `PermissionError` if insufficient permissions
- `UnicodeDecodeError` if encoding is wrong

**Example:**
```python
content = fs.read('data.txt')
config = fs.read('config.json')
```

---

#### `fs.read_lines(path, encoding='utf-8') -> list[str]`

Read file contents as a list of lines (without newlines).

**Arguments:**
- `path`: Path to the file to read
- `encoding`: Text encoding (default: 'utf-8')

**Returns:** List of lines (newlines stripped)

**Example:**
```python
lines = fs.read_lines('data.txt')
for line in lines:
    print(line)
```

---

#### `fs.read_bytes(path) -> bytes`

Read file contents as raw bytes.

**Arguments:**
- `path`: Path to the file to read

**Returns:** File contents as bytes

**Example:**
```python
data = fs.read_bytes('image.png')
```

---

### Writing Files

#### `fs.write(path, content, encoding='utf-8')`

Write content to a file, creating it if needed. Overwrites existing files.

**Arguments:**
- `path`: Path to the file to write
- `content`: String content to write
- `encoding`: Text encoding (default: 'utf-8')

**Note:** Automatically creates parent directories if they don't exist.

**Example:**
```python
fs.write('output.txt', 'Hello, World!')
fs.write('data/result.json', json_string)
```

---

#### `fs.append(path, content, encoding='utf-8')`

Append content to a file, creating it if needed.

**Arguments:**
- `path`: Path to the file to append to
- `content`: String content to append
- `encoding`: Text encoding (default: 'utf-8')

**Example:**
```python
fs.append('log.txt', 'New log entry\n')
fs.append('output.csv', 'row1,row2,row3\n')
```

---

#### `fs.write_lines(path, lines, encoding='utf-8')`

Write a list of lines to a file (adding newlines).

**Arguments:**
- `path`: Path to the file to write
- `lines`: List of strings (one per line)
- `encoding`: Text encoding (default: 'utf-8')

**Example:**
```python
fs.write_lines('output.txt', ['line 1', 'line 2', 'line 3'])
```

---

#### `fs.write_bytes(path, data)`

Write raw bytes to a file.

**Arguments:**
- `path`: Path to the file to write
- `data`: Bytes to write

**Example:**
```python
fs.write_bytes('output.bin', binary_data)
```

---

### File Checks

#### `fs.exists(path) -> bool`

Check if a file or directory exists.

**Example:**
```python
if fs.exists('config.txt'):
    config = fs.read('config.txt')
else:
    print('Config not found')
```

---

#### `fs.is_file(path) -> bool`

Check if path is a file.

**Example:**
```python
if fs.is_file('data.txt'):
    content = fs.read('data.txt')
```

---

#### `fs.is_dir(path) -> bool`

Check if path is a directory.

**Example:**
```python
if fs.is_dir('logs'):
    files = fs.listdir('logs')
```

---

### Directory Operations

#### `fs.mkdir(path, parents=False)`

Create a directory.

**Arguments:**
- `path`: Directory path to create
- `parents`: If True, create parent directories as needed

**Example:**
```python
fs.mkdir('data')
fs.mkdir('logs/2025/october', parents=True)
```

---

#### `fs.listdir(path='.') -> list[str]`

List contents of a directory.

**Arguments:**
- `path`: Directory path (default: current directory)

**Returns:** List of filenames/directory names (not full paths)

**Example:**
```python
files = fs.listdir('.')
for file in files:
    print(file)
    
# List specific directory
docs = fs.listdir('docs')
```

---

#### `fs.rmdir(path, recursive=False)`

Remove a directory.

**Arguments:**
- `path`: Path to the directory to remove
- `recursive`: If True, remove directory and all contents

**Warning:** `recursive=True` permanently deletes all contents!

**Example:**
```python
fs.rmdir('temp_dir')
fs.rmdir('old_project', recursive=True)  # Deletes everything!
```

---

### File Operations

#### `fs.remove(path)`

Delete a file.

**Arguments:**
- `path`: Path to the file to delete

**Example:**
```python
fs.remove('temp.txt')
```

---

#### `fs.copy(src, dst)`

Copy a file from source to destination.

**Arguments:**
- `src`: Source file path
- `dst`: Destination file path

**Note:** Preserves file metadata (timestamps, permissions)

**Example:**
```python
fs.copy('data.txt', 'backup/data.txt')
fs.copy('report.pdf', 'archive/2025/report.pdf')
```

---

#### `fs.move(src, dst)`

Move/rename a file or directory.

**Arguments:**
- `src`: Source path
- `dst`: Destination path

**Example:**
```python
# Rename file
fs.move('old_name.txt', 'new_name.txt')

# Move to different directory
fs.move('data.txt', 'archive/data.txt')
```

---

#### `fs.touch(path)`

Create an empty file or update modification time.

**Arguments:**
- `path`: Path to the file

**Example:**
```python
fs.touch('newfile.txt')
fs.touch('updated.txt')  # Updates modification time
```

---

### File Metadata

#### `fs.stat(path) -> dict`

Get file/directory metadata.

**Returns:** Dictionary with:
- `size`: File size in bytes
- `mtime`: Modification time (timestamp)
- `ctime`: Creation time (timestamp)
- `is_file`: True if file
- `is_dir`: True if directory

**Example:**
```python
info = fs.stat('data.txt')
print(f"Size: {info['size']} bytes")
print(f"Modified: {info['mtime']}")
```

---

#### `fs.size(path) -> int`

Get file size in bytes.

**Example:**
```python
bytes_count = fs.size('data.txt')
mb_size = bytes_count / (1024 * 1024)
print(f"File is {mb_size:.2f} MB")
```

---

### Path Operations

#### `fs.join(*paths) -> str`

Join path components intelligently (cross-platform).

**Example:**
```python
path = fs.join('data', 'logs', 'app.log')
# Windows: 'data\\logs\\app.log'
# Linux: 'data/logs/app.log'
```

---

#### `fs.basename(path) -> str`

Get the filename from a path.

**Example:**
```python
fs.basename('/home/user/data.txt')  # 'data.txt'
fs.basename('C:\\Users\\user\\data.txt')  # 'data.txt'
```

---

#### `fs.dirname(path) -> str`

Get the directory from a path.

**Example:**
```python
fs.dirname('/home/user/data.txt')  # '/home/user'
fs.dirname('C:\\Users\\user\\data.txt')  # 'C:\\Users\\user'
```

---

#### `fs.ext(path) -> str`

Get file extension (including the dot).

**Example:**
```python
fs.ext('data.txt')  # '.txt'
fs.ext('archive.tar.gz')  # '.gz'
fs.ext('readme')  # ''
```

---

#### `fs.absolute(path) -> str`

Get absolute path from relative path.

**Example:**
```python
fs.absolute('data.txt')  
# 'C:\\Users\\...\\data.txt' (Windows)
# '/home/user/.../data.txt' (Linux)
```

---

### Pattern Matching

#### `fs.glob(pattern) -> list[str]`

Find files matching a pattern.

**Arguments:**
- `pattern`: Glob pattern

**Patterns:**
- `*` matches anything
- `?` matches single character
- `**` matches recursively

**Example:**
```python
# All text files in current directory
txt_files = fs.glob('*.txt')

# All Python files recursively
py_files = fs.glob('**/*.py')

# Specific pattern
logs = fs.glob('app*.log')
```

---

#### `fs.walk(path='.') -> list[dict]`

Recursively walk directory tree.

**Returns:** List of dicts, each containing:
- `dir`: Current directory path
- `files`: List of files in this directory
- `dirs`: List of subdirectories

**Example:**
```python
for entry in fs.walk('src'):
    print(f"Directory: {entry['dir']}")
    print(f"Files: {entry['files']}")
    print(f"Subdirs: {entry['dirs']}")
```

---

## Common Patterns

### Read Configuration File

```python
# Simple read
if fs.exists('config.txt'):
    config = fs.read('config.txt')
else:
    # Create default config
    fs.write('config.txt', 'default_config')

# Read as lines
settings = {}
for line in fs.read_lines('settings.conf'):
    if '=' in line:
        key, value = line.split('=', 1)
        settings[key.strip()] = value.strip()
```

### Append to Log File

```python
import datetime

def log(message):
    timestamp = datetime.datetime.now().isoformat()
    fs.append('app.log', f'[{timestamp}] {message}\n')

log('Application started')
log('User logged in')
log('Processing complete')
```

### Create Backup

```python
import datetime

def backup_file(filename):
    if not fs.exists(filename):
        return
    
    timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_name = f"{filename}.backup.{timestamp}"
    
    fs.copy(filename, backup_name)
    print(f"Backed up to: {backup_name}")

backup_file('database.db')
```

### Process All Files in Directory

```python
def process_text_files(directory):
    files = fs.listdir(directory)
    
    for file in files:
        filepath = fs.join(directory, file)
        
        # Skip directories
        if fs.is_dir(filepath):
            continue
        
        # Only process .txt files
        if fs.ext(file) != '.txt':
            continue
        
        # Process file
        content = fs.read(filepath)
        processed = content.upper()
        
        # Save result
        output = fs.join('output', file)
        fs.write(output, processed)

process_text_files('input')
```

### Find and Filter Files

```python
# Find all large files (> 1MB)
large_files = []

for entry in fs.walk('.'):
    for file in entry['files']:
        filepath = fs.join(entry['dir'], file)
        size = fs.size(filepath)
        
        if size > 1024 * 1024:  # 1MB
            large_files.append({
                'path': filepath,
                'size': size,
                'size_mb': size / (1024 * 1024)
            })

# Sort by size
large_files.sort(key=lambda x: x['size'], reverse=True)

print("Large files (> 1MB):")
for file in large_files:
    print(f"  {file['path']}: {file['size_mb']:.2f} MB")
```

### Organize Files by Extension

```python
def organize_by_extension(source_dir):
    files = fs.listdir(source_dir)
    
    for file in files:
        filepath = fs.join(source_dir, file)
        
        if fs.is_dir(filepath):
            continue
        
        # Get extension
        ext = fs.ext(file)
        if ext:
            ext = ext[1:]  # Remove leading dot
        else:
            ext = 'no_extension'
        
        # Create category folder
        category_dir = fs.join(source_dir, f'{ext}_files')
        fs.mkdir(category_dir, parents=True)
        
        # Move file
        dest = fs.join(category_dir, file)
        fs.move(filepath, dest)

organize_by_extension('downloads')
```

---

## Error Handling

All fs operations can raise exceptions. Handle them appropriately:

```python
try:
    content = fs.read('data.txt')
except FileNotFoundError:
    print("File not found, using defaults")
    content = "default data"
except PermissionError:
    print("Permission denied!")
    content = None
except UnicodeDecodeError:
    print("File encoding error, trying binary mode")
    content = fs.read_bytes('data.txt')
```

Common exceptions:
- `FileNotFoundError`: File or directory doesn't exist
- `PermissionError`: Insufficient permissions
- `IsADirectoryError`: Expected file, got directory
- `FileExistsError`: Directory already exists
- `OSError`: Directory not empty (rmdir without recursive)
- `UnicodeDecodeError`: Wrong encoding

---

## Cross-Platform Notes

The fs module works on Windows, Linux, and macOS:

- Path separators are handled automatically
- Use `fs.join()` instead of hardcoding `/` or `\\`
- Forward slashes work on Windows too
- File permissions behave differently on Windows vs Unix

**Best practices:**
```python
# ✅ Good - cross-platform
path = fs.join('data', 'logs', 'app.log')

# ❌ Avoid - platform-specific
path = 'data/logs/app.log'  # Fails on Windows sometimes
path = 'data\\logs\\app.log'  # Fails on Linux
```

---

## Performance Tips

1. **Read files once**: Cache file contents instead of reading repeatedly
2. **Use generators for large files**: For huge files, read line by line
3. **Batch operations**: Group multiple writes together
4. **Check existence first**: Use `fs.exists()` before operations
5. **Use binary mode for large files**: `fs.read_bytes()` is faster

```python
# ❌ Slow - reads file multiple times
for i in range(100):
    content = fs.read('data.txt')
    process(content)

# ✅ Fast - reads once
content = fs.read('data.txt')
for i in range(100):
    process(content)
```

---

## Complete Example: File Backup System

```python
from el.stdlib.fs import fs
import datetime

class FileBackup:
    def __init__(self, source_dir, backup_dir):
        self.source_dir = source_dir
        self.backup_dir = backup_dir
        
        # Create backup directory
        fs.mkdir(backup_dir, parents=True)
    
    def backup(self, extensions=None):
        """Backup files with specific extensions."""
        timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_subdir = fs.join(self.backup_dir, timestamp)
        fs.mkdir(backup_subdir, parents=True)
        
        count = 0
        
        for entry in fs.walk(self.source_dir):
            # Get relative path
            rel_dir = entry['dir'].replace(self.source_dir, '').lstrip('\\/')
            
            for file in entry['files']:
                # Filter by extension if specified
                if extensions:
                    if fs.ext(file) not in extensions:
                        continue
                
                # Source and destination paths
                src = fs.join(entry['dir'], file)
                dst_dir = fs.join(backup_subdir, rel_dir)
                dst = fs.join(dst_dir, file)
                
                # Create destination directory
                fs.mkdir(dst_dir, parents=True)
                
                # Copy file
                fs.copy(src, dst)
                count += 1
        
        print(f"Backed up {count} files to {backup_subdir}")
        return count
    
    def list_backups(self):
        """List all backup timestamps."""
        backups = fs.listdir(self.backup_dir)
        backups.sort(reverse=True)
        
        print(f"Available backups ({len(backups)}):")
        for backup in backups:
            backup_path = fs.join(self.backup_dir, backup)
            if fs.is_dir(backup_path):
                info = fs.stat(backup_path)
                dt = datetime.datetime.fromtimestamp(info['mtime'])
                print(f"  {backup} - {dt.strftime('%Y-%m-%d %H:%M:%S')}")

# Usage
backup_system = FileBackup('documents', 'backups')
backup_system.backup(extensions=['.txt', '.md', '.pdf'])
backup_system.list_backups()
```

---

## See Also

- [Examples](../../examples/) - Complete example applications
- [HTTP Module](http.md) - HTTP client for web requests (planned)
- [Subprocess Module](subprocess.md) - Process management (planned)
