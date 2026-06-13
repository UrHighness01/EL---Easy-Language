"""hashlib FFI wrapper for EL — SHA256, MD5, SHA1, SHA512 hashing."""
import hashlib as _hashlib


def md5(data):
    if isinstance(data, str):
        data = data.encode()
    return _hashlib.md5(data).hexdigest()


def sha1(data):
    if isinstance(data, str):
        data = data.encode()
    return _hashlib.sha1(data).hexdigest()


def sha256(data):
    if isinstance(data, str):
        data = data.encode()
    return _hashlib.sha256(data).hexdigest()


def sha512(data):
    if isinstance(data, str):
        data = data.encode()
    return _hashlib.sha512(data).hexdigest()


def sha3_256(data):
    if isinstance(data, str):
        data = data.encode()
    return _hashlib.sha3_256(data).hexdigest()


def blake2b(data, digest_size=64):
    if isinstance(data, str):
        data = data.encode()
    return _hashlib.blake2b(data, digest_size=digest_size).hexdigest()


def blake2s(data, digest_size=32):
    if isinstance(data, str):
        data = data.encode()
    return _hashlib.blake2s(data, digest_size=digest_size).hexdigest()


def new(name, data=None):
    """Create a hash object by algorithm name. Returns hexdigest string."""
    h = _hashlib.new(name)
    if data:
        if isinstance(data, str):
            data = data.encode()
        h.update(data)
        return h.hexdigest()
    return h


def algorithms_available():
    return sorted(_hashlib.algorithms_available)
