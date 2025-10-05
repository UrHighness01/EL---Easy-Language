from __future__ import annotations

"""
Simple on-disk caches for EL:

- AST cache: speeds up repeated imports across interpreter instances by avoiding
    lexing/parsing when the source hasn't changed.

- Bytecode cache: speeds up repeated CLI runs with the VM engine by avoiding
    recompiling EL source to IR/bytecode when the source hasn't changed.

Cache layout (next to source):
    <dir>/__elcache__/<basename>.<pyver>.<elver>.elc      # AST cache
    <dir>/__elcache__/<basename>.<pyver>.<elver>.elbc     # Bytecode cache

File format (both kinds):
    First line: JSON header with keys: {"el_version","py_version","src_mtime_ns","src_size"}
    Remaining bytes: pickle payload of the object (AST program or IR Chunk)

Security note: These caches only load when the metadata matches the current
runtime and source file (mtime and size). They should be considered trusted
only for local development; they are not sandboxes.
"""

from pathlib import Path
import json
import os
import pickle
import sys
from typing import Any, Optional, Tuple
import sys as _sys


def _cache_debug_enabled() -> bool:
    v = (os.getenv('EL_CACHE_DEBUG') or '').strip().lower()
    return v in ('1', 'true', 'yes', 'on')


def _cache_debug(msg: str) -> None:
    if _cache_debug_enabled():
        try:
            print(f"EL cache: {msg}", file=_sys.stderr)
        except Exception:
            pass


def _pyver_tag() -> str:
    return f"py{sys.version_info.major}{sys.version_info.minor}"


def _cache_dir_for(src: Path) -> Path:
    return src.parent / "__elcache__"


def cache_path_for(src: Path, el_version: str) -> Path:
    base = src.stem  # module name or __init__
    pyver = _pyver_tag()
    # include el_version to avoid cross-version reuse
    return _cache_dir_for(src) / f"{base}.{pyver}.{el_version}.elc"


def cache_bc_path_for(src: Path, el_version: str) -> Path:
    """Path for bytecode cache of a source file when running with the VM.

    Uses a different extension (.elbc) to distinguish from AST caches.
    """
    base = src.stem
    pyver = _pyver_tag()
    return _cache_dir_for(src) / f"{base}.{pyver}.{el_version}.elbc"


def _read_header_and_payload(p: Path) -> Tuple[Optional[dict], Optional[bytes]]:
    try:
        raw = p.read_bytes()
        # split at first newline
        i = raw.find(b"\n")
        if i <= 0:
            return None, None
        header = json.loads(raw[:i].decode("utf-8"))
        payload = raw[i + 1 :]
        return header, payload
    except Exception:
        return None, None


def load_ast_from_cache(src: Path, el_version: str) -> Any | None:
    p = cache_path_for(src, el_version)
    if not p.exists():
        _cache_debug(f"AST miss {p} (no file)")
        return None
    hdr, payload = _read_header_and_payload(p)
    try:
        st = src.stat()
        if not hdr or payload is None:
            _cache_debug(f"AST miss {p} (invalid header/payload)")
            return None
        if hdr.get("el_version") != el_version:
            _cache_debug(f"AST miss {p} (el_version mismatch: {hdr.get('el_version')} != {el_version})")
            return None
        if hdr.get("py_version") != _pyver_tag():
            _cache_debug(f"AST miss {p} (py_version mismatch: {hdr.get('py_version')} != {_pyver_tag()})")
            return None
        if int(hdr.get("src_mtime_ns", -1)) != int(getattr(st, "st_mtime_ns", int(st.st_mtime * 1e9))):
            _cache_debug(f"AST miss {p} (mtime mismatch)")
            return None
        if int(hdr.get("src_size", -1)) != int(st.st_size):
            _cache_debug(f"AST miss {p} (size mismatch)")
            return None
        obj = pickle.loads(payload)
        _cache_debug(f"AST hit {p}")
        return obj
    except Exception:
        _cache_debug(f"AST miss {p} (exception during load)")
        return None


def write_ast_cache(src: Path, el_version: str, ast_obj: Any) -> None:
    try:
        st = src.stat()
        payload = pickle.dumps(ast_obj, protocol=pickle.HIGHEST_PROTOCOL)
        hdr = {
            "el_version": el_version,
            "py_version": _pyver_tag(),
            "src_mtime_ns": int(getattr(st, "st_mtime_ns", int(st.st_mtime * 1e9))),
            "src_size": int(st.st_size),
        }
        data = json.dumps(hdr, ensure_ascii=False).encode("utf-8") + b"\n" + payload
        d = _cache_dir_for(src)
        d.mkdir(parents=True, exist_ok=True)
        p = cache_path_for(src, el_version)
        p.write_bytes(data)
        _cache_debug(f"AST write {p}")
    except Exception:
        # Best effort; ignore cache write failures
        pass


def load_chunk_from_cache(src: Path, el_version: str) -> Any | None:
    """Load a compiled IR Chunk from cache for the given source path.

    Returns None when not available or invalid. On success returns the
    unpickled Chunk instance.
    """
    p = cache_bc_path_for(src, el_version)
    if not p.exists():
        _cache_debug(f"BC miss {p} (no file)")
        return None
    hdr, payload = _read_header_and_payload(p)
    try:
        st = src.stat()
        if not hdr or payload is None:
            _cache_debug(f"BC miss {p} (invalid header/payload)")
            return None
        if hdr.get("el_version") != el_version:
            _cache_debug(f"BC miss {p} (el_version mismatch: {hdr.get('el_version')} != {el_version})")
            return None
        if hdr.get("py_version") != _pyver_tag():
            _cache_debug(f"BC miss {p} (py_version mismatch: {hdr.get('py_version')} != {_pyver_tag()})")
            return None
        if int(hdr.get("src_mtime_ns", -1)) != int(getattr(st, "st_mtime_ns", int(st.st_mtime * 1e9))):
            _cache_debug(f"BC miss {p} (mtime mismatch)")
            return None
        if int(hdr.get("src_size", -1)) != int(st.st_size):
            _cache_debug(f"BC miss {p} (size mismatch)")
            return None
        obj = pickle.loads(payload)
        _cache_debug(f"BC hit {p}")
        return obj
    except Exception:
        _cache_debug(f"BC miss {p} (exception during load)")
        return None


def write_chunk_cache(src: Path, el_version: str, chunk_obj: Any) -> None:
    """Write a compiled IR Chunk cache next to the source file.

    Best-effort: silently ignores I/O errors.
    """
    try:
        st = src.stat()
        payload = pickle.dumps(chunk_obj, protocol=pickle.HIGHEST_PROTOCOL)
        hdr = {
            "el_version": el_version,
            "py_version": _pyver_tag(),
            "src_mtime_ns": int(getattr(st, "st_mtime_ns", int(st.st_mtime * 1e9))),
            "src_size": int(st.st_size),
        }
        data = json.dumps(hdr, ensure_ascii=False).encode("utf-8") + b"\n" + payload
        d = _cache_dir_for(src)
        d.mkdir(parents=True, exist_ok=True)
        p = cache_bc_path_for(src, el_version)
        p.write_bytes(data)
        _cache_debug(f"BC write {p}")
    except Exception:
        pass
