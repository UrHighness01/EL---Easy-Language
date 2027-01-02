# Pure EL Pathlib Module
# Object-oriented filesystem paths without Python FFI

# Alias builtins to avoid name shadowing inside class methods
_builtin_file_exists = file_exists
_builtin_is_file = is_file
_builtin_is_dir = is_dir
_builtin_read_text = read_text
_builtin_write_text = write_text
_builtin_mkdir = mkdir
_builtin_remove_file = remove_file
_builtin_list_dir = list_dir
_builtin_os_sep = os_sep
_builtin_os_getcwd = os_getcwd

def _basename(path_str):
    sep = _builtin_os_sep()
    p = str(path_str)
    while len(p) > 1 and p[-1] == sep:
        p = p[0:len(p)-1]
    idx = -1
    i = 0
    while i < len(p):
        if p[i] == sep:
            idx = i
        i = i + 1
    if idx == -1:
        return p
    return p[idx+1:]

def _dirname(path_str):
    sep = _builtin_os_sep()
    p = str(path_str)
    while len(p) > 1 and p[-1] == sep:
        p = p[0:len(p)-1]
    idx = -1
    i = 0
    while i < len(p):
        if p[i] == sep:
            idx = i
        i = i + 1
    if idx == -1:
        return "."
    if idx == 0:
        return sep
    return p[0:idx]

def _ext(path_str):
    base = _basename(path_str)
    dot = -1
    i = 0
    while i < len(base):
        if base[i] == ".":
            dot = i
        i = i + 1
    if dot <= 0:
        return ""
    return base[dot:]

def _join_paths(a, b):
    sep = _builtin_os_sep()
    a_str = str(a)
    b_str = str(b)
    if len(b_str) > 0 and b_str[0] == sep:
        return b_str
    if a_str == "" or a_str == ".":
        return b_str
    if len(a_str) > 0 and a_str[-1] == sep:
        return a_str + b_str
    return a_str + sep + b_str

def _splitall(path_str):
    sep = _builtin_os_sep()
    p = str(path_str)
    parts = []
    if len(p) > 0 and p[0] == sep:
        parts = [sep]
        p = p[1:]
    current = ""
    i = 0
    while i < len(p):
        ch = p[i]
        if ch == sep:
            if current != "":
                parts = append(parts, current)
                current = ""
        else:
            current = current + ch
        i = i + 1
    if current != "":
        parts = append(parts, current)
    return parts

def _glob_segment_match(name, pattern):
    # Minimal shell-glob matcher for a single path segment ('*' and '?'
    # only - Path.match()'s own patterns never need character classes),
    # supporting backtracking on '*' via a standard two-pointer scan.
    n = len(name)
    p = len(pattern)
    ni = 0
    pi = 0
    star_pi = -1
    star_ni = -1
    while ni < n:
        if pi < p and (pattern[pi] == "?" or pattern[pi] == name[ni]):
            ni = ni + 1
            pi = pi + 1
        elif pi < p and pattern[pi] == "*":
            star_pi = pi
            star_ni = ni
            pi = pi + 1
        elif star_pi != -1:
            pi = star_pi + 1
            star_ni = star_ni + 1
            ni = star_ni
        else:
            return false
    while pi < p and pattern[pi] == "*":
        pi = pi + 1
    return pi == p

