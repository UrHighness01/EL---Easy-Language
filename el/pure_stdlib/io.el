# Pure EL IO Module
# In-memory stream I/O without Python FFI
#
# API:
#   io.StringIO(initial="") -> writable/readable string buffer
#   buf.write(text) -> null
#   buf.read(size=null) -> string
#   buf.readline(size=null) -> string
#   buf.readlines() -> list
#   buf.seek(pos) -> null
#   buf.tell() -> int
#   buf.truncate(size=null) -> null
#   buf.getvalue() -> string
#   buf.writelines(lines) -> null
#   buf.flush() -> null
#   buf.close() -> null
#   buf.closed -> bool
#   buf.__len__() -> int
#   buf.__str__() -> string
#   str(buf) -> string
#   len(buf) -> int

class _StringIO:
    def __str__():
        return self._buf

    def __len__():
        return len(self._buf)

    @property
    def closed():
        return self._closed

    def read(size=null):
        if self._closed:
            raise ValueError("I/O operation on closed file")
        if size == null or size < 0:
            result = self._buf[self._pos:]
            self._pos = len(self._buf)
            return result
        result = self._buf[self._pos:self._pos + int(size)]
        self._pos = self._pos + int(size)
        return result

    def readline(size=null):
        if self._closed:
            raise ValueError("I/O operation on closed file")
        if self._pos >= len(self._buf):
            return ""
        limit = len(self._buf)
        if size != null and size >= 0 and self._pos + int(size) < limit:
            limit = self._pos + int(size)
        i = self._pos
        while i < limit:
            if self._buf[i] == "\n":
                result = self._buf[self._pos:i + 1]
                self._pos = i + 1
                return result
            i = i + 1
        result = self._buf[self._pos:limit]
        self._pos = limit
        return result

    def readlines():
        lines = []
        while true:
            line = self.readline()
            if line == "":
                break
            lines = append(lines, line)
        return lines

    def write(text):
        if self._closed:
            raise ValueError("I/O operation on closed file")
        s = str(text)
        if self._pos > len(self._buf):
            # Matches real Python: seeking past the end then writing
            # pads the gap with NUL characters instead of silently
            # dropping it.
            pad = ""
            i = len(self._buf)
            while i < self._pos:
                pad = pad + "\x00"
                i = i + 1
            self._buf = self._buf + pad + s
        elif self._pos == len(self._buf):
            self._buf = self._buf + s
        else:
            before = self._buf[0:self._pos]
            after = self._buf[self._pos + len(s):]
            self._buf = before + s + after
        self._pos = self._pos + len(s)

    def writelines(lines):
        i = 0
        while i < len(lines):
            self.write(str(lines[i]))
            i = i + 1

    def seek(pos, whence=0):
        if self._closed:
            raise ValueError("I/O operation on closed file")
        if whence == 1:
            self._pos = self._pos + int(pos)
        elif whence == 2:
            self._pos = len(self._buf) + int(pos)
        else:
            self._pos = int(pos)
        return self._pos

    def tell():
        if self._closed:
            raise ValueError("I/O operation on closed file")
        return self._pos

    def truncate(size=null):
        if self._closed:
            raise ValueError("I/O operation on closed file")
        if size == null:
            new_size = self._pos
        else:
            new_size = int(size)
        self._buf = self._buf[0:new_size]
        return new_size

    def getvalue():
        if self._closed:
            raise ValueError("I/O operation on closed file")
        return self._buf

    def flush():
        pass

    def close():
        self._closed = true

    def seekable():
        return true

    def readable():
        return true

    def writable():
        return true

    def __iter__():
        return self

    def __next__():
        line = self.readline()
        if line == "":
            raise StopIteration()
        return line

    def __enter__():
        return self

    def __exit__(exc):
        self.close()
        return false

def StringIO(initial=""):
    buf = _StringIO()
    buf._buf = str(initial)
    buf._pos = 0
    buf._closed = false
    return buf

class _BytesIO:
    def __str__():
        return str(self._buf)

    def __len__():
        return len(self._buf)

    def __bytes__():
        return self._buf

    @property
    def closed():
        return self._closed

    def read(size=null):
        if self._closed:
            raise ValueError("I/O operation on closed file")
        if size == null or size < 0:
            result = self._buf[self._pos:]
            self._pos = len(self._buf)
            return result
        result = self._buf[self._pos:self._pos + int(size)]
        self._pos = self._pos + int(size)
        return result

    def readline(size=null):
        if self._closed:
            raise ValueError("I/O operation on closed file")
        if self._pos >= len(self._buf):
            return b""
        limit = len(self._buf)
        if size != null and size >= 0 and self._pos + int(size) < limit:
            limit = self._pos + int(size)
        i = self._pos
        while i < limit:
            if self._buf[i:i+1] == b"\n":
                result = self._buf[self._pos:i + 1]
                self._pos = i + 1
                return result
            i = i + 1
        result = self._buf[self._pos:limit]
        self._pos = limit
        return result

    def readlines():
        lines = []
        while true:
            line = self.readline()
            if line == b"":
                break
            lines = append(lines, line)
        return lines

    def write(data):
        if self._closed:
            raise ValueError("I/O operation on closed file")
        b = bytes(data)
        if self._pos > len(self._buf):
            # Matches real Python: seeking past the end then writing
            # pads the gap with NUL bytes instead of silently dropping it.
            pad = b""
            i = len(self._buf)
            while i < self._pos:
                pad = pad + b"\x00"
                i = i + 1
            self._buf = self._buf + pad + b
        elif self._pos == len(self._buf):
            self._buf = self._buf + b
        else:
            before = self._buf[0:self._pos]
            after = self._buf[self._pos + len(b):]
            self._buf = before + b + after
        self._pos = self._pos + len(b)

    def writelines(lines):
        i = 0
        while i < len(lines):
            self.write(bytes(lines[i]))
            i = i + 1

    def seek(pos, whence=0):
        if self._closed:
            raise ValueError("I/O operation on closed file")
        if whence == 1:
            self._pos = self._pos + int(pos)
        elif whence == 2:
            self._pos = len(self._buf) + int(pos)
        else:
            self._pos = int(pos)
        return self._pos

    def tell():
        if self._closed:
            raise ValueError("I/O operation on closed file")
        return self._pos

    def truncate(size=null):
        if self._closed:
            raise ValueError("I/O operation on closed file")
        if size == null:
            new_size = self._pos
        else:
            new_size = int(size)
        self._buf = self._buf[0:new_size]
        return new_size

    def getvalue():
        if self._closed:
            raise ValueError("I/O operation on closed file")
        return self._buf

    def flush():
        pass

    def close():
        self._closed = true

    def seekable():
        return true

    def readable():
        return true

    def writable():
        return true

    def __iter__():
        return self

    def __next__():
        line = self.readline()
        if line == b"":
            raise StopIteration()
        return line

    def __enter__():
        return self

    def __exit__(exc):
        self.close()
        return false

def BytesIO(initial=b""):
    buf = _BytesIO()
    buf._buf = bytes(initial)
    buf._pos = 0
    buf._closed = false
    return buf
