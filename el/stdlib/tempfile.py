"""tempfile FFI wrapper for EL — temporary files and directories."""
import tempfile as _tempfile
import os as _os


def mkstemp(suffix=None, prefix=None, dir=None, text=False):
    """Create a named temporary file, return (fd, path). Close fd when done."""
    kwargs = {"text": text}
    if suffix: kwargs["suffix"] = suffix
    if prefix: kwargs["prefix"] = prefix
    if dir: kwargs["dir"] = dir
    fd, path = _tempfile.mkstemp(**kwargs)
    _os.close(fd)
    return path


def mkdtemp(suffix=None, prefix=None, dir=None):
    """Create a temporary directory and return its path."""
    kwargs = {}
    if suffix: kwargs["suffix"] = suffix
    if prefix: kwargs["prefix"] = prefix
    if dir: kwargs["dir"] = dir
    return _tempfile.mkdtemp(**kwargs)


def gettempdir():
    """Return the name of the directory used for temporary files."""
    return _tempfile.gettempdir()


def NamedTemporaryFile(suffix=None, prefix=None, dir=None, mode="w+b", delete=True):
    """Return a file-like temporary file object."""
    kwargs = {"mode": mode, "delete": delete}
    if suffix: kwargs["suffix"] = suffix
    if prefix: kwargs["prefix"] = prefix
    if dir: kwargs["dir"] = dir
    return _tempfile.NamedTemporaryFile(**kwargs)


# Tagged with the real type it constructs, matching el/stdlib/
# datetime.py's date/datetime convention - lets isinstance()/
# issubclass() see the real type through this wrapper instead of
# raising "arg 2 must be a class or tuple of classes".
NamedTemporaryFile._python_type = _tempfile._TemporaryFileWrapper  # type: ignore[attr-defined]


# A context manager that creates a temporary directory and removes it
# (and everything in it) on exit - usable directly in an EL `with` block.
TemporaryDirectory = _tempfile.TemporaryDirectory

# Anonymously-named temporary file object (works as a context manager).
TemporaryFile = _tempfile.TemporaryFile
SpooledTemporaryFile = _tempfile.SpooledTemporaryFile