class _Path:
    @property
    def name():
        return _basename(self._path)

    @property
    def stem():
        b = _basename(self._path)
        e = _ext(self._path)
        if e == "":
            return b
        return b[0:len(b)-len(e)]

    @property
    def suffix():
        return _ext(self._path)

    @property
    def suffixes():
        b = _basename(self._path)
        parts = b.split(".")
        if len(parts) <= 1:
            return []
        # A leading dot (e.g. ".bashrc") isn't itself a suffix split
        # point - matching real Python, which never treats the whole
        # name as empty-stem-plus-suffix for a dotfile.
        if parts[0] == "":
            parts = parts[1:]
        return ["." + p for p in parts[1:]]

    @property
    def parent():
        return Path(_dirname(self._path))

    @property
    def parts():
        # Real Python's PurePath.parts is a tuple, not a list - _splitall()
        # returns a list (used internally for indexing/slicing elsewhere).
        return tuple(_splitall(self._path))

    @property
    def parents():
        result = []
        current = self.parent
        while true:
            result = append(result, current)
            next_parent = current.parent
            if str(next_parent) == str(current):
                break
            current = next_parent
        return result

    @property
    def anchor():
        sep = _builtin_os_sep()
        if len(self._path) > 0 and self._path[0] == sep:
            return sep
        if len(self._path) >= 2 and self._path[1] == ":":
            return self._path[0:3]
        return ""

    def __str__():
        return self._path

    def as_posix():
        return self._path.replace("\\", "/")

    def __eq__(other):
        try:
            return self._path == other._path
        except e:
            return false

    def __hash__():
        return hash(self._path)

    def __lt__(other):
        if isinstance(other, _Path):
            return self._path < other._path
        return NotImplemented

    def __le__(other):
        if isinstance(other, _Path):
            return self._path <= other._path
        return NotImplemented

    def __gt__(other):
        if isinstance(other, _Path):
            return self._path > other._path
        return NotImplemented

    def __ge__(other):
        if isinstance(other, _Path):
            return self._path >= other._path
        return NotImplemented

    def __truediv__(other):
        return Path(_join_paths(self._path, str(other)))

    def exists():
        return _builtin_file_exists(self._path)

    def is_file():
        return _builtin_is_file(self._path)

    def is_dir():
        return _builtin_is_dir(self._path)

    def is_absolute():
        sep = _builtin_os_sep()
        if len(self._path) > 0 and self._path[0] == sep:
            return true
        if len(self._path) >= 2 and self._path[1] == ":":
            return true
        return false

    def absolute():
        if self.is_absolute():
            return self
        return Path(_join_paths(_builtin_os_getcwd(), self._path))

    def resolve(strict=false):
        # Joins against the cwd if relative (like absolute()), then
        # collapses "." and ".." segments - unlike absolute(), which
        # leaves ".."/"." in place, matching real Python's own
        # distinction between the two.
        base = self if self.is_absolute() else self.absolute()
        sep = _builtin_os_sep()
        all_parts = _splitall(base._path)
        anchor = ""
        segments = all_parts
        if len(all_parts) > 0 and all_parts[0] == sep:
            anchor = sep
            segments = all_parts[1:]
        resolved = []
        for seg in segments:
            if seg == "." or seg == "":
                continue
            elif seg == "..":
                if resolved:
                    resolved.pop()
            else:
                resolved.append(seg)
        return Path(anchor + sep.join(resolved))

    def relative_to(other):
        own_parts = self.parts
        other_path = other if isinstance(other, _Path) else Path(str(other))
        other_parts = other_path.parts
        if len(other_parts) > len(own_parts) or own_parts[0:len(other_parts)] != other_parts:
            raise ValueError(repr(str(self._path)) + " is not in the subpath of " + repr(str(other_path._path)))
        remaining = own_parts[len(other_parts):]
        if len(remaining) == 0:
            return Path(".")
        sep = _builtin_os_sep()
        return Path(sep.join(remaining))

    def is_relative_to(other):
        try:
            self.relative_to(other)
            return true
        except ValueError:
            return false

    def match(pattern):
        pattern_parts = _splitall(str(pattern))
        own_parts = self.parts
        if len(pattern_parts) > len(own_parts):
            return false
        own_tail = own_parts[len(own_parts) - len(pattern_parts):]
        i = 0
        while i < len(pattern_parts):
            if not _glob_segment_match(own_tail[i], pattern_parts[i]):
                return false
            i = i + 1
        return true

    def read_text():
        return _builtin_read_text(self._path)

    def write_text(content):
        _builtin_write_text(self._path, str(content))

    def mkdir(mode=null, parents=false, exist_ok=false):
        if parents:
            _os = py_import("os")
            try:
                _os.makedirs(self._path, exist_ok=exist_ok)
            except FileExistsError:
                if not exist_ok:
                    raise
            return
        try:
            _builtin_mkdir(self._path)
        except FileExistsError:
            if not exist_ok:
                raise

    def rmdir():
        _os = py_import("os")
        _os.rmdir(self._path)

    def touch(mode=null, exist_ok=true):
        _p = py_import("pathlib")
        if mode is null:
            _p.Path(self._path).touch(exist_ok=exist_ok)
        else:
            _p.Path(self._path).touch(mode, exist_ok)

    # Remaining Path methods that delegate to the real pathlib.Path
    # (same approach touch() above already uses) - these previously just
    # didn't exist on the pure overlay's _Path at all ("Attribute ...
    # not found"), even though the FFI pathlib exposes them.
    def read_bytes():
        return py_import("pathlib").Path(self._path).read_bytes()

    def write_bytes(data):
        py_import("pathlib").Path(self._path).write_bytes(data)

    def stat():
        return py_import("pathlib").Path(self._path).stat()

    def lstat():
        return py_import("pathlib").Path(self._path).lstat()

    def expanduser():
        return Path(str(py_import("pathlib").Path(self._path).expanduser()))

    def as_uri():
        return py_import("pathlib").Path(self._path).as_uri()

    def is_symlink():
        return py_import("pathlib").Path(self._path).is_symlink()

    def is_mount():
        return py_import("pathlib").Path(self._path).is_mount()

    def rename(target):
        return Path(str(py_import("pathlib").Path(self._path).rename(str(target))))

    def replace(target):
        return Path(str(py_import("pathlib").Path(self._path).replace(str(target))))

    def symlink_to(target, target_is_directory=false):
        py_import("pathlib").Path(self._path).symlink_to(str(target), target_is_directory=target_is_directory)

    def chmod(mode):
        py_import("pathlib").Path(self._path).chmod(mode)

    def open(mode="r", buffering=-1, encoding=null, errors=null, newline=null):
        return py_import("pathlib").Path(self._path).open(mode, buffering, encoding, errors, newline)

    def owner():
        return py_import("pathlib").Path(self._path).owner()

    def group():
        return py_import("pathlib").Path(self._path).group()

    def walk(top_down=true, on_error=null, follow_symlinks=false):
        _p = py_import("pathlib")
        return _p.Path(self._path).walk(top_down=top_down, on_error=on_error, follow_symlinks=follow_symlinks)

    def unlink(missing_ok=false):
        try:
            _builtin_remove_file(self._path)
        except FileNotFoundError:
            if not missing_ok:
                raise

    def glob(pattern):
        # Delegates to the glob module's own full-pathname matching
        # (wildcards in any path segment, not just the last one, and
        # "**" recursive segments) - the previous implementation here
        # only matched a single path segment against the whole
        # pattern, silently finding nothing for a multi-segment
        # pattern like "*/*.txt" or "**/*.txt".
        import glob as _glob_module
        sep = _builtin_os_sep()
        full_pattern = self._path + sep + pattern
        return [Path(p) for p in _glob_module.glob(full_pattern, recursive=true)]

    def rglob(pattern):
        import glob as _glob_module
        sep = _builtin_os_sep()
        full_pattern = self._path + sep + "**" + sep + pattern
        return [Path(p) for p in _glob_module.glob(full_pattern, recursive=true)]

    def iterdir():
        items = _builtin_list_dir(self._path)
        result = []
        i = 0
        while i < len(items):
            result = append(result, Path(self._path + "/" + items[i]))
            i = i + 1
        return result

    def with_suffix(new_suffix):
        b = _basename(self._path)
        d = _dirname(self._path)
        e = _ext(self._path)
        if e == "":
            new_name = b + str(new_suffix)
        else:
            new_name = b[0:len(b)-len(e)] + str(new_suffix)
        sep = _builtin_os_sep()
        if d == "." or d == "":
            return Path(new_name)
        if d == sep:
            return Path(sep + new_name)
        return Path(d + sep + new_name)

    def with_stem(new_stem):
        return self.with_name(str(new_stem) + self.suffix)

    def with_name(new_name):
        d = _dirname(self._path)
        sep = _builtin_os_sep()
        if d == "." or d == "":
            return Path(str(new_name))
        if d == sep:
            return Path(sep + str(new_name))
        return Path(d + sep + str(new_name))

    def joinpath(a, b=null, c=null):
        result = self._path
        args = [a]
        if b != null:
            args = append(args, b)
        if c != null:
            args = append(args, c)
        i = 0
        while i < len(args):
            result = _join_paths(result, args[i])
            i = i + 1
        return Path(result)

