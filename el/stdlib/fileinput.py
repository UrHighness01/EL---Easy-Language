"""
EL fileinput Standard Library Module

Thin FFI wrapper around Python's real fileinput module, for iterating
over lines from a list of files (or stdin) as if they were one stream.
"""

import fileinput as _fileinput_module


def input(files=None, inplace=False, backup="", bufsize=0,
          mode="r", openhook=None, encoding=None, errors=None):
    # bufsize was removed from the real fileinput.input() in Python
    # 3.14 (it had been a no-op for a long time before that) - accept
    # it here for backwards-compatible call signatures, but only pass
    # it through on a Python version where it's still a real parameter.
    kwargs = {"inplace": inplace, "backup": backup, "mode": mode, "openhook": openhook}
    import inspect
    if "bufsize" in inspect.signature(_fileinput_module.input).parameters:
        kwargs["bufsize"] = bufsize
    if encoding is not None:
        kwargs["encoding"] = encoding
    if errors is not None:
        kwargs["errors"] = errors
    if files is None:
        return _fileinput_module.input(**kwargs)
    return _fileinput_module.input(files, **kwargs)


def close():
    return _fileinput_module.close()


def nextfile():
    return _fileinput_module.nextfile()


def filename():
    return _fileinput_module.filename()


def lineno():
    return _fileinput_module.lineno()


def filelineno():
    return _fileinput_module.filelineno()


def fileno():
    return _fileinput_module.fileno()


def isfirstline():
    return _fileinput_module.isfirstline()


def isstdin():
    return _fileinput_module.isstdin()


def hook_compressed(filename, mode):
    return _fileinput_module.hook_compressed(filename, mode)


def hook_encoded(encoding, errors=None):
    return _fileinput_module.hook_encoded(encoding, errors=errors)


FileInput = _fileinput_module.FileInput


__all__ = [
    'input', 'close', 'nextfile', 'filename', 'lineno', 'filelineno',
    'fileno', 'isfirstline', 'isstdin', 'hook_compressed', 'hook_encoded',
    'FileInput',
]
