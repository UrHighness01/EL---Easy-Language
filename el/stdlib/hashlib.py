"""hashlib FFI wrapper for EL — SHA256, MD5, SHA1, SHA512 hashing."""
import hashlib as _hashlib


# data=None (the common incremental-hashing use case: hashlib.sha256()
# with no args, then .update(chunk) repeatedly for each chunk of a large
# file, finally .hexdigest()) returns the real Python hash object
# itself, exposing .update()/.hexdigest()/.digest() - unlike the
# data-given case below, which returns the hexdigest string directly
# for backward compatibility with existing callers/tests.
def md5(data=None):
    if data is None:
        return _hashlib.md5()
    if isinstance(data, str):
        data = data.encode()
    return _hashlib.md5(data).hexdigest()


def sha1(data=None):
    if data is None:
        return _hashlib.sha1()
    if isinstance(data, str):
        data = data.encode()
    return _hashlib.sha1(data).hexdigest()


def sha256(data=None):
    if data is None:
        return _hashlib.sha256()
    if isinstance(data, str):
        data = data.encode()
    return _hashlib.sha256(data).hexdigest()


def sha512(data=None):
    if data is None:
        return _hashlib.sha512()
    if isinstance(data, str):
        data = data.encode()
    return _hashlib.sha512(data).hexdigest()


def sha224(data=None):
    if data is None:
        return _hashlib.sha224()
    if isinstance(data, str):
        data = data.encode()
    return _hashlib.sha224(data).hexdigest()


def sha384(data=None):
    if data is None:
        return _hashlib.sha384()
    if isinstance(data, str):
        data = data.encode()
    return _hashlib.sha384(data).hexdigest()


def sha3_256(data=None):
    if data is None:
        return _hashlib.sha3_256()
    if isinstance(data, str):
        data = data.encode()
    return _hashlib.sha3_256(data).hexdigest()


def sha3_224(data=None):
    if data is None:
        return _hashlib.sha3_224()
    if isinstance(data, str):
        data = data.encode()
    return _hashlib.sha3_224(data).hexdigest()


def sha3_384(data=None):
    if data is None:
        return _hashlib.sha3_384()
    if isinstance(data, str):
        data = data.encode()
    return _hashlib.sha3_384(data).hexdigest()


def sha3_512(data=None):
    if data is None:
        return _hashlib.sha3_512()
    if isinstance(data, str):
        data = data.encode()
    return _hashlib.sha3_512(data).hexdigest()


def shake_128(data=None, length=None):
    # SHAKE needs a digest length: with both data and length given, return
    # the hex digest directly; otherwise return the hash object (so the
    # caller can call .hexdigest(n) itself).
    if data is None:
        return _hashlib.shake_128()
    if isinstance(data, str):
        data = data.encode()
    h = _hashlib.shake_128(data)
    if length is not None:
        return h.hexdigest(length)
    return h


def shake_256(data=None, length=None):
    if data is None:
        return _hashlib.shake_256()
    if isinstance(data, str):
        data = data.encode()
    h = _hashlib.shake_256(data)
    if length is not None:
        return h.hexdigest(length)
    return h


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
    # Use `is not None` (not truthiness) so empty data ("" / b"") still
    # hashes and returns its hexdigest, matching the other hashlib
    # wrappers (e.g. sha256("")), instead of falling through and
    # returning the raw hash object.
    if data is not None:
        if isinstance(data, str):
            data = data.encode()
        h.update(data)
        return h.hexdigest()
    return h


def algorithms_available():
    return sorted(_hashlib.algorithms_available)


algorithms_guaranteed = _hashlib.algorithms_guaranteed


def pbkdf2_hmac(hash_name, password, salt, iterations, dklen=None):
    return _hashlib.pbkdf2_hmac(hash_name, password, salt, iterations, dklen)


def scrypt(password, salt, n, r, p, maxmem=0, dklen=64):
    return _hashlib.scrypt(password, salt=salt, n=n, r=r, p=p, maxmem=maxmem, dklen=dklen)


def file_digest(file, digest):
    # hashlib.file_digest was added in Python 3.11
    if hasattr(_hashlib, 'file_digest'):
        return _hashlib.file_digest(file, digest)
    raise AttributeError("hashlib.file_digest requires Python 3.11+")
