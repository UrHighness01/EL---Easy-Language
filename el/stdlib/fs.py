"""
File System Operations Module for EL Language

Provides comprehensive file system functionality:
- Reading and writing files
- Directory operations
- Path manipulation
- File metadata and info
- Pattern matching (glob)

All functions handle errors gracefully and work cross-platform.
"""

import os
from pathlib import Path
from typing import Optional, List, Union, Any
import shutil
import glob as glob_module


class FSModule:
    """File system operations namespace for EL."""

    # ============================================================================
    # Reading and Writing Files
    # ============================================================================

    @staticmethod
    def read(path: str, encoding: str = 'utf-8') -> str:
        """
        Read entire file contents as a string.

        Args:
            path: Path to the file to read
            encoding: Text encoding (default: 'utf-8')

        Returns:
            File contents as a string

        Raises:
            FileNotFoundError: If file doesn't exist
            PermissionError: If insufficient permissions
            UnicodeDecodeError: If encoding is wrong

        Examples:
            >>> content = fs.read('data.txt')
            >>> config = fs.read('config.json')
        """
        p = Path(path)
        return p.read_text(encoding=encoding)

    @staticmethod
    def write(path: str, content: str, encoding: str = 'utf-8') -> None:
        """
        Write content to a file, creating it if needed.

        Args:
            path: Path to the file to write
            content: String content to write
            encoding: Text encoding (default: 'utf-8')

        Raises:
            PermissionError: If insufficient permissions
            IsADirectoryError: If path is a directory

        Examples:
            >>> fs.write('output.txt', 'Hello, World!')
            >>> fs.write('data.json', json_string)
        """
        p = Path(path)
        # Create parent directories if they don't exist
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding=encoding)

    @staticmethod
    def append(path: str, content: str, encoding: str = 'utf-8') -> None:
        """
        Append content to a file, creating it if needed.

        Args:
            path: Path to the file to append to
            content: String content to append
            encoding: Text encoding (default: 'utf-8')

        Examples:
            >>> fs.append('log.txt', 'New log entry\\n')
        """
        p = Path(path)
        # Create parent directories if they don't exist
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open('a', encoding=encoding) as f:
            f.write(content)

    @staticmethod
    def read_lines(path: str, encoding: str = 'utf-8') -> List[str]:
        """
        Read file contents as a list of lines (without newlines).

        Args:
            path: Path to the file to read
            encoding: Text encoding (default: 'utf-8')

        Returns:
            List of lines (newlines stripped)

        Examples:
            >>> lines = fs.read_lines('data.txt')
            >>> for line in lines:
            ...     print(line)
        """
        p = Path(path)
        return p.read_text(encoding=encoding).splitlines()

    @staticmethod
    def write_lines(path: str, lines: List[str], encoding: str = 'utf-8') -> None:
        """
        Write a list of lines to a file (adding newlines).

        Args:
            path: Path to the file to write
            lines: List of strings (one per line)
            encoding: Text encoding (default: 'utf-8')

        Examples:
            >>> fs.write_lines('output.txt', ['line 1', 'line 2', 'line 3'])
        """
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text('\n'.join(lines) + '\n', encoding=encoding)

    @staticmethod
    def read_bytes(path: str) -> bytes:
        """
        Read file contents as raw bytes.

        Args:
            path: Path to the file to read

        Returns:
            File contents as bytes

        Examples:
            >>> data = fs.read_bytes('image.png')
        """
        return Path(path).read_bytes()

    @staticmethod
    def write_bytes(path: str, data: bytes) -> None:
        """
        Write raw bytes to a file.

        Args:
            path: Path to the file to write
            data: Bytes to write

        Examples:
            >>> fs.write_bytes('output.bin', binary_data)
        """
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)

    # ============================================================================
    # File and Directory Checks
    # ============================================================================

    @staticmethod
    def exists(path: str) -> bool:
        """
        Check if a file or directory exists.

        Args:
            path: Path to check

        Returns:
            True if path exists, False otherwise

        Examples:
            >>> if fs.exists('config.txt'):
            ...     config = fs.read('config.txt')
        """
        return Path(path).exists()

    @staticmethod
    def is_file(path: str) -> bool:
        """
        Check if path is a file.

        Args:
            path: Path to check

        Returns:
            True if path is a file, False otherwise
        """
        return Path(path).is_file()

    @staticmethod
    def is_dir(path: str) -> bool:
        """
        Check if path is a directory.

        Args:
            path: Path to check

        Returns:
            True if path is a directory, False otherwise
        """
        return Path(path).is_dir()

    # ============================================================================
    # Directory Operations
    # ============================================================================

    @staticmethod
    def mkdir(path: str, parents: bool = False) -> None:
        """
        Create a directory.

        Args:
            path: Directory path to create
            parents: If True, create parent directories as needed

        Raises:
            FileExistsError: If directory already exists (and parents=False)
            FileNotFoundError: If parent doesn't exist (and parents=False)

        Examples:
            >>> fs.mkdir('data')
            >>> fs.mkdir('logs/2025/october', parents=True)
        """
        p = Path(path)
        if parents:
            p.mkdir(parents=True, exist_ok=True)
        else:
            p.mkdir()

    @staticmethod
    def listdir(path: str = '.') -> List[str]:
        """
        List contents of a directory.

        Args:
            path: Directory path (default: current directory)

        Returns:
            List of filenames/directory names (not full paths)

        Examples:
            >>> files = fs.listdir('.')
            >>> for file in files:
            ...     print(file)
        """
        p = Path(path)
        return [item.name for item in p.iterdir()]

    @staticmethod
    def remove(path: str) -> None:
        """
        Delete a file.

        Args:
            path: Path to the file to delete

        Raises:
            FileNotFoundError: If file doesn't exist
            IsADirectoryError: If path is a directory

        Examples:
            >>> fs.remove('temp.txt')
        """
        Path(path).unlink()

    @staticmethod
    def rmdir(path: str, recursive: bool = False) -> None:
        """
        Remove a directory.

        Args:
            path: Path to the directory to remove
            recursive: If True, remove directory and all contents

        Raises:
            FileNotFoundError: If directory doesn't exist
            OSError: If directory not empty (and recursive=False)

        Examples:
            >>> fs.rmdir('temp_dir')
            >>> fs.rmdir('old_project', recursive=True)
        """
        p = Path(path)
        if recursive:
            shutil.rmtree(p)
        else:
            p.rmdir()

    # ============================================================================
    # File Metadata
    # ============================================================================

    @staticmethod
    def stat(path: str) -> dict:
        """
        Get file/directory metadata.

        Args:
            path: Path to the file or directory

        Returns:
            Dictionary with metadata:
            - size: File size in bytes
            - mtime: Modification time (timestamp)
            - ctime: Creation time (timestamp)
            - is_file: True if file
            - is_dir: True if directory

        Examples:
            >>> info = fs.stat('data.txt')
            >>> print(f"Size: {info['size']} bytes")
            >>> print(f"Modified: {info['mtime']}")
        """
        p = Path(path)
        stats = p.stat()
        return {
            'size': stats.st_size,
            'mtime': stats.st_mtime,
            'ctime': stats.st_ctime,
            'is_file': p.is_file(),
            'is_dir': p.is_dir(),
        }

    @staticmethod
    def size(path: str) -> int:
        """
        Get file size in bytes.

        Args:
            path: Path to the file

        Returns:
            File size in bytes

        Examples:
            >>> bytes_count = fs.size('data.txt')
        """
        return Path(path).stat().st_size

    # ============================================================================
    # Path Operations
    # ============================================================================

    @staticmethod
    def join(*paths: str) -> str:
        """
        Join path components intelligently.

        Args:
            *paths: Path components to join

        Returns:
            Joined path as string

        Examples:
            >>> path = fs.join('data', 'logs', 'app.log')
            >>> # On Windows: 'data\\logs\\app.log'
            >>> # On Linux: 'data/logs/app.log'
        """
        result = Path(paths[0])
        for p in paths[1:]:
            result = result / p
        return str(result)

    @staticmethod
    def basename(path: str) -> str:
        """
        Get the filename from a path.

        Args:
            path: File path

        Returns:
            Filename without directory

        Examples:
            >>> fs.basename('/home/user/data.txt')  # 'data.txt'
        """
        # Handle both POSIX and Windows path separators
        import ntpath
        name = ntpath.basename(path)
        if not name:
            name = Path(path).name
        return name

    @staticmethod
    def dirname(path: str) -> str:
        """
        Get the directory from a path.

        Args:
            path: File path

        Returns:
            Directory path

        Examples:
            >>> fs.dirname('/home/user/data.txt')  # '/home/user'
        """
        return str(Path(path).parent)

    @staticmethod
    def ext(path: str) -> str:
        """
        Get file extension (including the dot).

        Args:
            path: File path

        Returns:
            File extension (e.g., '.txt', '.json')

        Examples:
            >>> fs.ext('data.txt')  # '.txt'
            >>> fs.ext('archive.tar.gz')  # '.gz'
        """
        return Path(path).suffix

    @staticmethod
    def absolute(path: str) -> str:
        """
        Get absolute path from relative path.

        Args:
            path: Relative or absolute path

        Returns:
            Absolute path

        Examples:
            >>> fs.absolute('data.txt')  # 'C:\\Users\\...\\data.txt'
        """
        return str(Path(path).resolve())

    # ============================================================================
    # File Operations
    # ============================================================================

    @staticmethod
    def copy(src: str, dst: str) -> None:
        """
        Copy a file from source to destination.

        Args:
            src: Source file path
            dst: Destination file path

        Examples:
            >>> fs.copy('data.txt', 'backup/data.txt')
        """
        src_path = Path(src)
        dst_path = Path(dst)
        dst_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src_path, dst_path)

    @staticmethod
    def move(src: str, dst: str) -> None:
        """
        Move/rename a file or directory.

        Args:
            src: Source path
            dst: Destination path

        Examples:
            >>> fs.move('old_name.txt', 'new_name.txt')
            >>> fs.move('data.txt', 'archive/data.txt')
        """
        src_path = Path(src)
        dst_path = Path(dst)
        dst_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src_path), str(dst_path))

    @staticmethod
    def touch(path: str) -> None:
        """
        Create an empty file or update modification time.

        Args:
            path: Path to the file

        Examples:
            >>> fs.touch('newfile.txt')
        """
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.touch()

    # ============================================================================
    # Pattern Matching
    # ============================================================================

    @staticmethod
    def glob(pattern: str) -> List[str]:
        """
        Find files matching a pattern.

        Args:
            pattern: Glob pattern (e.g., '*.txt', 'data/**/*.json')

        Returns:
            List of matching file paths

        Examples:
            >>> txt_files = fs.glob('*.txt')
            >>> all_py = fs.glob('**/*.py')  # Recursive
        """
        return [str(p) for p in Path('.').glob(pattern)]

    @staticmethod
    def walk(path: str = '.') -> List[dict]:
        """
        Recursively walk directory tree.

        Args:
            path: Root directory to walk

        Returns:
            List of dicts, each containing:
            - dir: Current directory path
            - files: List of files in this directory
            - dirs: List of subdirectories

        Examples:
            >>> for entry in fs.walk('src'):
            ...     print(f"Directory: {entry['dir']}")
            ...     print(f"Files: {entry['files']}")
        """
        result = []
        root_path = Path(path)

        for dirpath, dirnames, filenames in os.walk(str(root_path)):
            result.append({
                'dir': str(dirpath),
                'dirs': dirnames,
                'files': filenames,
            })

        return result


# Create singleton instance
fs = FSModule()
