"""EL stat Standard Library Module

Thin FFI wrapper around Python's real stat module (constants/functions
for interpreting os.stat()/os.lstat() results).
"""

import stat as _stat_module

ST_MODE = _stat_module.ST_MODE
ST_INO = _stat_module.ST_INO
ST_DEV = _stat_module.ST_DEV
ST_NLINK = _stat_module.ST_NLINK
ST_UID = _stat_module.ST_UID
ST_GID = _stat_module.ST_GID
ST_SIZE = _stat_module.ST_SIZE
ST_ATIME = _stat_module.ST_ATIME
ST_MTIME = _stat_module.ST_MTIME
ST_CTIME = _stat_module.ST_CTIME

S_IFDIR = _stat_module.S_IFDIR
S_IFCHR = _stat_module.S_IFCHR
S_IFBLK = _stat_module.S_IFBLK
S_IFREG = _stat_module.S_IFREG
S_IFIFO = _stat_module.S_IFIFO
S_IFLNK = _stat_module.S_IFLNK
S_IFSOCK = _stat_module.S_IFSOCK

S_ISUID = _stat_module.S_ISUID
S_ISGID = _stat_module.S_ISGID
S_ENFMT = _stat_module.S_ENFMT
S_ISVTX = _stat_module.S_ISVTX
S_IREAD = _stat_module.S_IREAD
S_IWRITE = _stat_module.S_IWRITE
S_IEXEC = _stat_module.S_IEXEC
S_IRWXU = _stat_module.S_IRWXU
S_IRUSR = _stat_module.S_IRUSR
S_IWUSR = _stat_module.S_IWUSR
S_IXUSR = _stat_module.S_IXUSR
S_IRWXG = _stat_module.S_IRWXG
S_IRGRP = _stat_module.S_IRGRP
S_IWGRP = _stat_module.S_IWGRP
S_IXGRP = _stat_module.S_IXGRP
S_IRWXO = _stat_module.S_IRWXO
S_IROTH = _stat_module.S_IROTH
S_IWOTH = _stat_module.S_IWOTH
S_IXOTH = _stat_module.S_IXOTH


def S_IMODE(mode):
    return _stat_module.S_IMODE(mode)


def S_IFMT(mode):
    return _stat_module.S_IFMT(mode)


def S_ISDIR(mode):
    return _stat_module.S_ISDIR(mode)


def S_ISCHR(mode):
    return _stat_module.S_ISCHR(mode)


def S_ISBLK(mode):
    return _stat_module.S_ISBLK(mode)


def S_ISREG(mode):
    return _stat_module.S_ISREG(mode)


def S_ISFIFO(mode):
    return _stat_module.S_ISFIFO(mode)


def S_ISLNK(mode):
    return _stat_module.S_ISLNK(mode)


def S_ISSOCK(mode):
    return _stat_module.S_ISSOCK(mode)


def filemode(mode):
    return _stat_module.filemode(mode)


__all__ = [
    'ST_MODE', 'ST_INO', 'ST_DEV', 'ST_NLINK', 'ST_UID', 'ST_GID', 'ST_SIZE',
    'ST_ATIME', 'ST_MTIME', 'ST_CTIME',
    'S_IMODE', 'S_IFMT',
    'S_IFDIR', 'S_IFCHR', 'S_IFBLK', 'S_IFREG', 'S_IFIFO', 'S_IFLNK', 'S_IFSOCK',
    'S_ISDIR', 'S_ISCHR', 'S_ISBLK', 'S_ISREG', 'S_ISFIFO', 'S_ISLNK', 'S_ISSOCK',
    'S_ISUID', 'S_ISGID', 'S_ENFMT', 'S_ISVTX',
    'S_IREAD', 'S_IWRITE', 'S_IEXEC',
    'S_IRWXU', 'S_IRUSR', 'S_IWUSR', 'S_IXUSR',
    'S_IRWXG', 'S_IRGRP', 'S_IWGRP', 'S_IXGRP',
    'S_IRWXO', 'S_IROTH', 'S_IWOTH', 'S_IXOTH',
    'filemode',
]
