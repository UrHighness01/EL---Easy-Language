"""
Tests for File System Operations Module (fs.el)

Tests cover all fs.el functions with various scenarios:
- Reading and writing files
- Directory operations
- Path manipulation
- File metadata
- Pattern matching
- Error conditions
"""

import pytest
import tempfile
import shutil
from pathlib import Path
import time
import os

from el.stdlib.fs import fs


class TestFileReading:
    """Tests for reading files."""

    def test_read_simple_file(self, tmp_path):
        """Test reading a simple text file."""
        file = tmp_path / "test.txt"
        file.write_text("Hello, World!")

        content = fs.read(str(file))
        assert content == "Hello, World!"

    def test_read_multiline_file(self, tmp_path):
        """Test reading a multi-line file."""
        file = tmp_path / "multi.txt"
        file.write_text("Line 1\nLine 2\nLine 3")

        content = fs.read(str(file))
        assert content == "Line 1\nLine 2\nLine 3"

    def test_read_lines(self, tmp_path):
        """Test reading file as list of lines."""
        file = tmp_path / "lines.txt"
        file.write_text("Line 1\nLine 2\nLine 3")

        lines = fs.read_lines(str(file))
        assert lines == ["Line 1", "Line 2", "Line 3"]

    def test_read_bytes(self, tmp_path):
        """Test reading file as bytes."""
        file = tmp_path / "binary.bin"
        file.write_bytes(b"\x00\x01\x02\x03")

        data = fs.read_bytes(str(file))
        assert data == b"\x00\x01\x02\x03"

    def test_read_nonexistent_file(self):
        """Test reading a file that doesn't exist."""
        with pytest.raises(FileNotFoundError):
            fs.read("nonexistent_file_12345.txt")


class TestFileWriting:
    """Tests for writing files."""

    def test_write_simple_file(self, tmp_path):
        """Test writing a simple text file."""
        file = tmp_path / "output.txt"

        fs.write(str(file), "Test content")

        assert file.read_text() == "Test content"

    def test_write_overwrites_existing(self, tmp_path):
        """Test that write overwrites existing files."""
        file = tmp_path / "overwrite.txt"
        file.write_text("Old content")

        fs.write(str(file), "New content")

        assert file.read_text() == "New content"

    def test_write_creates_parent_dirs(self, tmp_path):
        """Test that write creates parent directories."""
        file = tmp_path / "subdir" / "nested" / "file.txt"

        fs.write(str(file), "Content")

        assert file.exists()
        assert file.read_text() == "Content"

    def test_append_to_file(self, tmp_path):
        """Test appending to a file."""
        file = tmp_path / "append.txt"

        fs.write(str(file), "Line 1\n")
        fs.append(str(file), "Line 2\n")
        fs.append(str(file), "Line 3\n")

        assert file.read_text() == "Line 1\nLine 2\nLine 3\n"

    def test_write_lines(self, tmp_path):
        """Test writing list of lines."""
        file = tmp_path / "lines.txt"

        fs.write_lines(str(file), ["Line 1", "Line 2", "Line 3"])

        assert file.read_text() == "Line 1\nLine 2\nLine 3\n"

    def test_write_bytes(self, tmp_path):
        """Test writing raw bytes."""
        file = tmp_path / "binary.bin"

        fs.write_bytes(str(file), b"\x00\x01\x02\x03")

        assert file.read_bytes() == b"\x00\x01\x02\x03"


class TestFileChecks:
    """Tests for file existence and type checks."""

    def test_exists_file(self, tmp_path):
        """Test checking if file exists."""
        file = tmp_path / "exists.txt"
        file.write_text("content")

        assert fs.exists(str(file)) is True
        assert fs.exists(str(tmp_path / "nonexistent.txt")) is False

    def test_is_file(self, tmp_path):
        """Test checking if path is a file."""
        file = tmp_path / "file.txt"
        file.write_text("content")

        assert fs.is_file(str(file)) is True
        assert fs.is_file(str(tmp_path)) is False

    def test_is_dir(self, tmp_path):
        """Test checking if path is a directory."""
        assert fs.is_dir(str(tmp_path)) is True

        file = tmp_path / "file.txt"
        file.write_text("content")
        assert fs.is_dir(str(file)) is False


