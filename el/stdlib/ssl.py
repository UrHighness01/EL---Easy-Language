"""
EL ssl Standard Library Module

Thin FFI wrapper around Python's real ssl module (TLS/SSL support for
sockets), for the common case of wrapping a socket.socket (or EL's own
ELSocket wrapper, unwrapped via its ._sock) in a secure context.
"""

import ssl as _ssl_module

SSLContext = _ssl_module.SSLContext
SSLError = _ssl_module.SSLError
SSLSocket = _ssl_module.SSLSocket
SSLObject = _ssl_module.SSLObject
CertificateError = _ssl_module.CertificateError

PROTOCOL_TLS = _ssl_module.PROTOCOL_TLS
PROTOCOL_TLS_CLIENT = _ssl_module.PROTOCOL_TLS_CLIENT
PROTOCOL_TLS_SERVER = _ssl_module.PROTOCOL_TLS_SERVER

CERT_NONE = _ssl_module.CERT_NONE
CERT_OPTIONAL = _ssl_module.CERT_OPTIONAL
CERT_REQUIRED = _ssl_module.CERT_REQUIRED


def _unwrap_sock(sock):
    """Accept either a raw Python socket or EL's ELSocket wrapper
    (el/stdlib/socket.py), which holds the real socket as ._sock."""
    return getattr(sock, '_sock', sock)


def create_default_context(purpose=_ssl_module.Purpose.SERVER_AUTH):
    return _ssl_module.create_default_context(purpose)


def wrap_socket(sock, **kwargs):
    # Real ssl.wrap_socket was removed in Python 3.12+ (SSLContext.wrap_socket
    # is the replacement); fall back to a default context's wrap_socket so
    # this still works across the whole 3.9-3.13+ range this project targets.
    raw_sock = _unwrap_sock(sock)
    if hasattr(_ssl_module, 'wrap_socket'):
        return _ssl_module.wrap_socket(raw_sock, **kwargs)
    ctx = _ssl_module.SSLContext(_ssl_module.PROTOCOL_TLS_CLIENT)
    ctx.check_hostname = False
    ctx.verify_mode = _ssl_module.CERT_NONE
    return ctx.wrap_socket(raw_sock)


def get_default_verify_paths():
    return _ssl_module.get_default_verify_paths()


__all__ = [
    'SSLContext', 'SSLError', 'SSLSocket', 'SSLObject', 'CertificateError',
    'PROTOCOL_TLS', 'PROTOCOL_TLS_CLIENT', 'PROTOCOL_TLS_SERVER',
    'CERT_NONE', 'CERT_OPTIONAL', 'CERT_REQUIRED',
    'create_default_context', 'wrap_socket', 'get_default_verify_paths',
]
