# Pure EL stat - constants/functions for interpreting os.stat()/os.lstat()
# results, ported directly from CPython's own stat.py (pure bit
# arithmetic, no FFI needed).

ST_MODE = 0
ST_INO = 1
ST_DEV = 2
ST_NLINK = 3
ST_UID = 4
ST_GID = 5
ST_SIZE = 6
ST_ATIME = 7
ST_MTIME = 8
ST_CTIME = 9

def S_IMODE(mode):
    return mode & 0o7777

def S_IFMT(mode):
    return mode & 0o170000

S_IFDIR = 0o040000
S_IFCHR = 0o020000
S_IFBLK = 0o060000
S_IFREG = 0o100000
S_IFIFO = 0o010000
S_IFLNK = 0o120000
S_IFSOCK = 0o140000
S_IFDOOR = 0
S_IFPORT = 0
S_IFWHT = 0

def S_ISDIR(mode):
    return S_IFMT(mode) == S_IFDIR

def S_ISCHR(mode):
    return S_IFMT(mode) == S_IFCHR

def S_ISBLK(mode):
    return S_IFMT(mode) == S_IFBLK

def S_ISREG(mode):
    return S_IFMT(mode) == S_IFREG

def S_ISFIFO(mode):
    return S_IFMT(mode) == S_IFIFO

def S_ISLNK(mode):
    return S_IFMT(mode) == S_IFLNK

def S_ISSOCK(mode):
    return S_IFMT(mode) == S_IFSOCK

def S_ISDOOR(mode):
    return false

def S_ISPORT(mode):
    return false

def S_ISWHT(mode):
    return false

S_ISUID = 0o4000
S_ISGID = 0o2000
S_ENFMT = S_ISGID
S_ISVTX = 0o1000
S_IREAD = 0o0400
S_IWRITE = 0o0200
S_IEXEC = 0o0100
S_IRWXU = 0o0700
S_IRUSR = 0o0400
S_IWUSR = 0o0200
S_IXUSR = 0o0100
S_IRWXG = 0o0070
S_IRGRP = 0o0040
S_IWGRP = 0o0020
S_IXGRP = 0o0010
S_IRWXO = 0o0007
S_IROTH = 0o0004
S_IWOTH = 0o0002
S_IXOTH = 0o0001

_filemode_table = [
    [(S_IFLNK, "l"), (S_IFSOCK, "s"), (S_IFREG, "-"), (S_IFBLK, "b"),
     (S_IFDIR, "d"), (S_IFCHR, "c"), (S_IFIFO, "p")],
    [(S_IRUSR, "r")],
    [(S_IWUSR, "w")],
    [(S_IXUSR | S_ISUID, "s"), (S_ISUID, "S"), (S_IXUSR, "x")],
    [(S_IRGRP, "r")],
    [(S_IWGRP, "w")],
    [(S_IXGRP | S_ISGID, "s"), (S_ISGID, "S"), (S_IXGRP, "x")],
    [(S_IROTH, "r")],
    [(S_IWOTH, "w")],
    [(S_IXOTH | S_ISVTX, "t"), (S_ISVTX, "T"), (S_IXOTH, "x")],
]

def filemode(mode):
    # Like CPython's stat.filemode(): a ten-character "ls -l"-style
    # permission string (e.g. "-rwxr-xr-x").
    perm = []
    index = 0
    for table in _filemode_table:
        for bit, char in table:
            if mode & bit == bit:
                perm.append(char)
                break
        else:
            if index == 0:
                # Unknown filetype, matching CPython's stat.filemode().
                perm.append("?")
            else:
                perm.append("-")
        index = index + 1
    return "".join(perm)

__all__ = [
    'ST_MODE', 'ST_INO', 'ST_DEV', 'ST_NLINK', 'ST_UID', 'ST_GID', 'ST_SIZE',
    'ST_ATIME', 'ST_MTIME', 'ST_CTIME',
    'S_IMODE', 'S_IFMT',
    'S_IFDIR', 'S_IFCHR', 'S_IFBLK', 'S_IFREG', 'S_IFIFO', 'S_IFLNK', 'S_IFSOCK',
    'S_IFDOOR', 'S_IFPORT', 'S_IFWHT',
    'S_ISDIR', 'S_ISCHR', 'S_ISBLK', 'S_ISREG', 'S_ISFIFO', 'S_ISLNK', 'S_ISSOCK',
    'S_ISDOOR', 'S_ISPORT', 'S_ISWHT',
    'S_ISUID', 'S_ISGID', 'S_ENFMT', 'S_ISVTX',
    'S_IREAD', 'S_IWRITE', 'S_IEXEC',
    'S_IRWXU', 'S_IRUSR', 'S_IWUSR', 'S_IXUSR',
    'S_IRWXG', 'S_IRGRP', 'S_IWGRP', 'S_IXGRP',
    'S_IRWXO', 'S_IROTH', 'S_IWOTH', 'S_IXOTH',
    'filemode',
]
