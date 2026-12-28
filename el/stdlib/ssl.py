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


def wrap_socket(sock, keyfile=None, certfile=None, server_side=False,
                cert_reqs=CERT_NONE, ssl_version=None, ca_certs=None,
                do_handshake_on_connect=True, suppress_ragged_eofs=True,
                ciphers=None, server_hostname=None, **kwargs):
    # Real ssl.wrap_socket was removed in Python 3.12+ (SSLContext.wrap_socket
    # is the replacement). Build the context directly on every Python version
    # so the legacy wrap_socket() options (cert_reqs/ca_certs/certfile/
    # ciphers/do_handshake_on_connect/...) are actually honored - previously
    # the 3.12+ fallback silently ignored every keyword argument and always
    # produced an unverified CERT_NONE context.
    raw_sock = _unwrap_sock(sock)
    if ssl_version is None:
        ssl_version = (PROTOCOL_TLS_SERVER if server_side
                       else PROTOCOL_TLS_CLIENT)
    ctx = _ssl_module.SSLContext(ssl_version)
    # Legacy wrap_socket() never verified hostnames; clear the client-context
    # default before assigning verify_mode (order matters: check_hostname
    # must be False to allow CERT_NONE).
    ctx.check_hostname = False
    ctx.verify_mode = cert_reqs
    if ca_certs is not None:
        ctx.load_verify_locations(cafile=ca_certs)
    if certfile is not None or keyfile is not None:
        ctx.load_cert_chain(certfile=certfile, keyfile=keyfile)
    if ciphers is not None:
        ctx.set_ciphers(ciphers)
    wrap_kwargs = {
        'do_handshake_on_connect': do_handshake_on_connect,
        'suppress_ragged_eofs': suppress_ragged_eofs,
    }
    if server_hostname is not None:
        wrap_kwargs['server_hostname'] = server_hostname
    if server_side:
        wrap_kwargs['server_side'] = True
    wrap_kwargs.update(kwargs)
    return ctx.wrap_socket(raw_sock, **wrap_kwargs)


def get_default_verify_paths():
    return _ssl_module.get_default_verify_paths()


__all__ = [
    'SSLContext', 'SSLError', 'SSLSocket', 'SSLObject', 'CertificateError',
    'PROTOCOL_TLS', 'PROTOCOL_TLS_CLIENT', 'PROTOCOL_TLS_SERVER',
    'CERT_NONE', 'CERT_OPTIONAL', 'CERT_REQUIRED',
    'create_default_context', 'wrap_socket', 'get_default_verify_paths',
]