class TestDirectoryOperations:
    """Tests for directory operations."""

    def test_mkdir_simple(self, tmp_path):
        """Test creating a directory."""
        dir_path = tmp_path / "newdir"

        fs.mkdir(str(dir_path))

        assert dir_path.exists()
        assert dir_path.is_dir()

    def test_mkdir_with_parents(self, tmp_path):
        """Test creating nested directories."""
        dir_path = tmp_path / "a" / "b" / "c"

        fs.mkdir(str(dir_path), parents=True)

        assert dir_path.exists()
        assert dir_path.is_dir()

    def test_listdir(self, tmp_path):
        """Test listing directory contents."""
        (tmp_path / "file1.txt").write_text("content")
        (tmp_path / "file2.txt").write_text("content")
        (tmp_path / "subdir").mkdir()

        contents = fs.listdir(str(tmp_path))

        assert set(contents) == {"file1.txt", "file2.txt", "subdir"}

    def test_rmdir(self, tmp_path):
        """Test removing empty directory."""
        dir_path = tmp_path / "toremove"
        dir_path.mkdir()

        fs.rmdir(str(dir_path))

        assert not dir_path.exists()

    def test_rmdir_recursive(self, tmp_path):
        """Test removing directory with contents."""
        dir_path = tmp_path / "parent"
        dir_path.mkdir()
        (dir_path / "file.txt").write_text("content")
        (dir_path / "subdir").mkdir()

        fs.rmdir(str(dir_path), recursive=True)

        assert not dir_path.exists()


class TestFileMetadata:
    """Tests for file metadata operations."""

    def test_stat(self, tmp_path):
        """Test getting file metadata."""
        file = tmp_path / "file.txt"
        file.write_text("Hello")

        info = fs.stat(str(file))

        assert info['size'] == 5
        assert info['is_file'] is True
        assert info['is_dir'] is False
        assert 'mtime' in info
        assert 'ctime' in info

    def test_size(self, tmp_path):
        """Test getting file size."""
        file = tmp_path / "file.txt"
        file.write_text("12345")

        size = fs.size(str(file))

        assert size == 5


class TestPathOperations:
    """Tests for path manipulation."""

    def test_join(self):
        """Test joining path components."""
        result = fs.join("a", "b", "c")

        # Should work on both Windows and Unix
        assert "a" in result
        assert "b" in result
        assert "c" in result

    def test_basename(self):
        """Test getting filename from path."""
        assert fs.basename("/home/user/file.txt") == "file.txt"
        assert fs.basename("C:\\Users\\user\\file.txt") == "file.txt"

    def test_dirname(self, tmp_path):
        """Test getting directory from path."""
        file = tmp_path / "file.txt"

        dirname = fs.dirname(str(file))

        assert str(tmp_path) == dirname

    def test_ext(self):
        """Test getting file extension."""
        assert fs.ext("file.txt") == ".txt"
        assert fs.ext("archive.tar.gz") == ".gz"
        assert fs.ext("noext") == ""

    def test_absolute(self, tmp_path):
        """Test getting absolute path."""
        file = tmp_path / "file.txt"
        file.write_text("content")

        # Change to tmp_path directory
        old_cwd = os.getcwd()
        try:
            os.chdir(tmp_path)

            abs_path = fs.absolute("file.txt")

            assert Path(abs_path).is_absolute()
            assert "file.txt" in abs_path
        finally:
            os.chdir(old_cwd)


