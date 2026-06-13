"""Tests for socket stdlib module — TCP client/server basics."""
from __future__ import annotations
import socket as _socket
import threading
import time
import pytest
from el.interpreter import Interpreter, RuntimeErrorEL
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


def _free_port():
    """Find a free port on loopback."""
    with _socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


# ── helpers ───────────────────────────────────────────────────────────────────

def test_socket_create():
    env = run("""
import socket
s = socket.socket()
fd = s.fileno()
s.close()
""")
    assert env["fd"] >= 0


def test_gethostname():
    env = run("""
import socket
h = socket.gethostname()
""")
    assert isinstance(env["h"], str) and len(env["h"]) > 0


def test_gethostbyname_localhost():
    env = run("""
import socket
ip = socket.gethostbyname('localhost')
""")
    assert env["ip"] in ("127.0.0.1", "::1", "0.0.0.0")


# ── TCP echo ──────────────────────────────────────────────────────────────────

def _run_echo_server(port, ready_event, stop_event):
    """Simple echo server running in a background thread."""
    srv = _socket.socket()
    srv.setsockopt(_socket.SOL_SOCKET, _socket.SO_REUSEADDR, 1)
    srv.bind(('127.0.0.1', port))
    srv.listen(1)
    srv.settimeout(2)
    ready_event.set()
    try:
        conn, _ = srv.accept()
        data = conn.recv(4096)
        conn.sendall(data)
        conn.close()
    except Exception:
        pass
    finally:
        srv.close()
    stop_event.set()


def test_tcp_client_connect_send_recv():
    port = _free_port()
    ready = threading.Event()
    done = threading.Event()
    t = threading.Thread(target=_run_echo_server, args=(port, ready, done), daemon=True)
    t.start()
    ready.wait(timeout=2)

    env = run(f"""
import socket
s = socket.socket()
s.connect('127.0.0.1', {port})
s.sendall('hello EL')
data = s.recv(1024)
s.close()
""")
    done.wait(timeout=2)
    assert env["data"] == "hello EL"


def test_tcp_server_accept_client():
    """EL code runs the server; Python client connects."""
    port = _free_port()
    result_holder = {}

    def el_server():
        env = run(f"""
import socket
srv = socket.socket()
srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
srv.bind('127.0.0.1', {port})
srv.listen(1)
srv.settimeout(3)
conn_and_addr = srv.accept()
conn = conn_and_addr[0]
data = conn.recv(1024)
conn.sendall(data)
conn.close()
srv.close()
received = data
""")
        result_holder['received'] = env.get('received')

    t = threading.Thread(target=el_server, daemon=True)
    t.start()
    time.sleep(0.2)  # let server start

    with _socket.socket() as cli:
        cli.connect(('127.0.0.1', port))
        cli.sendall(b'ping')
        resp = cli.recv(1024)

    t.join(timeout=3)
    assert resp == b'ping'
    assert result_holder.get('received') == 'ping'


def test_socket_settimeout():
    port = _free_port()
    # Connect to nothing — should raise after timeout
    with pytest.raises(Exception):
        run(f"""
import socket
s = socket.socket()
s.settimeout(0.1)
s.connect('127.0.0.1', {port})
s.close()
""")


def test_socket_constants_available():
    env = run("""
import socket
af = socket.AF_INET
st = socket.SOCK_STREAM
sol = socket.SOL_SOCKET
reuseaddr = socket.SO_REUSEADDR
""")
    assert env["af"] == _socket.AF_INET
    assert env["st"] == _socket.SOCK_STREAM
    assert env["sol"] == _socket.SOL_SOCKET
    assert env["reuseaddr"] == _socket.SO_REUSEADDR


def test_socket_close_and_reuse():
    port = _free_port()
    env = run(f"""
import socket
s = socket.socket()
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind('127.0.0.1', {port})
s.close()
ok = true
""")
    assert env["ok"] is True
