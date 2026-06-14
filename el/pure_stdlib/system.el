# Pure EL System Module
# System information and utilities without Python FFI

def hostname():
    try:
        return getenv("HOSTNAME")
    except e:
        pass
    try:
        return getenv("HOST")
    except e:
        pass
    return "unknown"

def username():
    try:
        return getenv("USER")
    except e:
        pass
    try:
        return getenv("LOGNAME")
    except e:
        pass
    return "unknown"

def os_type():
    return getenv("OS", "linux")

def home_dir():
    try:
        return getenv("HOME")
    except e:
        return "/tmp"

def temp_dir():
    try:
        t = getenv("TMPDIR")
        if t != null and t != "":
            return t
    except e:
        pass
    try:
        t = getenv("TEMP")
        if t != null and t != "":
            return t
    except e:
        pass
    return "/tmp"

def shell():
    try:
        s = getenv("SHELL")
        if s != null and s != "":
            return s
    except e:
        pass
    return "/bin/sh"

def path_sep():
    return ":"

def pid():
    return py_import("os").getpid()

def cpu_count():
    return py_import("os").cpu_count()