class TestFileOperations:
    """Tests for file operations like copy, move, touch."""

    def test_copy(self, tmp_path):
        """Test copying a file."""
        src = tmp_path / "source.txt"
        dst = tmp_path / "dest.txt"
        src.write_text("Content to copy")

        fs.copy(str(src), str(dst))

        assert dst.exists()
        assert dst.read_text() == "Content to copy"
        assert src.exists()  # Source should still exist

    def test_copy_creates_dirs(self, tmp_path):
        """Test that copy creates parent directories."""
        src = tmp_path / "source.txt"
        dst = tmp_path / "subdir" / "dest.txt"
        src.write_text("Content")

        fs.copy(str(src), str(dst))

        assert dst.exists()

    def test_move(self, tmp_path):
        """Test moving/renaming a file."""
        src = tmp_path / "source.txt"
        dst = tmp_path / "dest.txt"
        src.write_text("Content to move")

        fs.move(str(src), str(dst))

        assert dst.exists()
        assert dst.read_text() == "Content to move"
        assert not src.exists()  # Source should be gone

    def test_touch(self, tmp_path):
        """Test creating empty file with touch."""
        file = tmp_path / "touched.txt"

        fs.touch(str(file))

        assert file.exists()
        assert file.read_text() == ""

    def test_touch_updates_mtime(self, tmp_path):
        """Test that touch updates modification time."""
        file = tmp_path / "file.txt"
        file.write_text("content")

        old_mtime = file.stat().st_mtime
        time.sleep(0.01)  # Small delay

        fs.touch(str(file))

        new_mtime = file.stat().st_mtime
        assert new_mtime > old_mtime

    def test_remove(self, tmp_path):
        """Test removing a file."""
        file = tmp_path / "toremove.txt"
        file.write_text("content")

        fs.remove(str(file))

        assert not file.exists()


class TestPatternMatching:
    """Tests for glob pattern matching."""

    def test_glob_simple(self, tmp_path):
        """Test simple glob pattern."""
        (tmp_path / "file1.txt").write_text("a")
        (tmp_path / "file2.txt").write_text("b")
        (tmp_path / "file3.md").write_text("c")

        old_cwd = os.getcwd()
        try:
            os.chdir(tmp_path)

            txt_files = fs.glob("*.txt")

            # Extract just filenames for comparison
            filenames = [Path(f).name for f in txt_files]
            assert set(filenames) == {"file1.txt", "file2.txt"}
        finally:
            os.chdir(old_cwd)

    def test_glob_recursive(self, tmp_path):
        """Test recursive glob pattern."""
        (tmp_path / "file1.py").write_text("a")
        (tmp_path / "subdir").mkdir()
        (tmp_path / "subdir" / "file2.py").write_text("b")
        (tmp_path / "subdir" / "nested").mkdir()
        (tmp_path / "subdir" / "nested" / "file3.py").write_text("c")

        old_cwd = os.getcwd()
        try:
            os.chdir(tmp_path)

            py_files = fs.glob("**/*.py")

            # Should find all 3 Python files
            assert len(py_files) >= 3
        finally:
            os.chdir(old_cwd)

    def test_walk(self, tmp_path):
        """Test walking directory tree."""
        (tmp_path / "file1.txt").write_text("a")
        (tmp_path / "subdir1").mkdir()
        (tmp_path / "subdir1" / "file2.txt").write_text("b")
        (tmp_path / "subdir2").mkdir()
        (tmp_path / "subdir2" / "file3.txt").write_text("c")

        entries = fs.walk(str(tmp_path))

        # Should have root + 2 subdirs = 3 entries
        assert len(entries) == 3

        # Root entry
        root_entry = entries[0]
        assert 'dir' in root_entry
        assert 'files' in root_entry
        assert 'dirs' in root_entry
        assert 'file1.txt' in root_entry['files']
        assert set(root_entry['dirs']) == {'subdir1', 'subdir2'}


class TestErrorHandling:
    """Tests for error conditions."""

    def test_read_nonexistent(self):
        """Test reading nonexistent file raises error."""
        with pytest.raises(FileNotFoundError):
            fs.read("this_file_does_not_exist_12345.txt")

    def test_remove_nonexistent(self):
        """Test removing nonexistent file raises error."""
        with pytest.raises(FileNotFoundError):
            fs.remove("this_file_does_not_exist_12345.txt")

    def test_rmdir_nonempty_without_recursive(self, tmp_path):
        """Test removing non-empty directory without recursive flag."""
        dir_path = tmp_path / "nonempty"
        dir_path.mkdir()
        (dir_path / "file.txt").write_text("content")

        with pytest.raises(OSError):
            fs.rmdir(str(dir_path), recursive=False)

    def test_mkdir_existing_without_parents(self, tmp_path):
        """Test creating existing directory without parents flag."""
        dir_path = tmp_path / "existing"
        dir_path.mkdir()

        with pytest.raises(FileExistsError):
            fs.mkdir(str(dir_path), parents=False)