def Path(*parts):
    # Like real Python's Path(*pathsegments): accepts any number of path
    # components (joined the same way as `/` / os.path.join) or a single
    # string; Path() with no args is Path("."). Previously only exactly
    # one positional argument was accepted, so Path(d, "a.txt") raised
    # "Path() takes 1 positional argument(s) but 2 were given".
    if len(parts) == 0:
        result = "."
    else:
        result = str(parts[0])
        i = 1
        while i < len(parts):
            result = _join_paths(result, str(parts[i]))
            i = i + 1
    p = _Path()
    p._path = result
    return p

def cwd():
    return Path(".")

def home():
    # Real Python's Path.home() resolves the current user's home
    # directory (via os.path.expanduser("~")) - this previously
    # returned a hardcoded "/home/jmax", which is wrong for any other
    # user/machine/CI environment.
    h = getenv("HOME")
    if h != null and h != "":
        return Path(h)
    return Path(str(py_import("pathlib").Path.home()))

# Module-level helper functions matching the FFI pathlib wrapper's
# (and Python pathlib's module-level) API - these were missing from
# the pure overlay ("Attribute ... not found").
def create_path(*args):
    return Path(*args)

def exists(path):
    return Path(str(path)).exists()

def get_parent(path):
    return Path(str(path)).parent

def get_name(path):
    return Path(str(path)).name

def get_stem(path):
    return Path(str(path)).stem

def get_suffix(path):
    return Path(str(path)).suffix

def joinpath(path, *other):
    return Path(str(path)).joinpath(*other)

def resolve(path):
    return Path(str(path)).resolve()

def glob(path, pattern):
    return Path(str(path)).glob(pattern)

# Real Python exposes Path.cwd()/Path.home() as classmethods - since this
# overlay models Path as a factory function rather than a real class,
# attach the module-level cwd()/home() onto it as attributes so the
# standard `Path.cwd()`/`Path.home()` spelling works too (previously it
# failed with "Left side of '.' must be a module, class, or instance").
Path.cwd = cwd
Path.home = home
