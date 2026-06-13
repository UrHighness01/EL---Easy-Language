"""
socket module - TCP/UDP networking.

Example:
    import socket

    # TCP client
    s = socket.socket()
    s.connect('127.0.0.1', 8080)
    s.sendall('hello')
    data = s.recv(1024)
    s.close()

    # TCP server
    srv = socket.socket()
    srv.bind('', 8080)
    srv.listen(5)
    conn, addr = srv.accept()
    data = conn.recv(1024)
    conn.sendall(data)
    conn.close()
    srv.close()
"""

import socket as _socket


class ELSocket:
    """Thin EL wrapper around Python socket.socket."""

    def __init__(self, family=_socket.AF_INET, type_=_socket.SOCK_STREAM):
        self._sock = _socket.socket(family, type_)

    # ── server side ────────────────────────────────────────────────────────

    def bind(self, host, port):
        self._sock.bind((host, int(port)))

    def listen(self, backlog=5):
        self._sock.listen(int(backlog))

    def accept(self):
        conn, addr = self._sock.accept()
        wrapped = ELSocket.__new__(ELSocket)
        wrapped._sock = conn
        return [wrapped, list(addr)]

    def setsockopt(self, level, optname, value):
        self._sock.setsockopt(level, optname, value)

    # ── client side ────────────────────────────────────────────────────────

    def connect(self, host, port):
        self._sock.connect((str(host), int(port)))

    # ── I/O ───────────────────────────────────────────────────────────────

    def sendall(self, data):
        if isinstance(data, str):
            data = data.encode()
        self._sock.sendall(data)

    def send(self, data):
        if isinstance(data, str):
            data = data.encode()
        return self._sock.send(data)

    def recv(self, bufsize=4096):
        raw = self._sock.recv(int(bufsize))
        try:
            return raw.decode()
        except UnicodeDecodeError:
            return raw

    def recv_bytes(self, bufsize=4096):
        return self._sock.recv(int(bufsize))

    def makefile(self, mode='r'):
        return self._sock.makefile(mode)

    # ── control ───────────────────────────────────────────────────────────

    def settimeout(self, timeout):
        self._sock.settimeout(timeout)

    def setblocking(self, flag):
        self._sock.setblocking(bool(flag))

    def fileno(self):
        return self._sock.fileno()

    def close(self):
        self._sock.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def __repr__(self):
        return f"<ELSocket fd={self._sock.fileno()}>"


def socket(family=None, type_=None):
    """Create a new TCP socket (AF_INET, SOCK_STREAM by default)."""
    f = family if family is not None else _socket.AF_INET
    t = type_ if type_ is not None else _socket.SOCK_STREAM
    return ELSocket(f, t)


def gethostname():
    return _socket.gethostname()


def gethostbyname(hostname):
    return _socket.gethostbyname(hostname)


def getfqdn(name=''):
    return _socket.getfqdn(name)


# Constants
AF_INET = _socket.AF_INET
AF_INET6 = _socket.AF_INET6
SOCK_STREAM = _socket.SOCK_STREAM
SOCK_DGRAM = _socket.SOCK_DGRAM
SOL_SOCKET = _socket.SOL_SOCKET
SO_REUSEADDR = _socket.SO_REUSEADDR
SO_REUSEPORT = getattr(_socket, 'SO_REUSEPORT', None)
IPPROTO_TCP = _socket.IPPROTO_TCP
TCP_NODELAY = _socket.TCP_NODELAY