class TestCrossPlatform:
    """Tests for cross-platform compatibility."""

    def test_path_separators(self, tmp_path):
        """Test that path operations work with different separators."""
        # Should work regardless of OS
        subdir = tmp_path / "sub"
        subdir.mkdir()
        file = subdir / "file.txt"
        file.write_text("content")

        # Test with forward slashes (should work on Windows too)
        path_str = str(file).replace("\\", "/")
        content = fs.read(path_str)

        assert content == "content"

    def test_special_characters_in_names(self, tmp_path):
        """Test files with special characters in names."""
        special_names = [
            "file with spaces.txt",
            "file-with-dashes.txt",
            "file_with_underscores.txt",
            "file.multiple.dots.txt",
        ]

        for name in special_names:
            file = tmp_path / name
            fs.write(str(file), "content")

            assert fs.exists(str(file))
            assert fs.read(str(file)) == "content"


class TestRealWorldScenarios:
    """Tests for real-world usage scenarios."""

    def test_config_file_workflow(self, tmp_path):
        """Test typical config file read/write workflow."""
        config_file = tmp_path / "config.txt"

        # Write initial config
        fs.write(str(config_file), "setting1=value1\nsetting2=value2")

        # Read and modify
        lines = fs.read_lines(str(config_file))
        lines.append("setting3=value3")

        # Write back
        fs.write_lines(str(config_file), lines)

        # Verify
        content = fs.read(str(config_file))
        assert "setting3=value3" in content

    def test_log_file_workflow(self, tmp_path):
        """Test typical log file append workflow."""
        log_file = tmp_path / "app.log"

        # Append multiple log entries
        fs.append(str(log_file), "2025-10-06 10:00:00 - App started\n")
        fs.append(str(log_file), "2025-10-06 10:00:01 - User logged in\n")
        fs.append(str(log_file), "2025-10-06 10:00:02 - Data processed\n")

        # Read all logs
        logs = fs.read_lines(str(log_file))

        assert len(logs) == 3
        assert "App started" in logs[0]

    def test_backup_workflow(self, tmp_path):
        """Test typical backup workflow."""
        data_dir = tmp_path / "data"
        backup_dir = tmp_path / "backup"

        data_dir.mkdir()
        (data_dir / "important.txt").write_text("Important data")

        # Copy to backup
        fs.mkdir(str(backup_dir))
        fs.copy(
            str(data_dir / "important.txt"),
            str(backup_dir / "important.txt")
        )

        # Verify backup
        assert fs.exists(str(backup_dir / "important.txt"))
        assert fs.read(str(backup_dir / "important.txt")) == "Important data"

    def test_file_organization_workflow(self, tmp_path):
        """Test organizing files by extension."""
        # Create mixed files
        (tmp_path / "doc1.txt").write_text("text")
        (tmp_path / "doc2.txt").write_text("text")
        (tmp_path / "image1.png").write_bytes(b"png")
        (tmp_path / "data.json").write_text("json")

        # Organize by creating subdirectories
        txt_dir = tmp_path / "txt_files"
        fs.mkdir(str(txt_dir))

        # Move all txt files
        old_cwd = os.getcwd()
        try:
            os.chdir(tmp_path)
            txt_files = fs.glob("*.txt")

            for txt_file in txt_files:
                fs.move(txt_file, str(txt_dir / Path(txt_file).name))

            # Verify
            organized = fs.listdir(str(txt_dir))
            assert set(organized) == {"doc1.txt", "doc2.txt"}
        finally:
            os.chdir(old_cwd)
