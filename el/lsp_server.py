from __future__ import annotations

"""
Experimental Language Server (Phase 0)

Features:
- JSON-RPC 2.0 over stdio with LSP framing (Content-Length headers)
- initialize/initialized, shutdown/exit
- textDocument/didOpen, didChange (Full sync), didSave
- Publishes linter diagnostics via textDocument/publishDiagnostics

No external dependencies. Intended for editor clients or test harnesses that
can launch a stdio LSP server. Diagnostics mirror the CLI linter behavior.
"""

import json
import os
import sys
import gzip
import sqlite3
import hashlib
import tempfile
from pathlib import Path
from typing import Any, Dict, IO, List, Optional, Tuple, Set
from urllib.parse import urlparse, unquote


# ------------- Utilities -------------

def _debug(msg: str) -> None:
    if os.getenv("EL_LSP_DEBUG"):
        try:
            sys.stderr.write(f"[el-lsp] {msg}\n")
            sys.stderr.flush()
        except Exception:
            pass


def _read_headers(stdin_buf: IO[bytes]) -> Dict[str, str]:
    headers: Dict[str, str] = {}
    line_parts: List[bytes] = []
    while True:
        line = stdin_buf.readline()
        if not line:
            # EOF
            return {}
        # LSP allows \r\n; strip both
        s = line.decode("ascii", errors="ignore").strip()
        if s == "":
            break
        if ":" in s:
            k, v = s.split(":", 1)
            headers[k.strip().lower()] = v.strip()
        else:
            # Unexpected header format; ignore
            pass
        line_parts.append(line)
    return headers


def _read_message(stdin_buf: IO[bytes]) -> Optional[Dict[str, Any]]:
    headers = _read_headers(stdin_buf)
    if not headers:
        return None
    try:
        length = int(headers.get("content-length", "0"))
    except Exception:
        length = 0
    if length <= 0:
        return None
    body = stdin_buf.read(length)
    if not body:
        return None
    try:
        return json.loads(body.decode("utf-8"))
    except Exception:
        return None


def _write_message(stdout_buf: IO[bytes], payload: Dict[str, Any]) -> None:
    data = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    header = f"Content-Length: {len(data)}\r\n\r\n".encode("ascii")
    stdout_buf.write(header)
    stdout_buf.write(data)
    stdout_buf.flush()


def _uri_to_path(uri: str) -> str:
    # Basic file URI parsing; handles Windows drive letters
    try:
        p = urlparse(uri)
        if p.scheme != "file":
            return uri
        path = unquote(p.path)
        # On Windows, leading /C: turns into C:
        if os.name == "nt":
            if path.startswith("/") and len(path) >= 3 and path[2] == ":":
                path = path[1:]
            return path.replace("/", "\\")
        return path
    except Exception:
        return uri


def _path_to_uri(path: str) -> str:
    try:
        p = os.path.abspath(path)
        if os.name == "nt":
            p = p.replace("\\", "/")
            if not p.startswith("/"):
                p = "/" + p
            return "file://" + p
        else:
            return "file://" + p
    except Exception:
        return path


def _make_lsp_range(text: str, line1: int) -> Dict[str, Dict[str, int]]:
    # Convert 1-based line to 0-based LSP range spanning the full line
    lz = max(0, int(line1) - 1)
    try:
        lines = text.splitlines()
        if 0 <= lz < len(lines):
            end_ch = len(lines[lz])
        else:
            end_ch = 0
    except Exception:
        end_ch = 0
    return {"start": {"line": lz, "character": 0}, "end": {"line": lz, "character": end_ch}}

def _make_lsp_range_cols(line0: int, col_start0: int, col_end0: int) -> Dict[str, Dict[str, int]]:
    # Build a precise LSP range using 0-based line and character offsets
    ls = max(0, int(line0))
    cs = max(0, int(col_start0))
    ce = max(cs, int(col_end0))
    return {"start": {"line": ls, "character": cs}, "end": {"line": ls, "character": ce}}


def _severity(level: str) -> int:
    # LSP: 1=Error, 2=Warning, 3=Information, 4=Hint
    if str(level).lower() == "error":
        return 1
    return 2


# ------------- Server State -------------

class Server:
    def __init__(self) -> None:
        # Use binary stdio buffers; annotate as IO[bytes] for type checkers
        self.stdin: IO[bytes] = sys.stdin.buffer
        self.stdout: IO[bytes] = sys.stdout.buffer
        self.shutdown_requested = False
        self.docs: Dict[str, str] = {}  # uri -> text
        # Optional linter rules config from client settings
        self.rules: Optional[Dict[str, bool]] = None
        # Simple per-document symbol caches built on demand
        # uri -> {"functions": {name: line}, "classes": {name: line}, "methods": [(class, name, line)], "imports": {name: line}}
        self._symcache: Dict[str, Dict[str, Any]] = {}
        # Workspace roots (file system paths) captured during initialize
        self._workspace_roots = []  # type: List[str]
        # Cache for module name -> resolved file path
        self._module_uri_cache = {}  # type: Dict[str, str]
        # External file symbol cache: path -> (index, text)
        self._file_symcache = {}  # type: Dict[str, Tuple[Dict[str, Any], str]]
        # Workspace symbol indexing state
        self._ws_indexed_paths: Set[str] = set()
        try:
            self._ws_symbol_max = int(os.getenv("EL_LSP_WS_SYMBOL_MAX", "200"))
        except Exception:
            self._ws_symbol_max = 200
        # Toggle for workspace root scanning in workspace/symbol
        try:
            self._enable_ws_scan = bool(int(os.getenv("EL_LSP_WS_SYMBOL_SCAN", "1")))
        except Exception:
            self._enable_ws_scan = True

        # Background workspace index: path -> {symbols, mtime}
        self._workspace_index: Dict[str, Dict[str, Any]] = {}
        self._workspace_index_ready = False
        self._indexing_in_progress = False
        # File modification times for invalidation
        self._file_mtimes: Dict[str, float] = {}
        # SQLite cache backend (optional, enabled with EL_LSP_SQLITE_CACHE=1)
        self._use_sqlite_cache = os.getenv("EL_LSP_SQLITE_CACHE", "0") == "1"
        self._sqlite_conn: Optional[sqlite3.Connection] = None

    def _load_server_version(self) -> str:
        try:
            from . import __version__ as _v  # type: ignore
            return str(_v)
        except Exception:
            return os.getenv("EL_VERSION", "0.0.0")

    def _update_config(self, params: Dict[str, Any]) -> None:
        # Accept rules from common shapes: {settings:{rules:{...}}} or {rules:{...}}
        rules: Optional[Dict[str, bool]] = None
        try:
            if isinstance(params, dict):
                settings = params.get("settings")
                if isinstance(settings, dict):
                    r = settings.get("rules")
                    if isinstance(r, dict):
                        # coerce values to bool
                        rules = {str(k): bool(v) for k, v in r.items()}
                    # Workspace symbol cap and scan toggle
                    wmax = settings.get("workspaceSymbolMax")
                    if isinstance(wmax, (int, float)):
                        try:
                            self._ws_symbol_max = max(0, int(wmax))
                        except Exception:
                            pass
                    scan = settings.get("enableWorkspaceScan")
                    if isinstance(scan, bool):
                        self._enable_ws_scan = scan
                if rules is None:
                    r2 = params.get("rules")
                    if isinstance(r2, dict):
                        rules = {str(k): bool(v) for k, v in r2.items()}
                # Also allow top-level overrides for convenience
                wmax2 = params.get("workspaceSymbolMax")
                if isinstance(wmax2, (int, float)):
                    try:
                        self._ws_symbol_max = max(0, int(wmax2))
                    except Exception:
                        pass
                scan2 = params.get("enableWorkspaceScan")
                if isinstance(scan2, bool):
                    self._enable_ws_scan = scan2
        except Exception:
            rules = None
        self.rules = rules

    # --- Protocol helpers ---
    def respond(self, req_id: Any, result: Any) -> None:
        _write_message(self.stdout, {"jsonrpc": "2.0", "id": req_id, "result": result})

    def respond_error(self, req_id: Any, code: int, message: str) -> None:
        _write_message(self.stdout, {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}})

    def notify(self, method: str, params: Any) -> None:
        _write_message(self.stdout, {"jsonrpc": "2.0", "method": method, "params": params})

    # --- Diagnostics ---
    def lint_and_publish(self, uri: str) -> None:
        text = self.docs.get(uri, "")
        # Run linter
        diags_lsp: List[Dict[str, Any]] = []
        try:
            from .linter import lint_source
            filename = _uri_to_path(uri)
            diags = lint_source(text, filename, rules=self.rules)
            for d in diags:
                rng = _make_lsp_range(text, getattr(d, "line", 1) or 1)
                diags_lsp.append({
                    "range": rng,
                    "severity": _severity(getattr(d, "level", "warning")),
                    "code": getattr(d, "code", None),
                    "source": "el-lsp",
                    "message": getattr(d, "message", ""),
                })
        except Exception as e:
            _debug(f"lint error: {e}")
            diags_lsp = []
        self.notify("textDocument/publishDiagnostics", {"uri": uri, "diagnostics": diags_lsp})

    # --- Symbols and navigation ---
    def _index_symbols(self, uri: str) -> Dict[str, Any]:
        """Build a basic symbol index for definitions within a single document.

        Captures functions, classes, methods, and imported names with line numbers (1-based).
        """
        cached = self._symcache.get(uri)
        if cached is not None:
            return cached
        text = self.docs.get(uri, "")
        out: Dict[str, Any] = {"functions": {}, "classes": {}, "methods": [], "imports": {}, "import_bindings": {}, "fn_params": {}, "method_params": {}}
        try:
            from .lexer import Lexer
            from .parser import Parser
            from .ast_nodes import Block, FuncDef, ClassDef, ImportStmt, FromImportStmt
            toks = Lexer(text).lex()
            prog: Block = Parser(toks).parse()
            # Walk module-level statements
            for s in getattr(prog, "statements", []) or []:
                try:
                    # Functions
                    if isinstance(s, FuncDef):
                        out["functions"][s.name] = int(getattr(s, "line", 1) or 1)
                        try:
                            out["fn_params"][s.name] = {
                                "params": list(getattr(s, "params", []) or []),
                                "vararg": getattr(s, "vararg", None),
                                "kwvar": getattr(s, "kwvar", None),
                            }
                        except Exception:
                            pass
                    # Classes and their methods
                    elif isinstance(s, ClassDef):
                        out["classes"][s.name] = int(getattr(s, "line", 1) or 1)
                        # Walk class body for methods
                        for m in getattr(s.body, "statements", []) or []:
                            from .ast_nodes import FuncDef as _FD
                            if isinstance(m, _FD):
                                out["methods"].append((s.name, m.name, int(getattr(m, "line", 1) or 1)))
                                try:
                                    out["method_params"][(s.name, m.name)] = {
                                        "params": list(getattr(m, "params", []) or []),
                                        "vararg": getattr(m, "vararg", None),
                                        "kwvar": getattr(m, "kwvar", None),
                                    }
                                except Exception:
                                    pass
                    # Imports
                    elif isinstance(s, ImportStmt):
                        out["imports"][s.name] = int(getattr(s, "line", 1) or 1)
                        try:
                            alias = getattr(s, 'alias', None)
                        except Exception:
                            alias = None
                        bind_name = alias or (s.name.split('.')[0] if isinstance(s.name, str) else str(s.name))
                        out["import_bindings"][bind_name] = {"module": s.name, "orig": "", "rel": 0}
                    elif isinstance(s, FromImportStmt):
                        rel = int(getattr(s, "relative_level", 0) or 0)
                        for (orig, alias) in getattr(s, "names", []) or []:
                            bind = alias or orig
                            out["imports"][bind] = int(getattr(s, "line", 1) or 1)
                            out["import_bindings"][bind] = {"module": getattr(s, "module", ""), "orig": orig, "rel": rel}
                except Exception:
                    continue
        except Exception as e:
            _debug(f"symbol index error: {e}")
        self._symcache[uri] = out
        return out

    def _clear_symbols(self, uri: str) -> None:
        self._symcache.pop(uri, None)

    def _token_at(self, uri: str, line0: int, ch0: int) -> Optional[Tuple[str, int, int]]:
        """Return (lexeme, line0, start_char0) for IDENT at position, else None.

        Uses a simple token scan; columns are converted to 0-based for comparison.
        """
        try:
            from .lexer import Lexer
            from .tokens import TokenType
            text = self.docs.get(uri, "")
            toks = Lexer(text).lex()
            for t in toks:
                if t.type.name == "EOF":
                    break
                if t.type != TokenType.IDENT:
                    continue
                if (t.line - 1) != line0:
                    continue
                start0 = max(0, int(t.column) - 1)
                end0 = start0 + len(t.lexeme)
                if start0 <= ch0 < end0:
                    return (t.lexeme, line0, start0)
            # Special-case attribute: DOT IDENT — treat IDENT even if cursor on IDENT after dot
            # Already handled by regular IDENT above. If cursor on dot, not resolved.
        except Exception as e:
            _debug(f"token_at error: {e}")
        return None

    def _attribute_at(self, uri: str, line0: int, ch0: int) -> Optional[Tuple[str, str]]:
        """Return (base, attr) if cursor is on an attribute like BASE.DEST at given position.

        Detect the simple pattern IDENT '.' IDENT on the same line and check if ch0 is within
        the second IDENT's span. Returns None if not matched.
        """
        try:
            from .lexer import Lexer
            from .tokens import TokenType
            text = self.docs.get(uri, "")
            toks = Lexer(text).lex()
            # Gather tokens for the target line
            line_toks = [t for t in toks if (getattr(t, 'line', -1) - 1) == line0]
            for i in range(len(line_toks) - 2):
                a, dot, b = line_toks[i], line_toks[i+1], line_toks[i+2]
                if getattr(a, 'type', None) != TokenType.IDENT:
                    continue
                if getattr(dot, 'type', None) != TokenType.DOT:
                    continue
                if getattr(b, 'type', None) != TokenType.IDENT:
                    continue
                # Compute 0-based columns
                try:
                    b_start0 = max(0, int(getattr(b, 'column', 1)) - 1)
                    b_end0 = b_start0 + len(getattr(b, 'lexeme', ''))
                except Exception:
                    b_start0, b_end0 = 0, 0
                if b_start0 <= ch0 < b_end0:
                    return (str(getattr(a, 'lexeme', '')), str(getattr(b, 'lexeme', '')))
        except Exception as e:
            _debug(f"attribute_at error: {e}")
        return None

    def _attribute_chain_at(self, uri: str, line0: int, ch0: int) -> Optional[List[str]]:
        """Return the full IDENT.DOT.IDENT chain under cursor as a list of idents.

        Example: for "m.sub.Foo" with cursor on "Foo", returns ["m", "sub", "Foo"].
        """
        try:
            from .lexer import Lexer
            from .tokens import TokenType
            text = self.docs.get(uri, "")
            toks = [t for t in Lexer(text).lex() if (getattr(t, 'line', -1) - 1) == line0]
            # Build a list of (type, lexeme, start0, end0)
            entries: List[Tuple[str, str, int, int]] = []
            for t in toks:
                tt = getattr(t, 'type', None)
                if tt not in (TokenType.IDENT, TokenType.DOT):
                    continue
                s0 = max(0, int(getattr(t, 'column', 1)) - 1)
                lex = str(getattr(t, 'lexeme', ''))
                entries.append((tt.name, lex, s0, s0 + len(lex)))
            # Find the IDENT containing ch0
            idx_ident = -1
            for i, (tn, lx, s0, e0) in enumerate(entries):
                if tn == 'IDENT' and s0 <= ch0 < e0:
                    idx_ident = i
                    break
            if idx_ident < 0:
                return None
            # Expand left to find start of chain
            start = idx_ident
            i = idx_ident - 1
            while i >= 1:
                if entries[i][0] == 'DOT' and entries[i-1][0] == 'IDENT':
                    start = i - 1
                    i -= 2
                else:
                    break
            # Expand right to find end of chain
            end = idx_ident
            j = idx_ident + 1
            while j + 1 < len(entries):
                if entries[j][0] == 'DOT' and entries[j+1][0] == 'IDENT':
                    end = j + 1
                    j += 2
                else:
                    break
            # Collect idents from start..end
            parts: List[str] = []
            k = start
            while k <= end:
                if entries[k][0] == 'IDENT':
                    parts.append(entries[k][1])
                k += 1
            return parts if len(parts) >= 2 else None
        except Exception as e:
            _debug(f"attribute_chain_at error: {e}")
            return None

    # --- External resolution helpers ---
    def _resolve_module_file(self, module: str, current_dir: str, rel: int) -> Optional[str]:
        try:
            # Cache by (rel, current_dir, module) tuple to avoid redundant filesystem checks
            key = f"{rel}|{current_dir}|{module}"
            cached = self._module_uri_cache.get(key)
            if isinstance(cached, str) and cached and os.path.isfile(cached):
                return cached
            parts = [p for p in module.split('.') if p] if isinstance(module, str) else []
            # Build candidate base directories
            bases: List[str] = []
            if isinstance(current_dir, str) and current_dir:
                if rel and rel > 0:
                    base = os.path.abspath(current_dir)
                    for _ in range(rel):
                        base = os.path.dirname(base)
                    bases.append(base)
                else:
                    bases.append(os.path.abspath(current_dir))
            bases.extend(self._workspace_roots or [])
            # EL_PATH env var
            elp = os.getenv('EL_PATH')
            if elp:
                for p in elp.split(os.pathsep):
                    if p:
                        bases.append(os.path.abspath(p))
            # Dedup
            seen = set()
            bases = [b for b in bases if not (b in seen or seen.add(b))]
            for base in bases:
                try:
                    if parts:
                        pkg_path = os.path.join(base, *parts)
                        file_cand = pkg_path + '.el'
                        if os.path.isfile(file_cand):
                            self._module_uri_cache[key] = file_cand
                            return file_cand
                        init_cand = os.path.join(pkg_path, '__init__.el')
                        if os.path.isfile(init_cand):
                            self._module_uri_cache[key] = init_cand
                            return init_cand
                    else:
                        # from . import X -> module ""; target is package __init__.el
                        init_cand2 = os.path.join(base, '__init__.el')
                        if os.path.isfile(init_cand2):
                            self._module_uri_cache[key] = init_cand2
                            return init_cand2
                except Exception:
                    continue
        except Exception:
            return None
        return None

    def _index_symbols_for_file(self, path: str) -> Tuple[Dict[str, Any], str]:
        try:
            cached = self._file_symcache.get(path)
            if cached is not None:
                return cached
            with open(path, 'r', encoding='utf-8') as f:
                text = f.read()
            # Parse and build the same kind of symbol table
            out: Dict[str, Any] = {
                "functions": {},
                "classes": {},
                "methods": [],
                "imports": {},
                "import_bindings": {},
                "fn_params": {},
                "method_params": {},
                "call_sites": []  # Track function calls for call hierarchy
            }
            try:
                from .lexer import Lexer
                from .parser import Parser
                from .ast_nodes import Block, FuncDef, ClassDef, ImportStmt, FromImportStmt
                toks = Lexer(text).lex()
                prog: Any = Parser(toks).parse()

                # First pass: collect function and class definitions
                for s in getattr(prog, "statements", []) or []:
                    try:
                        if isinstance(s, FuncDef):
                            out["functions"][s.name] = int(getattr(s, "line", 1) or 1)
                            try:
                                out["fn_params"][s.name] = {
                                    "params": list(getattr(s, "params", []) or []),
                                    "vararg": getattr(s, "vararg", None),
                                    "kwvar": getattr(s, "kwvar", None),
                                }
                            except Exception:
                                pass

                            # Collect call sites within this function
                            func_body = getattr(s, 'body', None)
                            if func_body:
                                self._collect_call_sites(func_body, out["call_sites"], context_func=s.name)

                        elif isinstance(s, ClassDef):
                            out["classes"][s.name] = int(getattr(s, "line", 1) or 1)
                            for m in getattr(s.body, "statements", []) or []:
                                from .ast_nodes import FuncDef as _FD
                                if isinstance(m, _FD):
                                    out["methods"].append((s.name, m.name, int(getattr(m, "line", 1) or 1)))
                                    try:
                                        out["method_params"][(s.name, m.name)] = {
                                            "params": list(getattr(m, "params", []) or []),
                                            "vararg": getattr(m, "vararg", None),
                                            "kwvar": getattr(m, "kwvar", None),
                                        }
                                    except Exception:
                                        pass

                                    # Collect call sites within this method
                                    method_body = getattr(m, 'body', None)
                                    if method_body:
                                        method_context = f"{s.name}.{m.name}"
                                        self._collect_call_sites(method_body, out["call_sites"], context_func=method_context)

                        elif isinstance(s, ImportStmt):
                            out["imports"][s.name] = int(getattr(s, "line", 1) or 1)
                            try:
                                alias = getattr(s, 'alias', None)
                            except Exception:
                                alias = None
                            bind_name = alias or (s.name.split('.')[0] if isinstance(s.name, str) else str(s.name))
                            out["import_bindings"][bind_name] = {"module": s.name, "orig": "", "rel": 0}
                        elif isinstance(s, FromImportStmt):
                            rel = int(getattr(s, "relative_level", 0) or 0)
                            for (orig, alias) in getattr(s, "names", []) or []:
                                bind = alias or orig
                                out["imports"][bind] = int(getattr(s, "line", 1) or 1)
                                out["import_bindings"][bind] = {"module": getattr(s, "module", ""), "orig": orig, "rel": rel}
                    except Exception:
                        continue

                # Also collect module-level call sites (outside any function)
                for s in getattr(prog, "statements", []) or []:
                    try:
                        # Skip function/class definitions since we already processed their bodies
                        if not isinstance(s, (FuncDef, ClassDef, ImportStmt, FromImportStmt)):
                            self._collect_call_sites(s, out["call_sites"], context_func="<module>")
                    except Exception:
                        continue

            except Exception as e:
                _debug(f"symbol index (file) error: {e}")
            self._file_symcache[path] = (out, text)
            return out, text
        except Exception as e:
            _debug(f"read/index file error: {e}")
            return {"functions": {}, "classes": {}, "methods": [], "imports": {}, "import_bindings": {}, "call_sites": []}, ""

    # --- Background Workspace Indexing ---
    def _should_reindex_file(self, path: str) -> bool:
        """Check if a file needs to be reindexed based on modification time."""
        try:
            if not os.path.isfile(path):
                return False
            current_mtime = os.path.getmtime(path)
            cached_mtime = self._file_mtimes.get(path)
            return cached_mtime is None or current_mtime > cached_mtime
        except Exception:
            return True

    def _index_workspace_file(self, path: str) -> None:
        """Index a single workspace file and store in the workspace index."""
        try:
            if not self._should_reindex_file(path):
                return  # Already indexed and up-to-date

            # Get symbols from file
            symbols, text = self._index_symbols_for_file(path)

            # Store in workspace index with metadata
            self._workspace_index[path] = {
                "symbols": symbols,
                "path": path,
                "uri": _path_to_uri(path),
                "text_length": len(text),
            }

            # Update mtime
            try:
                self._file_mtimes[path] = os.path.getmtime(path)
            except Exception:
                pass

            _debug(f"Indexed workspace file: {path}")
        except Exception as e:
            _debug(f"Error indexing workspace file {path}: {e}")

    def _get_cache_path(self) -> Optional[str]:
        """Get the path for the persistent workspace index cache."""
        try:
            if not self._workspace_roots:
                return None

            # Create a hash of workspace roots for unique cache identification
            roots_str = "|".join(sorted(self._workspace_roots))
            cache_id = hashlib.md5(roots_str.encode('utf-8')).hexdigest()[:16]

            # Use system temp directory for cache
            cache_dir = Path(tempfile.gettempdir()) / "el_lsp_cache"
            cache_dir.mkdir(exist_ok=True)

            # Return SQLite or JSON path based on configuration
            if self._use_sqlite_cache:
                cache_file = cache_dir / f"workspace_index_{cache_id}.db"
            else:
                cache_file = cache_dir / f"workspace_index_{cache_id}.json.gz"
            return str(cache_file)
        except Exception as e:
            _debug(f"Error getting cache path: {e}")
            return None

    def _init_sqlite_cache(self) -> bool:
        """Initialize SQLite database for workspace cache."""
        if not self._use_sqlite_cache:
            return False

        cache_path = self._get_cache_path()
        if not cache_path:
            return False

        try:
            # Connect to SQLite database
            self._sqlite_conn = sqlite3.connect(cache_path, check_same_thread=False)
            cursor = self._sqlite_conn.cursor()

            # Create schema for workspace index
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS cache_metadata (
                    key TEXT PRIMARY KEY,
                    value TEXT
                )
            ''')

            cursor.execute('''
                CREATE TABLE IF NOT EXISTS file_index (
                    uri TEXT PRIMARY KEY,
                    mtime REAL,
                    symbols_json TEXT
                )
            ''')

            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_file_mtime ON file_index(mtime)
            ''')

            # Store version and workspace roots
            cursor.execute('INSERT OR REPLACE INTO cache_metadata (key, value) VALUES (?, ?)',
                         ('version', '2.0'))  # SQLite cache version
            cursor.execute('INSERT OR REPLACE INTO cache_metadata (key, value) VALUES (?, ?)',
                         ('workspace_roots', json.dumps(self._workspace_roots)))

            self._sqlite_conn.commit()
            _debug(f"Initialized SQLite cache at {cache_path}")
            return True
        except Exception as e:
            _debug(f"Error initializing SQLite cache: {e}")
            if self._sqlite_conn:
                self._sqlite_conn.close()
                self._sqlite_conn = None
            return False

    def _save_workspace_index_to_cache(self) -> None:
        """Save the workspace index to disk for faster future startups."""
        if self._use_sqlite_cache:
            self._save_sqlite_cache()
        else:
            self._save_json_cache()

    def _save_json_cache(self) -> None:
        """Save workspace index to compressed JSON file."""
        cache_path = self._get_cache_path()
        if not cache_path:
            return

        try:
            cache_data = {
                "version": "1.1",  # Bumped version for gzip format
                "workspace_roots": self._workspace_roots,
                "index": self._workspace_index,
                "mtimes": self._file_mtimes
            }

            # Write compressed JSON using gzip
            with gzip.open(cache_path, 'wt', encoding='utf-8', compresslevel=6) as f:
                json.dump(cache_data, f, separators=(',', ':'))

            _debug(f"Saved compressed workspace index cache to {cache_path}")
        except Exception as e:
            _debug(f"Error saving workspace index cache: {e}")

    def _save_sqlite_cache(self) -> None:
        """Save workspace index to SQLite database."""
        if not self._sqlite_conn:
            if not self._init_sqlite_cache():
                return

        # Type assertion for Pylance - _init_sqlite_cache guarantees connection is set
        if not self._sqlite_conn:
            return

        try:
            cursor = self._sqlite_conn.cursor()

            # Clear existing file index
            cursor.execute('DELETE FROM file_index')

            # Insert all files and their symbols
            for uri, symbols in self._workspace_index.items():
                mtime = self._file_mtimes.get(uri, 0.0)
                symbols_json = json.dumps(symbols, separators=(',', ':'))
                cursor.execute(
                    'INSERT INTO file_index (uri, mtime, symbols_json) VALUES (?, ?, ?)',
                    (uri, mtime, symbols_json)
                )

            self._sqlite_conn.commit()
            _debug(f"Saved {len(self._workspace_index)} files to SQLite cache")
        except Exception as e:
            _debug(f"Error saving SQLite cache: {e}")

    def _load_workspace_index_from_cache(self) -> bool:
        """Load the workspace index from disk cache if available and valid."""
        if self._use_sqlite_cache:
            return self._load_sqlite_cache()
        else:
            return self._load_json_cache()

    def _load_json_cache(self) -> bool:
        """Load workspace index from compressed JSON file."""
        cache_path = self._get_cache_path()
        if not cache_path:
            return False

        # Try compressed format first (.json.gz)
        if not os.path.exists(cache_path):
            # Try legacy uncompressed format (.json) for backward compatibility
            legacy_path = cache_path.replace('.json.gz', '.json')
            if os.path.exists(legacy_path):
                _debug(f"Found legacy uncompressed cache at {legacy_path}")
                return self._load_legacy_cache(legacy_path)
            return False

        try:
            # Read compressed JSON using gzip
            with gzip.open(cache_path, 'rt', encoding='utf-8') as f:
                cache_data = json.load(f)

            # Verify cache version (accept both 1.0 uncompressed and 1.1 compressed)
            version = cache_data.get("version")
            if version not in ("1.0", "1.1"):
                _debug(f"Cache version {version} not supported, ignoring cache")
                return False

            cached_roots = cache_data.get("workspace_roots", [])
            if sorted(cached_roots) != sorted(self._workspace_roots):
                _debug("Workspace roots changed, ignoring cache")
                return False

            # Load index and mtimes
            self._workspace_index = cache_data.get("index", {})
            self._file_mtimes = cache_data.get("mtimes", {})

            # Validate cached files still exist and haven't changed
            files_to_remove = []
            for path, entry in self._workspace_index.items():
                if not os.path.exists(path):
                    files_to_remove.append(path)
                    continue

                # Check if file was modified since cache
                try:
                    current_mtime = os.path.getmtime(path)
                    cached_mtime = self._file_mtimes.get(path, 0)
                    if current_mtime > cached_mtime:
                        # File changed, re-index it
                        self._index_workspace_file(path)
                except Exception:
                    files_to_remove.append(path)

            # Remove files that no longer exist
            for path in files_to_remove:
                self._workspace_index.pop(path, None)
                self._file_mtimes.pop(path, None)

            file_count = len(self._workspace_index)
            removed_count = len(files_to_remove)
            _debug(f"Loaded workspace index from cache: {file_count} files ({removed_count} removed)")

            self._workspace_index_ready = True
            return True
        except Exception as e:
            _debug(f"Error loading workspace index cache: {e}")
            return False

    def _load_sqlite_cache(self) -> bool:
        """Load workspace index from SQLite database."""
        cache_path = self._get_cache_path()
        if not cache_path or not os.path.exists(cache_path):
            return False

        try:
            # Connect to SQLite database
            self._sqlite_conn = sqlite3.connect(cache_path, check_same_thread=False)
            cursor = self._sqlite_conn.cursor()

            # Verify version and workspace roots
            cursor.execute('SELECT value FROM cache_metadata WHERE key = ?', ('version',))
            version_row = cursor.fetchone()
            if not version_row or version_row[0] != '2.0':
                _debug("SQLite cache version mismatch")
                return False

            cursor.execute('SELECT value FROM cache_metadata WHERE key = ?', ('workspace_roots',))
            roots_row = cursor.fetchone()
            if not roots_row:
                _debug("SQLite cache missing workspace roots")
                return False

            cached_roots = json.loads(roots_row[0])
            if set(cached_roots) != set(self._workspace_roots):
                _debug("Workspace roots changed, invalidating SQLite cache")
                return False

            # Load all file symbols
            cursor.execute('SELECT uri, mtime, symbols_json FROM file_index')
            loaded_count = 0
            for uri, mtime, symbols_json in cursor.fetchall():
                # Verify file still exists and mtime matches
                file_path = _uri_to_path(uri)
                if file_path and os.path.exists(file_path):
                    current_mtime = os.path.getmtime(file_path)
                    if abs(current_mtime - mtime) < 0.01:  # Allow small floating point difference
                        self._workspace_index[uri] = json.loads(symbols_json)
                        self._file_mtimes[uri] = mtime
                        loaded_count += 1

            self._workspace_index_ready = True
            _debug(f"Loaded {loaded_count} files from SQLite cache")
            return True
        except Exception as e:
            _debug(f"Error loading SQLite cache: {e}")
            if self._sqlite_conn:
                self._sqlite_conn.close()
                self._sqlite_conn = None
            return False

    def _load_legacy_cache(self, legacy_path: str) -> bool:
        """Load uncompressed legacy cache file (version 1.0) and migrate to compressed format."""
        try:
            with open(legacy_path, 'r', encoding='utf-8') as f:
                cache_data = json.load(f)

            # Verify version
            if cache_data.get("version") != "1.0":
                return False

            # Validate workspace roots match
            cached_roots = cache_data.get("workspace_roots", [])
            if sorted(cached_roots) != sorted(self._workspace_roots):
                _debug("Legacy cache workspace roots mismatch")
                return False

            # Load the data
            self._workspace_index = cache_data.get("index", {})
            self._file_mtimes = cache_data.get("mtimes", {})

            # Validate files and re-index changed ones
            files_to_remove = []
            for path, entry in self._workspace_index.items():
                if not os.path.exists(path):
                    files_to_remove.append(path)
                    continue

                try:
                    current_mtime = os.path.getmtime(path)
                    cached_mtime = self._file_mtimes.get(path, 0)
                    if current_mtime > cached_mtime:
                        self._index_workspace_file(path)
                except Exception:
                    files_to_remove.append(path)

            for path in files_to_remove:
                self._workspace_index.pop(path, None)
                self._file_mtimes.pop(path, None)

            self._workspace_index_ready = True
            _debug(f"Migrated legacy cache: {len(self._workspace_index)} files")

            # Migrate to compressed format and delete old file
            self._save_workspace_index_to_cache()
            try:
                os.remove(legacy_path)
                _debug(f"Deleted legacy cache file: {legacy_path}")
            except Exception as e:
                _debug(f"Could not delete legacy cache: {e}")

            return True
        except Exception as e:
            _debug(f"Error loading legacy cache: {e}")
            return False

    def _get_cache_stats(self) -> Dict[str, Any]:
        """Get statistics about the workspace cache."""
        try:
            cache_path = self._get_cache_path()
            stats = {
                "enabled": True,
                "backend": "sqlite" if self._use_sqlite_cache else "json+gzip",
                "cache_exists": False,
                "cache_path": cache_path or "N/A",
                "file_count": len(self._workspace_index),
                "workspace_roots": len(self._workspace_roots),
                "index_ready": self._workspace_index_ready,
                "indexing_in_progress": self._indexing_in_progress,
            }

            if cache_path and os.path.exists(cache_path):
                stats["cache_exists"] = True
                stats["cache_size_bytes"] = os.path.getsize(cache_path)
                stats["cache_size_kb"] = round(os.path.getsize(cache_path) / 1024, 2)
                stats["cache_modified"] = os.path.getmtime(cache_path)

                # For JSON backend, calculate compression ratio if legacy exists
                if not self._use_sqlite_cache:
                    legacy_path = cache_path.replace('.json.gz', '.json')
                    if os.path.exists(legacy_path):
                        legacy_size = os.path.getsize(legacy_path)
                        compressed_size = os.path.getsize(cache_path)
                        stats["compression_ratio"] = round((1 - compressed_size / legacy_size) * 100, 1)

                # For SQLite, report database statistics
                if self._use_sqlite_cache and self._sqlite_conn:
                    try:
                        cursor = self._sqlite_conn.cursor()
                        cursor.execute('SELECT COUNT(*) FROM file_index')
                        stats["db_files"] = cursor.fetchone()[0]
                        cursor.execute('SELECT page_count * page_size FROM pragma_page_count(), pragma_page_size()')
                        db_size = cursor.fetchone()[0]
                        stats["db_size_bytes"] = db_size
                        stats["db_size_kb"] = round(db_size / 1024, 2)
                    except Exception as e:
                        stats["db_error"] = str(e)

            return stats
        except Exception as e:
            _debug(f"Error getting cache stats: {e}")
            return {"enabled": True, "error": str(e)}

    def _clear_cache(self) -> Dict[str, Any]:
        """Clear the workspace cache and force rebuild."""
        try:
            cache_path = self._get_cache_path()
            deleted = False

            # Close SQLite connection if active
            if self._sqlite_conn:
                self._sqlite_conn.close()
                self._sqlite_conn = None

            if cache_path and os.path.exists(cache_path):
                os.remove(cache_path)
                deleted = True
                _debug(f"Deleted cache file: {cache_path}")

            # Also try to delete legacy cache if it exists (for JSON backend)
            if cache_path and not self._use_sqlite_cache:
                legacy_path = cache_path.replace('.json.gz', '.json')
                if os.path.exists(legacy_path):
                    os.remove(legacy_path)
                    _debug(f"Deleted legacy cache file: {legacy_path}")

            # Clear in-memory cache
            self._workspace_index.clear()
            self._file_mtimes.clear()
            self._workspace_index_ready = False

            backend = "SQLite" if self._use_sqlite_cache else "JSON+gzip"
            return {
                "success": True,
                "cache_deleted": deleted,
                "backend": backend,
                "message": f"Cache cleared successfully ({backend} backend). Restart LSP server to rebuild."
            }
        except Exception as e:
            _debug(f"Error clearing cache: {e}")
            return {"success": False, "error": str(e)}

    def _rebuild_index(self) -> Dict[str, Any]:
        """Force rebuild of workspace index."""
        try:
            # Clear current index
            self._workspace_index.clear()
            self._file_mtimes.clear()
            self._workspace_index_ready = False
            self._indexing_in_progress = False

            # Start rebuild in background
            if self._workspace_roots and self._enable_ws_scan:
                import threading
                indexing_thread = threading.Thread(target=self._build_workspace_index, daemon=True)
                indexing_thread.start()
                return {
                    "success": True,
                    "message": f"Rebuilding index for {len(self._workspace_roots)} workspace root(s)"
                }
            else:
                return {
                    "success": False,
                    "message": "No workspace roots configured or indexing disabled"
                }
        except Exception as e:
            _debug(f"Error rebuilding index: {e}")
            return {"success": False, "error": str(e)}

    def _send_progress_notification(self, token: str, kind: str, title: str = "", message: str = "", percentage: Optional[int] = None, cancellable: bool = False) -> None:
        """Send a $/progress notification to the client.

        Args:
            token: Unique progress token identifier
            kind: 'begin', 'report', or 'end'
            title: Progress title (for 'begin')
            message: Status message
            percentage: Progress percentage 0-100 (optional)
            cancellable: Whether operation can be cancelled (for 'begin')
        """
        try:
            value: Dict[str, Any] = {"kind": kind}
            if title:
                value["title"] = title
            if message:
                value["message"] = message
            if percentage is not None:
                value["percentage"] = max(0, min(100, percentage))
            if kind == "begin":
                value["cancellable"] = cancellable

            notification = {
                "jsonrpc": "2.0",
                "method": "$/progress",
                "params": {
                    "token": token,
                    "value": value
                }
            }
            self.notify("$/progress", notification["params"])
        except Exception as e:
            _debug(f"Error sending progress notification: {e}")

    def _build_workspace_index(self) -> None:
        """Build index for all .el files in workspace roots."""
        if self._indexing_in_progress or self._workspace_index_ready:
            return

        self._indexing_in_progress = True
        progress_token = "el-workspace-indexing"

        # Try to load from cache first
        if self._load_workspace_index_from_cache():
            _debug("Workspace index loaded from cache")
            self._indexing_in_progress = False
            return

        _debug("Starting workspace indexing from scratch...")

        try:
            # Count total .el files first for progress reporting
            total_files = 0
            for root in self._workspace_roots:
                if not os.path.isdir(root):
                    continue
                for dirpath, _dirnames, filenames in os.walk(root):
                    total_files += sum(1 for f in filenames if f.endswith('.el'))
                    if total_files >= 1000:  # Stop counting at safety limit
                        total_files = 1000
                        break
                if total_files >= 1000:
                    break

            # Send progress begin notification
            self._send_progress_notification(
                progress_token,
                "begin",
                title="Indexing EL workspace",
                message=f"Found {total_files} files",
                percentage=0,
                cancellable=False
            )

            indexed_count = 0
            last_reported_pct = -1

            for root in self._workspace_roots:
                if not os.path.isdir(root):
                    continue

                for dirpath, _dirnames, filenames in os.walk(root):
                    for filename in filenames:
                        if not filename.endswith('.el'):
                            continue

                        filepath = os.path.abspath(os.path.join(dirpath, filename))
                        self._index_workspace_file(filepath)
                        indexed_count += 1

                        # Report progress every 5% or every 10 files (whichever is more frequent)
                        if total_files > 0:
                            pct = int((indexed_count / total_files) * 100)
                            if pct != last_reported_pct and (pct % 5 == 0 or indexed_count % 10 == 0):
                                self._send_progress_notification(
                                    progress_token,
                                    "report",
                                    message=f"{indexed_count}/{total_files} files ({pct}%)",
                                    percentage=pct
                                )
                                last_reported_pct = pct

                        # Safety limit to prevent excessive indexing
                        if indexed_count >= 1000:
                            _debug(f"Workspace indexing stopped at {indexed_count} files (safety limit)")
                            break

                    if indexed_count >= 1000:
                        break

            self._workspace_index_ready = True
            _debug(f"Workspace indexing complete: {indexed_count} files indexed")

            # Send progress end notification
            self._send_progress_notification(
                progress_token,
                "end",
                message=f"Indexed {indexed_count} files"
            )

            # Save to cache for next startup
            self._save_workspace_index_to_cache()
        except Exception as e:
            _debug(f"Workspace indexing error: {e}")
            # Send error notification
            try:
                self._send_progress_notification(
                    progress_token,
                    "end",
                    message=f"Indexing failed: {e}"
                )
            except Exception:
                pass
        finally:
            self._indexing_in_progress = False

    def _update_workspace_index_for_file(self, path: str) -> None:
        """Update the workspace index for a single file (incremental update)."""
        if not self._workspace_index_ready:
            return  # Don't do incremental updates until initial index is built

        try:
            if path.endswith('.el'):
                self._index_workspace_file(path)
                _debug(f"Incrementally updated index for: {path}")
                # Update cache with incremental change
                self._save_workspace_index_to_cache()
        except Exception as e:
            _debug(f"Error updating workspace index for {path}: {e}")

    def _query_workspace_index(self, query: str) -> List[Dict[str, Any]]:
        """Query the workspace index for symbols matching the query."""
        results: List[Dict[str, Any]] = []
        query_lower = query.lower()

        try:
            for path, entry in self._workspace_index.items():
                symbols = entry.get("symbols", {})
                uri = entry.get("uri", _path_to_uri(path))

                # Search functions
                for name, line in (symbols.get("functions", {}) or {}).items():
                    if query_lower in name.lower():
                        results.append({
                            "name": name,
                            "kind": 12,  # Function
                            "location": {
                                "uri": uri,
                                "range": _make_lsp_range("", line)
                            }
                        })

                # Search classes
                for name, line in (symbols.get("classes", {}) or {}).items():
                    if query_lower in name.lower():
                        results.append({
                            "name": name,
                            "kind": 5,  # Class
                            "location": {
                                "uri": uri,
                                "range": _make_lsp_range("", line)
                            }
                        })

                # Search methods
                for cls, method, line in (symbols.get("methods", []) or []):
                    if query_lower in method.lower():
                        results.append({
                            "name": method,
                            "kind": 6,  # Method
                            "location": {
                                "uri": uri,
                                "range": _make_lsp_range("", line)
                            },
                            "containerName": cls
                        })

                # Search imports
                for name, line in (symbols.get("imports", {}) or {}).items():
                    if query_lower in name.lower():
                        results.append({
                            "name": name,
                            "kind": 2,  # Module
                            "location": {
                                "uri": uri,
                                "range": _make_lsp_range("", line)
                            }
                        })
        except Exception as e:
            _debug(f"Error querying workspace index: {e}")

        return results

    # --- Completion helper ---
    def _handle_completion(self, req_id: Any, params: Dict[str, Any]) -> bool:
        try:
            td = params.get("textDocument", {}) if isinstance(params, dict) else {}
            uri = td.get("uri") if isinstance(td, dict) else None
            pos = params.get("position", {}) if isinstance(params, dict) else {}
            line0 = pos.get("line") if isinstance(pos, dict) else None
            ch0 = pos.get("character") if isinstance(pos, dict) else None
            if not (isinstance(uri, str) and isinstance(line0, int) and isinstance(ch0, int)):
                self.respond(req_id, [])
                return True
            index = self._index_symbols(uri)
            items: List[Dict[str, Any]] = []
            seen: Set[str] = set()

            # Helper to push items with ranking
            # Priority order: 0=highest (locals/params), 1=functions/classes, 2=imports, 3=builtins
            def push(label: str, kind: int, priority: int = 5, detail: str = "") -> None:
                if label not in seen:
                    item = {
                        "label": label,
                        "kind": kind,
                        "sortText": f"{priority:02d}_{label}",  # e.g., "01_foo" sorts before "02_bar"
                    }
                    if detail:
                        item["detail"] = detail
                    items.append(item)
                    seen.add(label)
            # Attribute completion: base.<here>
            attr = self._attribute_at(uri, line0, max(0, ch0 - 1)) or self._attribute_at(uri, line0, ch0)
            if attr:
                base, _member = attr
                # Local class methods
                if base in (index.get("classes", {}) or {}):
                    for (cls, m2, _l2) in index.get("methods", []) or []:
                        if cls == base:
                            push(m2, 2, priority=1, detail=f"method of {cls}")  # Method, high priority
                    self.respond(req_id, {"items": items, "isIncomplete": False})
                    return True
                # Imported base
                binfo = (index.get("import_bindings", {}) or {}).get(base)
                if isinstance(binfo, dict):
                    mod = str(binfo.get("module", ""))
                    rel = int(binfo.get("rel", 0) or 0)
                    cur_dir = os.path.dirname(_uri_to_path(uri))
                    mod_file = self._resolve_module_file(mod, cur_dir, rel)
                    if isinstance(mod_file, str) and os.path.isfile(mod_file):
                        idx2, _text2 = self._index_symbols_for_file(mod_file)
                        orig = str(binfo.get("orig", "") or "")
                        if not orig:
                            # Module alias: propose top-level functions/classes and method names
                            for n in (idx2.get("functions", {}) or {}).keys():
                                push(str(n), 3, priority=1, detail=f"from {mod}")  # Function
                            for n in (idx2.get("classes", {}) or {}).keys():
                                push(str(n), 7, priority=1, detail=f"from {mod}")  # Class
                            for (_cls, m2, _l2) in (idx2.get("methods", []) or []):
                                push(str(m2), 2, priority=2, detail=f"method from {mod}")  # Method
                        else:
                            # Imported class or symbol
                            if orig in (idx2.get("classes", {}) or {}):
                                for (_cls, m2, _l2) in (idx2.get("methods", []) or []):
                                    if _cls == orig:
                                        push(str(m2), 2, priority=1, detail=f"method of {orig}")
                            else:
                                # Fallback to top-level names
                                for n in (idx2.get("functions", {}) or {}).keys():
                                    push(str(n), 3, priority=1, detail=f"from {mod}")
                                for n in (idx2.get("classes", {}) or {}).keys():
                                    push(str(n), 7, priority=1, detail=f"from {mod}")
                        self.respond(req_id, {"items": items, "isIncomplete": False})
                        return True

            # Check if we're inside a function scope to find local variables
            scopes = self._build_function_scopes(uri)
            cur_line1 = int(line0) + 1
            current_scope = None
            for sc in scopes:
                try:
                    if int(sc.get('start1', 0)) <= cur_line1 <= int(sc.get('end1', 0)):
                        if current_scope is None or int(sc.get('start1', 0)) >= int(current_scope.get('start1', 0)):
                            current_scope = sc
                except Exception:
                    continue

            # Non-attribute: propose current file functions/classes/import names
            # If we're inside a call, suggest named parameters that aren't yet present
            call = self._locate_call_at(uri, line0, ch0)
            if call and call.get("name"):
                metas = self._resolve_callable_meta(uri, str(call.get("name")))
                used = set(call.get("kwargs", set()) or set())
                for meta in metas[:1]:  # take the first signature for now
                    for p in meta.get("params", []) or []:
                        ps = str(p)
                        if ps.startswith("*"):
                            continue
                        if ps.startswith("**"):
                            continue
                        # strip default if we ever include (currently params are bare names)
                        name_only = ps.split("=", 1)[0].strip()
                        if name_only and name_only not in used:
                            push(name_only + "=", 10, priority=0, detail="parameter")  # Highest priority

            # Local variables (if in a function scope) - HIGHEST PRIORITY
            if current_scope:
                for local_name in sorted(current_scope.get('locals', set()) or set()):
                    push(str(local_name), 6, priority=0, detail="local variable")  # Variable kind, top priority

            # Functions - HIGH PRIORITY
            for n in sorted((index.get("functions", {}) or {}).keys()):
                push(str(n), 3, priority=1, detail="function")

            # Classes - HIGH PRIORITY
            for n in sorted((index.get("classes", {}) or {}).keys()):
                push(str(n), 7, priority=1, detail="class")

            # Imports - MEDIUM PRIORITY
            for n in sorted((index.get("imports", {}) or {}).keys()):
                push(str(n), 9, priority=2, detail="import")  # Module or alias

            # Builtins - LOWER PRIORITY
            builtins = ["print", "len", "range", "str", "int", "float", "bool", "list", "dict", "set", "tuple",
                       "True", "False", "None", "abs", "max", "min", "sum", "all", "any", "sorted", "reversed",
                       "enumerate", "zip", "map", "filter", "open", "type", "isinstance", "hasattr", "getattr",
                       "setattr", "delattr", "dir", "help", "id", "hash", "repr", "chr", "ord"]
            for b in sorted(builtins):
                if b not in seen:  # Don't override user-defined symbols
                    push(b, 14, priority=3, detail="builtin")  # Keyword kind
            self.respond(req_id, {"items": items, "isIncomplete": False})
            return True
        except Exception as e:
            _debug(f"completion error: {e}")
            self.respond(req_id, {"items": [], "isIncomplete": False})
            return True

    # --- Small parser-less call-site analysis ---
    def _locate_call_at(self, uri: str, line0: int, ch0: int) -> Optional[Dict[str, Any]]:
        try:
            from .lexer import Lexer
            from .tokens import TokenType
            text = self.docs.get(uri, "")
            toks = Lexer(text).lex()
            def before_or_equal(l: int, c: int) -> bool:
                return (l < line0) or (l == line0 and c <= ch0)
            stack: List[Dict[str, Any]] = []
            prev_ident: Optional[Tuple[str, int, int]] = None
            for t in toks:
                l0 = int(getattr(t, 'line', 1) or 1) - 1
                c0 = max(0, int(getattr(t, 'column', 1)) - 1)
                if not before_or_equal(l0, c0):
                    break
                if getattr(t, 'type', None) == TokenType.IDENT:
                    prev_ident = (str(getattr(t, 'lexeme', '')), l0, c0)
                    if stack:
                        stack[-1]['last_ident'] = prev_ident[0]
                elif getattr(t, 'type', None) == TokenType.LPAREN:
                    callee = prev_ident[0] if prev_ident else None
                    frame = {"l": l0, "c": c0, "callee": callee, "comma": 0, "kwargs": set(), "last_ident": None}
                    stack.append(frame)
                elif getattr(t, 'type', None) == TokenType.COMMA:
                    if stack:
                        stack[-1]['comma'] += 1
                        stack[-1]['last_ident'] = None
                elif getattr(t, 'type', None) == TokenType.EQ:
                    if stack and stack[-1].get('last_ident'):
                        try:
                            stack[-1]['kwargs'].add(str(stack[-1]['last_ident']))
                        except Exception:
                            pass
                elif getattr(t, 'type', None) == TokenType.RPAREN:
                    if stack:
                        stack.pop()
            if stack:
                top = stack[-1]
                return {
                    "name": top.get("callee"),
                    "commas": int(top.get("comma", 0) or 0),
                    "kwargs": set(top.get("kwargs", set()) or set()),
                }
        except Exception as e:
            _debug(f"locate_call error: {e}")
        return None

    def _resolve_callable_meta(self, uri: str, name: str) -> List[Dict[str, Any]]:
        """Return a list of callable metas: {label: str, params: List[str]} for a callee name.

        Searches local functions/methods and imported bindings.
        """
        metas: List[Dict[str, Any]] = []
        try:
            index = self._index_symbols(uri)
            def add(label: str, params_list: List[str]) -> None:
                metas.append({"label": label, "params": [str(p) for p in params_list]})
            # Local function
            if name in (index.get("fn_params", {}) or {}):
                meta = index["fn_params"][name]
                params_list = list(meta.get("params", []) or [])
                if meta.get("vararg"):
                    params_list.append("*" + str(meta.get("vararg")))
                if meta.get("kwvar"):
                    params_list.append("**" + str(meta.get("kwvar")))
                add(name, params_list)
            # Local method by name (first match)
            m_names = [(c, m) for (c, m, _l) in (index.get("methods", []) or []) if m == name]
            for (cls, m) in m_names[:1]:
                meta = (index.get("method_params", {}) or {}).get((cls, m)) or {}
                params_list = list(meta.get("params", []) or [])
                if meta.get("vararg"):
                    params_list.append("*" + str(meta.get("vararg")))
                if meta.get("kwvar"):
                    params_list.append("**" + str(meta.get("kwvar")))
                add(f"{cls}.{m}", params_list)
            # Imported binding
            bind = (index.get("import_bindings", {}) or {}).get(name)
            if isinstance(bind, dict):
                mod = str(bind.get("module", ""))
                rel = int(bind.get("rel", 0) or 0)
                cur_dir = os.path.dirname(_uri_to_path(uri))
                mod_file = self._resolve_module_file(mod, cur_dir, rel)
                if isinstance(mod_file, str) and os.path.isfile(mod_file):
                    idx2, _txt2 = self._index_symbols_for_file(mod_file)
                    orig_val = bind.get("orig", "")
                    target = str(orig_val) if orig_val else name
                    if target in (idx2.get("fn_params", {}) or {}):
                        meta = idx2["fn_params"][target]
                        params_list = list(meta.get("params", []) or [])
                        if meta.get("vararg"):
                            params_list.append("*" + str(meta.get("vararg")))
                        if meta.get("kwvar"):
                            params_list.append("**" + str(meta.get("kwvar")))
                        add(target, params_list)
                    for (cls, m, _l) in (idx2.get("methods", []) or []):
                        if m == target:
                            meta = (idx2.get("method_params", {}) or {}).get((cls, m)) or {}
                            params_list = list(meta.get("params", []) or [])
                            if meta.get("vararg"):
                                params_list.append("*" + str(meta.get("vararg")))
                            if meta.get("kwvar"):
                                params_list.append("**" + str(meta.get("kwvar")))
                            add(f"{cls}.{m}", params_list)
                            break
        except Exception as e:
            _debug(f"resolve_callable_meta error: {e}")
        return metas

    def _compute_block_end_line(self, block: Any, fallback: int) -> int:
        """Recursively compute the last line number within a block of statements."""
        try:
            from .ast_nodes import Block, If, While, For, FuncDef, ClassDef, TryExcept, With, ExprStmt
            max_line = int(fallback)
            if not isinstance(block, Block):
                return max_line
            for st in getattr(block, 'statements', []) or []:
                try:
                    line = int(getattr(st, 'line', 0) or 0)
                except Exception:
                    line = 0
                if line > max_line:
                    max_line = line
                # Recurse into nested blocks
                if isinstance(st, If):
                    max_line = max(max_line, self._compute_block_end_line(st.then_branch, line))
                    for (_c, blk) in (getattr(st, 'elifs', []) or []):
                        max_line = max(max_line, self._compute_block_end_line(blk, line))
                    if getattr(st, 'else_branch', None):
                        max_line = max(max_line, self._compute_block_end_line(st.else_branch, line))
                elif isinstance(st, While):
                    max_line = max(max_line, self._compute_block_end_line(st.body, line))
                elif isinstance(st, For):
                    max_line = max(max_line, self._compute_block_end_line(st.body, line))
                elif isinstance(st, With):
                    max_line = max(max_line, self._compute_block_end_line(st.body, line))
                elif isinstance(st, TryExcept):
                    max_line = max(max_line, self._compute_block_end_line(st.try_block, line))
                    for (_tname, _vname, blk) in (getattr(st, 'handlers', []) or []):
                        max_line = max(max_line, self._compute_block_end_line(blk, line))
                    if getattr(st, 'else_block', None):
                        max_line = max(max_line, self._compute_block_end_line(st.else_block, line))
                    if getattr(st, 'finally_block', None):
                        max_line = max(max_line, self._compute_block_end_line(st.finally_block, line))
                elif isinstance(st, FuncDef):
                    max_line = max(max_line, self._compute_block_end_line(st.body, line))
                elif isinstance(st, ClassDef):
                    max_line = max(max_line, self._compute_block_end_line(st.body, line))
                elif isinstance(st, ExprStmt):
                    # Expressions like call sites can carry line numbers
                    try:
                        expr_line = int(getattr(getattr(st, 'expr', None), 'line', 0) or 0)
                        max_line = max(max_line, expr_line)
                    except Exception:
                        pass
            return max_line
        except Exception:
            return int(fallback)

    def _collect_locals_in_block(self, block: Any, into: Set[str]) -> None:
        """Collect all local variable names defined in a block (assignments, loops, with-vars)."""
        try:
            from .ast_nodes import Assign, DestructureAssign, DestructureAssignNested, TupleLiteral, StarPattern, Var as VarExpr, For, With, FuncDef, ClassDef, Block
            def add_pattern_names(node: Any) -> None:
                try:
                    from .ast_nodes import TupleLiteral, StarPattern, Var as VarExpr
                    if isinstance(node, VarExpr):
                        into.add(str(getattr(node, 'name', '')))
                    elif isinstance(node, StarPattern):
                        into.add(str(getattr(node, 'name', '')))
                    elif isinstance(node, TupleLiteral):
                        for el in getattr(node, 'elements', []) or []:
                            add_pattern_names(el)
                except Exception:
                    pass
            if not isinstance(block, Block):
                return
            for st in getattr(block, 'statements', []) or []:
                try:
                    if isinstance(st, Assign):
                        into.add(str(getattr(st, 'name', '')))
                    elif isinstance(st, DestructureAssign):
                        for n in getattr(st, 'names', []) or []:
                            into.add(str(n))
                    elif isinstance(st, DestructureAssignNested):
                        add_pattern_names(getattr(st, 'pattern', None))
                    elif isinstance(st, For):
                        into.add(str(getattr(st, 'var', '')))
                        self._collect_locals_in_block(st.body, into)
                    elif isinstance(st, With):
                        v = getattr(st, 'var', None)
                        if v:
                            into.add(str(v))
                        self._collect_locals_in_block(st.body, into)
                    elif isinstance(st, FuncDef):
                        into.add(str(getattr(st, 'name', '')))
                    elif isinstance(st, ClassDef):
                        into.add(str(getattr(st, 'name', '')))
                except Exception:
                    continue
        except Exception:
            return

    def _build_function_scopes(self, uri: str) -> List[Dict[str, Any]]:
        """Build a list of function/method scopes with their line ranges and local variable names."""
        scopes: List[Dict[str, Any]] = []
        try:
            from .lexer import Lexer
            from .parser import Parser
            from .ast_nodes import Block, FuncDef, ClassDef
            text = self.docs.get(uri, "")
            prog: Block = Parser(Lexer(text).lex()).parse()
            # Helper to compute a scope for a function
            def add_scope(fn: Any, container: Optional[str] = None) -> None:
                try:
                    name = str(getattr(fn, 'name', ''))
                    start1 = int(getattr(fn, 'line', 0) or 0)
                    end1 = max(start1, self._compute_block_end_line(getattr(fn, 'body', None), start1))
                    locals_set: Set[str] = set()
                    # Params + vararg/kwvar
                    for p in (getattr(fn, 'params', []) or []):
                        locals_set.add(str(p))
                    va = getattr(fn, 'vararg', None)
                    if va:
                        locals_set.add(str(va))
                    kv = getattr(fn, 'kwvar', None)
                    if kv:
                        locals_set.add(str(kv))
                    # Collect locals from body
                    self._collect_locals_in_block(getattr(fn, 'body', None), locals_set)
                    scopes.append({
                        'name': name if not container else f"{container}.{name}",
                        'start1': start1,
                        'end1': end1,
                        'locals': locals_set,
                    })
                except Exception:
                    pass
            # Walk module-level statements
            for st in getattr(prog, 'statements', []) or []:
                try:
                    if isinstance(st, FuncDef):
                        add_scope(st)
                    elif isinstance(st, ClassDef):
                        # Methods inside class
                        body = getattr(st, 'body', None)
                        if body is not None:
                            for m in getattr(body, 'statements', []) or []:
                                from .ast_nodes import FuncDef as _FD
                                if isinstance(m, _FD):
                                    add_scope(m, container=str(getattr(st, 'name', '')))
                except Exception:
                    continue
        except Exception as e:
            _debug(f"build_function_scopes error: {e}")
        return scopes

    def _collect_call_sites(self, node: Any, calls: List[Dict[str, Any]], context_func: str = "") -> None:
        """Recursively collect all function call sites from an AST node."""
        try:
            from .ast_nodes import Call, Var, Index, Block

            if isinstance(node, Call):
                # Extract the callable name
                callee = getattr(node, 'callee', None)
                callee_name = None
                line_num = int(getattr(node, 'line', 1) or 1)

                if isinstance(callee, Var):
                    # Simple function call: foo()
                    callee_name = str(getattr(callee, 'name', ''))
                elif isinstance(callee, Index):
                    # Attribute access like obj.method(), get the index (attribute name)
                    # In EL, Index is used for both subscript and attribute access
                    # We need to check if the index is a Var (attribute name)
                    idx = getattr(callee, 'index', None)
                    if isinstance(idx, Var):
                        callee_name = str(getattr(idx, 'name', ''))

                if callee_name:
                    calls.append({
                        'name': callee_name,
                        'line': line_num,
                        'context': context_func,  # Which function this call is inside
                    })

                # Recurse into arguments
                for arg in getattr(node, 'args', []) or []:
                    self._collect_call_sites(arg, calls, context_func)

            # Recurse into common AST node types
            if isinstance(node, Block):
                for stmt in getattr(node, 'statements', []) or []:
                    self._collect_call_sites(stmt, calls, context_func)

            # Recurse into common expression containers
            for attr_name in ['body', 'test', 'left', 'right', 'value', 'target',
                             'iterable', 'condition', 'then_branch', 'else_branch']:
                try:
                    child = getattr(node, attr_name, None)
                    if child is not None:
                        self._collect_call_sites(child, calls, context_func)
                except Exception:
                    pass

            # Handle lists of nodes (elif_branches, except_handlers, etc.)
            for attr_name in ['elif_branches', 'except_handlers', 'cases']:
                try:
                    children = getattr(node, attr_name, [])
                    if children:
                        for child in children:
                            self._collect_call_sites(child, calls, context_func)
                except Exception:
                    pass

        except Exception as e:
            _debug(f"collect_call_sites error: {e}")

    def _find_references_in_file(self, file_uri: str, target: str, include_declaration: bool = True) -> List[Dict[str, Any]]:
        """Find all references to a symbol in a specific file, respecting scope rules."""
        locs: List[Dict[str, Any]] = []
        try:
            text = self.docs.get(file_uri, "")
            if not text:
                # Try loading from disk if not in open documents
                path = _uri_to_path(file_uri)
                if path and os.path.isfile(path):
                    try:
                        with open(path, 'r', encoding='utf-8') as f:
                            text = f.read()
                    except Exception:
                        return locs
                else:
                    return locs

            # Build function scopes to filter shadowed locals
            scopes = self._build_function_scopes(file_uri) if file_uri in self.docs else []

            from .lexer import Lexer
            from .tokens import TokenType
            toks = Lexer(text).lex()
            for t in toks:
                if getattr(t, 'type', None) != TokenType.IDENT:
                    continue
                if str(getattr(t, 'lexeme', '')) != target:
                    continue
                t_line1 = int(getattr(t, 'line', 1) or 1)
                t_col0 = max(0, int(getattr(t, 'column', 1)) - 1)

                # Check if this occurrence is shadowed by a local in its scope
                is_local = False
                if scopes:
                    for sc in scopes:
                        try:
                            if int(sc.get('start1', 0)) <= t_line1 <= int(sc.get('end1', 0)):
                                if target in (sc.get('locals') or set()):
                                    is_local = True
                                    break
                        except Exception:
                            continue

                # For cross-file search, we only want global symbols (not locals shadowing them)
                if not is_local:
                    rng = _make_lsp_range_cols(t_line1 - 1, t_col0, t_col0 + len(target))
                    locs.append({"uri": file_uri, "range": rng})
        except Exception as e:
            _debug(f"find_references_in_file error for {file_uri}: {e}")
        return locs

    def _find_references_in_workspace(self, target: str, origin_uri: str, include_declaration: bool = True) -> List[Dict[str, Any]]:
        """Find all references to a global symbol across workspace files."""
        all_locs: List[Dict[str, Any]] = []
        checked_uris: Set[str] = set()

        # First, search in all open documents
        for uri in list(self.docs.keys()):
            locs = self._find_references_in_file(uri, target, include_declaration)
            all_locs.extend(locs)
            checked_uris.add(uri)

        # Use workspace index if available for faster lookups
        if self._workspace_index_ready and self._workspace_index:
            try:
                _debug(f"Using workspace index for references to '{target}' ({len(self._workspace_index)} files)")
                # Query the index to find files that might contain the target symbol
                target_lower = target.lower()
                candidate_paths: List[str] = []

                for path, data in self._workspace_index.items():
                    symbols = data.get('symbols', {})
                    # Check if target appears in any symbol category
                    if (target in symbols.get('functions', []) or
                        target in symbols.get('classes', []) or
                        target in symbols.get('methods', []) or
                        target in symbols.get('imports', [])):
                        candidate_paths.append(path)

                # Search candidate files
                for path in candidate_paths:
                    file_uri = _path_to_uri(path)
                    if file_uri in checked_uris:
                        continue
                    locs = self._find_references_in_file(file_uri, target, include_declaration)
                    if locs:
                        all_locs.extend(locs)
                    checked_uris.add(file_uri)

                _debug(f"Index-based search found {len(all_locs)} references in {len(candidate_paths)} candidate files")
            except Exception as e:
                _debug(f"workspace index references error: {e}")
        else:
            # Fallback: scan workspace roots (with a budget to avoid slowdowns)
            try:
                if self._enable_ws_scan and self._workspace_roots:
                    budget = min(100, int(self._ws_symbol_max))  # Cap at 100 files for performance
                    _debug(f"Workspace index not ready, falling back to on-demand scan (budget={budget})")
                    for root in list(self._workspace_roots):
                        if budget <= 0:
                            break
                        for dirpath, _dirnames, filenames in os.walk(root):
                            if budget <= 0:
                                break
                            for fn in filenames:
                                if budget <= 0:
                                    break
                                if not fn.endswith('.el'):
                                    continue
                                p = os.path.abspath(os.path.join(dirpath, fn))
                                file_uri = _path_to_uri(p)
                                if file_uri in checked_uris:
                                    continue
                                # Search this file
                                locs = self._find_references_in_file(file_uri, target, include_declaration)
                                if locs:
                                    all_locs.extend(locs)
                                checked_uris.add(file_uri)
                                budget -= 1
            except Exception as e:
                _debug(f"workspace references scan error: {e}")

        return all_locs

    def _handle_references(self, req_id: Any, params: Dict[str, Any]) -> bool:
        try:
            td = params.get("textDocument", {}) if isinstance(params, dict) else {}
            uri = td.get("uri") if isinstance(td, dict) else None
            pos = params.get("position", {}) if isinstance(params, dict) else {}
            line0 = pos.get("line") if isinstance(pos, dict) else None
            ch0 = pos.get("character") if isinstance(pos, dict) else None
            if not (isinstance(uri, str) and isinstance(line0, int) and isinstance(ch0, int)):
                self.respond(req_id, [])
                return True

            # Check if context includes declaration
            context = params.get("context", {}) if isinstance(params, dict) else {}
            include_declaration = context.get("includeDeclaration", True) if isinstance(context, dict) else True

            # Identify token under cursor
            tok = self._token_at(uri, line0, ch0)
            if not tok:
                self.respond(req_id, [])
                return True
            target = tok[0]
            text = self.docs.get(uri, "")

            # Build function scopes to determine locals vs globals
            scopes = self._build_function_scopes(uri)

            # Find origin scope (innermost containing the cursor line)
            origin_scope = None
            origin_is_local = False
            cur_line1 = int(line0) + 1
            for sc in scopes:
                try:
                    if int(sc.get('start1', 0)) <= cur_line1 <= int(sc.get('end1', 0)):
                        # Pick the innermost scope (largest start1)
                        if origin_scope is None or int(sc.get('start1', 0)) >= int(origin_scope.get('start1', 0)):
                            origin_scope = sc
                except Exception:
                    continue

            if origin_scope and target in (origin_scope.get('locals') or set()):
                origin_is_local = True

            # Decision: local scope search vs cross-file search
            locs: List[Dict[str, Any]] = []

            if origin_is_local:
                # Local variable: search only within the current file and scope
                try:
                    from .lexer import Lexer
                    from .tokens import TokenType
                    toks = Lexer(text).lex()
                    for t in toks:
                        if getattr(t, 'type', None) != TokenType.IDENT:
                            continue
                        if str(getattr(t, 'lexeme', '')) != target:
                            continue
                        t_line1 = int(getattr(t, 'line', 1) or 1)
                        t_col0 = max(0, int(getattr(t, 'column', 1)) - 1)

                        # Find the innermost scope containing this occurrence
                        occ_scope = None
                        for sc in scopes:
                            try:
                                if int(sc.get('start1', 0)) <= t_line1 <= int(sc.get('end1', 0)):
                                    if occ_scope is None or int(sc.get('start1', 0)) >= int(occ_scope.get('start1', 0)):
                                        occ_scope = sc
                            except Exception:
                                continue

                        # Only references within the same scope are relevant
                        if occ_scope is origin_scope:
                            rng = _make_lsp_range_cols(t_line1 - 1, t_col0, t_col0 + len(target))
                            locs.append({"uri": uri, "range": rng})
                except Exception:
                    pass
            else:
                # Global symbol: search across workspace
                locs = self._find_references_in_workspace(target, uri, include_declaration)

            self.respond(req_id, locs)
            return True
        except Exception as e:
            _debug(f"references error: {e}")
            self.respond(req_id, [])
            return True

    def _handle_document_highlight(self, req_id: Any, params: Dict[str, Any]) -> bool:
        try:
            td = params.get("textDocument", {}) if isinstance(params, dict) else {}
            uri = td.get("uri") if isinstance(td, dict) else None
            pos = params.get("position", {}) if isinstance(params, dict) else {}
            line0 = pos.get("line") if isinstance(pos, dict) else None
            ch0 = pos.get("character") if isinstance(pos, dict) else None
            if not (isinstance(uri, str) and isinstance(line0, int) and isinstance(ch0, int)):
                self.respond(req_id, [])
                return True
            tok = self._token_at(uri, line0, ch0)
            if not tok:
                self.respond(req_id, [])
                return True
            target = tok[0]
            text = self.docs.get(uri, "")
            items: List[Dict[str, Any]] = []
            try:
                from .lexer import Lexer
                from .tokens import TokenType
                toks = Lexer(text).lex()
                for t in toks:
                    if getattr(t, 'type', None) != TokenType.IDENT:
                        continue
                    if str(getattr(t, 'lexeme', '')) != target:
                        continue
                    l0 = int(getattr(t, 'line', 1) or 1) - 1
                    c0 = max(0, int(getattr(t, 'column', 1)) - 1)
                    rng = _make_lsp_range_cols(l0, c0, c0 + len(str(getattr(t, 'lexeme', ''))))
                    items.append({"range": rng, "kind": 1})  # 1 = Read (simple)
            except Exception:
                pass
            self.respond(req_id, items)
            return True
        except Exception as e:
            _debug(f"documentHighlight error: {e}")
            self.respond(req_id, [])
            return True

    def _handle_prepare_rename(self, req_id: Any, params: Dict[str, Any]) -> bool:
        """Validate that rename is possible and return the range to be renamed."""
        try:
            td = params.get("textDocument", {}) if isinstance(params, dict) else {}
            uri = td.get("uri") if isinstance(td, dict) else None
            pos = params.get("position", {}) if isinstance(params, dict) else {}
            line0 = pos.get("line") if isinstance(pos, dict) else None
            ch0 = pos.get("character") if isinstance(pos, dict) else None
            if not (isinstance(uri, str) and isinstance(line0, int) and isinstance(ch0, int)):
                self.respond(req_id, None)
                return True

            # Get token at cursor
            tok = self._token_at(uri, line0, ch0)
            if not tok:
                self.respond(req_id, None)
                return True

            target = tok[0]
            # Return the range that will be renamed
            rng = _make_lsp_range_cols(line0, ch0, ch0 + len(target))
            self.respond(req_id, {"range": rng, "placeholder": target})
            return True
        except Exception as e:
            _debug(f"prepareRename error: {e}")
            self.respond(req_id, None)
            return True

    def _handle_rename(self, req_id: Any, params: Dict[str, Any]) -> bool:
        """Rename a symbol across all its references."""
        try:
            td = params.get("textDocument", {}) if isinstance(params, dict) else {}
            uri = td.get("uri") if isinstance(td, dict) else None
            pos = params.get("position", {}) if isinstance(params, dict) else {}
            line0 = pos.get("line") if isinstance(pos, dict) else None
            ch0 = pos.get("character") if isinstance(pos, dict) else None
            new_name = params.get("newName") if isinstance(params, dict) else None

            if not (isinstance(uri, str) and isinstance(line0, int) and isinstance(ch0, int) and isinstance(new_name, str)):
                self.respond(req_id, None)
                return True

            # Get token at cursor
            tok = self._token_at(uri, line0, ch0)
            if not tok:
                self.respond(req_id, None)
                return True

            target = tok[0]

            # Validate new name is a valid identifier
            if not new_name or not new_name.replace('_', '').replace('$', '').isalnum():
                self.respond(req_id, None)
                return True

            # Build function scopes to determine locals vs globals
            scopes = self._build_function_scopes(uri)

            # Find origin scope
            origin_scope = None
            origin_is_local = False
            cur_line1 = int(line0) + 1
            for sc in scopes:
                try:
                    if int(sc.get('start1', 0)) <= cur_line1 <= int(sc.get('end1', 0)):
                        if origin_scope is None or int(sc.get('start1', 0)) >= int(origin_scope.get('start1', 0)):
                            origin_scope = sc
                except Exception:
                    continue

            if origin_scope and target in (origin_scope.get('locals') or set()):
                origin_is_local = True

            # Find all references using existing logic
            locs: List[Dict[str, Any]] = []
            if origin_is_local:
                # Local variable: only rename within current scope
                text = self.docs.get(uri, "")
                try:
                    from .lexer import Lexer
                    from .tokens import TokenType
                    toks = Lexer(text).lex()
                    for t in toks:
                        if getattr(t, 'type', None) != TokenType.IDENT:
                            continue
                        if str(getattr(t, 'lexeme', '')) != target:
                            continue
                        t_line1 = int(getattr(t, 'line', 1) or 1)
                        t_col0 = max(0, int(getattr(t, 'column', 1)) - 1)

                        # Find scope for this occurrence
                        occ_scope = None
                        for sc in scopes:
                            try:
                                if int(sc.get('start1', 0)) <= t_line1 <= int(sc.get('end1', 0)):
                                    if occ_scope is None or int(sc.get('start1', 0)) >= int(occ_scope.get('start1', 0)):
                                        occ_scope = sc
                            except Exception:
                                continue

                        if occ_scope is origin_scope:
                            rng = _make_lsp_range_cols(t_line1 - 1, t_col0, t_col0 + len(target))
                            locs.append({"uri": uri, "range": rng})
                except Exception:
                    pass
            else:
                # Global symbol: rename across workspace
                locs = self._find_references_in_workspace(target, uri, include_declaration=True)

            # Build WorkspaceEdit
            changes: Dict[str, List[Dict[str, Any]]] = {}
            for loc in locs:
                loc_uri = loc.get("uri", "")
                if loc_uri not in changes:
                    changes[loc_uri] = []
                changes[loc_uri].append({
                    "range": loc.get("range", {}),
                    "newText": new_name
                })

            workspace_edit = {"changes": changes}
            self.respond(req_id, workspace_edit)
            return True
        except Exception as e:
            _debug(f"rename error: {e}")
            self.respond(req_id, None)
            return True

    def _handle_prepare_call_hierarchy(self, req_id: Any, params: Dict[str, Any]) -> bool:
        """Prepare call hierarchy for a function at the cursor position."""
        try:
            td = params.get("textDocument", {}) if isinstance(params, dict) else {}
            uri = td.get("uri") if isinstance(td, dict) else None
            pos = params.get("position", {}) if isinstance(params, dict) else {}
            line0 = pos.get("line") if isinstance(pos, dict) else None
            ch0 = pos.get("character") if isinstance(pos, dict) else None

            if not (isinstance(uri, str) and isinstance(line0, int) and isinstance(ch0, int)):
                self.respond(req_id, None)
                return True

            # Get the symbol at cursor
            tok = self._token_at(uri, line0, ch0)
            if not tok:
                self.respond(req_id, None)
                return True

            symbol_name = tok[0]

            # Find the function definition
            symbols, _ = self._index_symbols_for_file(_uri_to_path(uri))

            # Check if it's a function
            func_line = symbols.get("functions", {}).get(symbol_name)
            if func_line:
                # Return CallHierarchyItem for the function
                result = [{
                    "name": symbol_name,
                    "kind": 12,  # Function
                    "uri": uri,
                    "range": _make_lsp_range_cols(func_line - 1, 0, 0),  # Full line
                    "selectionRange": _make_lsp_range_cols(func_line - 1, 0, len(symbol_name)),
                }]
                self.respond(req_id, result)
                return True

            # Check if it's a method
            for class_name, method_name, method_line in symbols.get("methods", []):
                if method_name == symbol_name:
                    result = [{
                        "name": f"{class_name}.{method_name}",
                        "kind": 6,  # Method
                        "uri": uri,
                        "range": _make_lsp_range_cols(method_line - 1, 0, 0),
                        "selectionRange": _make_lsp_range_cols(method_line - 1, 0, len(method_name)),
                        "detail": class_name,
                    }]
                    self.respond(req_id, result)
                    return True

            self.respond(req_id, None)
            return True
        except Exception as e:
            _debug(f"prepareCallHierarchy error: {e}")
            self.respond(req_id, None)
            return True

    def _handle_call_hierarchy_incoming(self, req_id: Any, params: Dict[str, Any]) -> bool:
        """Find all incoming calls to a function (who calls this function)."""
        try:
            item = params.get("item", {}) if isinstance(params, dict) else {}
            target_name = item.get("name", "") if isinstance(item, dict) else ""

            if not target_name:
                self.respond(req_id, [])
                return True

            # For methods, extract just the method name
            if "." in target_name:
                target_name = target_name.split(".")[-1]

            incoming_calls = []

            # Search through workspace index for call sites
            if self._workspace_index_ready and self._workspace_index:
                for path, data in self._workspace_index.items():
                    uri = data.get("uri", "")
                    symbols = data.get("symbols", {})
                    call_sites = symbols.get("call_sites", [])

                    # Group call sites by caller function
                    callers = {}
                    for call_site in call_sites:
                        if call_site['name'] == target_name:
                            caller = call_site['context']
                            if caller not in callers:
                                callers[caller] = []
                            callers[caller].append(call_site)

                    # Create CallHierarchyIncomingCall for each caller
                    for caller_name, sites in callers.items():
                        # Find the caller's definition
                        if caller_name == "<module>":
                            # Module-level call
                            from_ranges = [_make_lsp_range_cols(site['line'] - 1, 0, 0) for site in sites]
                            incoming_calls.append({
                                "from": {
                                    "name": f"<module> ({os.path.basename(path)})",
                                    "kind": 2,  # Module
                                    "uri": uri,
                                    "range": _make_lsp_range_cols(0, 0, 0),
                                    "selectionRange": _make_lsp_range_cols(0, 0, 0),
                                },
                                "fromRanges": from_ranges
                            })
                        elif "." in caller_name:
                            # Method call
                            class_name, method_name = caller_name.split(".", 1)
                            for cn, mn, ml in symbols.get("methods", []):
                                if cn == class_name and mn == method_name:
                                    from_ranges = [_make_lsp_range_cols(site['line'] - 1, 0, 0) for site in sites]
                                    incoming_calls.append({
                                        "from": {
                                            "name": caller_name,
                                            "kind": 6,  # Method
                                            "uri": uri,
                                            "range": _make_lsp_range_cols(ml - 1, 0, 0),
                                            "selectionRange": _make_lsp_range_cols(ml - 1, 0, len(method_name)),
                                            "detail": class_name,
                                        },
                                        "fromRanges": from_ranges
                                    })
                                    break
                        else:
                            # Function call
                            func_line = symbols.get("functions", {}).get(caller_name)
                            if func_line:
                                from_ranges = [_make_lsp_range_cols(site['line'] - 1, 0, 0) for site in sites]
                                incoming_calls.append({
                                    "from": {
                                        "name": caller_name,
                                        "kind": 12,  # Function
                                        "uri": uri,
                                        "range": _make_lsp_range_cols(func_line - 1, 0, 0),
                                        "selectionRange": _make_lsp_range_cols(func_line - 1, 0, len(caller_name)),
                                    },
                                    "fromRanges": from_ranges
                                })

            self.respond(req_id, incoming_calls)
            return True
        except Exception as e:
            _debug(f"callHierarchy/incomingCalls error: {e}")
            self.respond(req_id, [])
            return True

    def _handle_call_hierarchy_outgoing(self, req_id: Any, params: Dict[str, Any]) -> bool:
        """Find all outgoing calls from a function (what this function calls)."""
        try:
            item = params.get("item", {}) if isinstance(params, dict) else {}
            caller_name = item.get("name", "") if isinstance(item, dict) else ""
            caller_uri = item.get("uri", "") if isinstance(item, dict) else ""

            if not caller_name or not caller_uri:
                self.respond(req_id, [])
                return True

            # For methods, use the full name
            caller_context = caller_name if "." in caller_name else caller_name

            outgoing_calls = []

            # Get symbols from the caller's file
            caller_path = _uri_to_path(caller_uri)
            if caller_path:
                symbols, _ = self._index_symbols_for_file(caller_path)
                call_sites = symbols.get("call_sites", [])

                # Find calls made by this specific function
                calls_by_target = {}
                for call_site in call_sites:
                    if call_site['context'] == caller_context or call_site['context'] == caller_name:
                        target = call_site['name']
                        if target not in calls_by_target:
                            calls_by_target[target] = []
                        calls_by_target[target].append(call_site)

                # For each target, try to find its definition
                for target_name, sites in calls_by_target.items():
                    to_ranges = [_make_lsp_range_cols(site['line'] - 1, 0, 0) for site in sites]

                    # First check in the same file
                    target_func_line = symbols.get("functions", {}).get(target_name)
                    if target_func_line:
                        outgoing_calls.append({
                            "to": {
                                "name": target_name,
                                "kind": 12,  # Function
                                "uri": caller_uri,
                                "range": _make_lsp_range_cols(target_func_line - 1, 0, 0),
                                "selectionRange": _make_lsp_range_cols(target_func_line - 1, 0, len(target_name)),
                            },
                            "fromRanges": to_ranges
                        })
                        continue

                    # Check if it's a method in the same file
                    found_method = False
                    for cn, mn, ml in symbols.get("methods", []):
                        if mn == target_name:
                            outgoing_calls.append({
                                "to": {
                                    "name": f"{cn}.{mn}",
                                    "kind": 6,  # Method
                                    "uri": caller_uri,
                                    "range": _make_lsp_range_cols(ml - 1, 0, 0),
                                    "selectionRange": _make_lsp_range_cols(ml - 1, 0, len(mn)),
                                    "detail": cn,
                                },
                                "fromRanges": to_ranges
                            })
                            found_method = True
                            break

                    if found_method:
                        continue

                    # Search workspace index if available
                    if self._workspace_index_ready and self._workspace_index:
                        for path, data in self._workspace_index.items():
                            if path == caller_path:
                                continue  # Already checked

                            uri = data.get("uri", "")
                            ws_symbols = data.get("symbols", {})

                            # Check for function definition
                            ws_func_line = ws_symbols.get("functions", {}).get(target_name)
                            if ws_func_line:
                                outgoing_calls.append({
                                    "to": {
                                        "name": target_name,
                                        "kind": 12,  # Function
                                        "uri": uri,
                                        "range": _make_lsp_range_cols(ws_func_line - 1, 0, 0),
                                        "selectionRange": _make_lsp_range_cols(ws_func_line - 1, 0, len(target_name)),
                                    },
                                    "fromRanges": to_ranges
                                })
                                break

                            # Check for method definition
                            for cn, mn, ml in ws_symbols.get("methods", []):
                                if mn == target_name:
                                    outgoing_calls.append({
                                        "to": {
                                            "name": f"{cn}.{mn}",
                                            "kind": 6,  # Method
                                            "uri": uri,
                                            "range": _make_lsp_range_cols(ml - 1, 0, 0),
                                            "selectionRange": _make_lsp_range_cols(ml - 1, 0, len(mn)),
                                            "detail": cn,
                                        },
                                        "fromRanges": to_ranges
                                    })
                                    break

            self.respond(req_id, outgoing_calls)
            return True
        except Exception as e:
            _debug(f"callHierarchy/outgoingCalls error: {e}")
            self.respond(req_id, [])
            return True

    def _handle_hover(self, req_id: Any, params: Dict[str, Any]) -> bool:
        try:
            td = params.get("textDocument", {}) if isinstance(params, dict) else {}
            uri = td.get("uri") if isinstance(td, dict) else None
            pos = params.get("position", {}) if isinstance(params, dict) else {}
            line0 = pos.get("line") if isinstance(pos, dict) else None
            if not (isinstance(uri, str) and isinstance(line0, int)):
                return False
            text = self.docs.get(uri, "")
            # Compute diagnostics now (respects current rules)
            from .linter import lint_source, get_rule_reference
            filename = _uri_to_path(uri)
            diags = lint_source(text, filename, rules=self.rules)
            target_line1 = line0 + 1
            hit = None
            for d in diags:
                try:
                    if int(getattr(d, "line", 0)) == target_line1:
                        hit = d
                        break
                except Exception:
                    pass
            if hit is not None:
                # Build a small Markdown hover with rule info
                ref = {it.get("code"): it for it in (get_rule_reference() or [])}
                meta = ref.get(getattr(hit, "code", "")) or {}
                desc = meta.get("description") or ""
                hint = meta.get("hint") or ""
                code = getattr(hit, "code", "")
                level = getattr(hit, "level", "")
                msg = getattr(hit, "message", "")
                md = f"**{code}** — {level}\n\n{desc}\n\n{msg}"
                if hint:
                    md += f"\n\n_Hint:_ {hint}"
                rng = _make_lsp_range(text, target_line1)
                self.respond(req_id, {"contents": {"kind": "markdown", "value": md}, "range": rng})
                return True
            # Non-diagnostic hover: show symbol info if available
            md = ""
            index = self._index_symbols(uri)
            ch0 = int(pos.get("character", 0) or 0)
            # Attribute hover first (m.Foo)
            attr = self._attribute_at(uri, line0, ch0)
            if attr:
                base, member = attr
                binfo = (index.get("import_bindings", {}) or {}).get(base)
                if isinstance(binfo, dict):
                    mod = str(binfo.get("module", ""))
                    rel = int(binfo.get("rel", 0) or 0)
                    cur_dir = os.path.dirname(_uri_to_path(uri))
                    mod_file = self._resolve_module_file(mod, cur_dir, rel)
                    if isinstance(mod_file, str) and os.path.isfile(mod_file):
                        idx2, _txt2 = self._index_symbols_for_file(mod_file)
                        kind = None
                        line1 = None
                        sig_txt = ""
                        if member in idx2.get("functions", {}):
                            kind = "Function"
                            line1 = idx2["functions"][member]
                            meta = (idx2.get("fn_params", {}) or {}).get(member) or {}
                            plist = list(meta.get("params", []) or [])
                            if meta.get("vararg"):
                                plist.append("*" + str(meta.get("vararg")))
                            if meta.get("kwvar"):
                                plist.append("**" + str(meta.get("kwvar")))
                            sig_txt = f"({', '.join(str(p) for p in plist)})"
                        elif member in idx2.get("classes", {}):
                            kind = "Class"
                            line1 = idx2["classes"][member]
                        else:
                            found_cls = None
                            for (_cls, m2, l2) in idx2.get("methods", []) or []:
                                if m2 == member:
                                    kind = "Method"
                                    line1 = l2
                                    found_cls = _cls
                                    break
                            if found_cls:
                                meta = (idx2.get("method_params", {}) or {}).get((found_cls, member)) or {}
                                plist = list(meta.get("params", []) or [])
                                if meta.get("vararg"):
                                    plist.append("*" + str(meta.get("vararg")))
                                if meta.get("kwvar"):
                                    plist.append("**" + str(meta.get("kwvar")))
                                sig_txt = f"({', '.join(str(p) for p in plist)})"
                        if kind and line1 is not None:
                            if sig_txt and kind in ("Function", "Method"):
                                md = f"{kind} `{member}{sig_txt}` — module `{mod}` (line {line1})"
                            else:
                                md = f"{kind} `{member}` — module `{mod}` (line {line1})"
            if not md:
                tok = self._token_at(uri, line0, ch0)
                if tok:
                    name = tok[0]
                    kind = None
                    line1 = None
                    if name in index.get("functions", {}):
                        kind = "Function"; line1 = index["functions"][name]
                    elif name in index.get("classes", {}):
                        kind = "Class"; line1 = index["classes"][name]
                    elif name in index.get("imports", {}):
                        bind = (index.get("import_bindings", {}) or {}).get(name)
                        if isinstance(bind, dict):
                            mod = str(bind.get("module", ""))+""
                            if bind.get("orig"):
                                md = f"Import `{name}` from `{mod}` as `{bind.get('orig')}`"
                            else:
                                md = f"Module alias `{name}` — `{mod}`"
                    if not md and kind and line1 is not None:
                        # Add signature where available
                        sig_txt = ""
                        if kind == "Function":
                            meta = (index.get("fn_params", {}) or {}).get(name) or {}
                            plist = list(meta.get("params", []) or [])
                            if meta.get("vararg"):
                                plist.append("*" + str(meta.get("vararg")))
                            if meta.get("kwvar"):
                                plist.append("**" + str(meta.get("kwvar")))
                            sig_txt = f"({', '.join(str(p) for p in plist)})"
                        elif kind == "Method":
                            found_cls = None
                            for (_cls, m2, _l2) in index.get("methods", []) or []:
                                if m2 == name:
                                    found_cls = _cls
                                    break
                            if found_cls:
                                meta = (index.get("method_params", {}) or {}).get((found_cls, name)) or {}
                                plist = list(meta.get("params", []) or [])
                                if meta.get("vararg"):
                                    plist.append("*" + str(meta.get("vararg")))
                                if meta.get("kwvar"):
                                    plist.append("**" + str(meta.get("kwvar")))
                                sig_txt = f"({', '.join(str(p) for p in plist)})"
                        if sig_txt and kind in ("Function", "Method"):
                            md = f"{kind} `{name}{sig_txt}` (line {line1})"
                        else:
                            md = f"{kind} `{name}` (line {line1})"
            rng = _make_lsp_range(text, target_line1)
            self.respond(req_id, {"contents": {"kind": "markdown", "value": md}, "range": rng})
            return True
        except Exception as e:
            _debug(f"hover error: {e}")
            return False

    def _handle_folding_range(self, req_id: Any, params: Dict[str, Any]) -> bool:
        """Return folding ranges for functions, classes, blocks, and import groups."""
        try:
            td = params.get("textDocument", {}) if isinstance(params, dict) else {}
            uri = td.get("uri") if isinstance(td, dict) else None
            if not isinstance(uri, str):
                self.respond(req_id, [])
                return True

            text = self.docs.get(uri, "")
            ranges: List[Dict[str, Any]] = []

            try:
                from .lexer import Lexer
                from .parser import Parser
                from .ast_nodes import Block, FuncDef, ClassDef, If, While, For, TryExcept, With, ImportStmt, FromImportStmt

                prog: Block = Parser(Lexer(text).lex()).parse()

                def add_range(start1: int, end1: int, kind: str = "region") -> None:
                    """Add a folding range if it spans multiple lines."""
                    if end1 > start1:
                        ranges.append({
                            "startLine": start1 - 1,  # LSP uses 0-based
                            "endLine": end1 - 1,
                            "kind": kind
                        })

                def process_block(block: Any) -> None:
                    """Recursively process statements to find foldable regions."""
                    if not isinstance(block, Block):
                        return

                    statements = getattr(block, 'statements', []) or []

                    # Group consecutive imports
                    import_start = None
                    import_end = None

                    for st in statements:
                        st_line = int(getattr(st, 'line', 0) or 0)

                        # Track import groups
                        if isinstance(st, (ImportStmt, FromImportStmt)):
                            if import_start is None:
                                import_start = st_line
                            import_end = st_line
                        else:
                            # End of import group
                            if import_start is not None and import_end is not None:
                                add_range(import_start, import_end, kind="imports")
                            import_start = None
                            import_end = None

                        # Functions
                        if isinstance(st, FuncDef):
                            start1 = st_line
                            end1 = self._compute_block_end_line(getattr(st, 'body', None), start1)
                            add_range(start1, end1)
                            # Recurse into function body
                            process_block(getattr(st, 'body', None))

                        # Classes
                        elif isinstance(st, ClassDef):
                            start1 = st_line
                            end1 = self._compute_block_end_line(getattr(st, 'body', None), start1)
                            add_range(start1, end1)
                            # Recurse into class body
                            process_block(getattr(st, 'body', None))

                        # If statements
                        elif isinstance(st, If):
                            # Then branch
                            start1 = st_line
                            end1 = self._compute_block_end_line(st.then_branch, start1)
                            add_range(start1, end1)
                            process_block(st.then_branch)

                            # Elif branches
                            for (_cond, blk) in (getattr(st, 'elifs', []) or []):
                                # Find the line of the elif (approximate as block start)
                                if blk and isinstance(blk, Block):
                                    elif_stmts = getattr(blk, 'statements', []) or []
                                    if elif_stmts:
                                        elif_start = int(getattr(elif_stmts[0], 'line', 0) or 0)
                                        elif_end = self._compute_block_end_line(blk, elif_start)
                                        if elif_start > 0:
                                            add_range(elif_start - 1, elif_end)  # -1 to include elif keyword
                                        process_block(blk)

                            # Else branch
                            if getattr(st, 'else_branch', None):
                                else_blk = st.else_branch
                                if isinstance(else_blk, Block):
                                    else_stmts = getattr(else_blk, 'statements', []) or []
                                    if else_stmts:
                                        else_start = int(getattr(else_stmts[0], 'line', 0) or 0)
                                        else_end = self._compute_block_end_line(else_blk, else_start)
                                        if else_start > 0:
                                            add_range(else_start - 1, else_end)  # -1 to include else keyword
                                        process_block(else_blk)

                        # While loops
                        elif isinstance(st, While):
                            start1 = st_line
                            end1 = self._compute_block_end_line(st.body, start1)
                            add_range(start1, end1)
                            process_block(st.body)

                        # For loops
                        elif isinstance(st, For):
                            start1 = st_line
                            end1 = self._compute_block_end_line(st.body, start1)
                            add_range(start1, end1)
                            process_block(st.body)

                        # With statements
                        elif isinstance(st, With):
                            start1 = st_line
                            end1 = self._compute_block_end_line(st.body, start1)
                            add_range(start1, end1)
                            process_block(st.body)

                        # Try-except
                        elif isinstance(st, TryExcept):
                            # Try block
                            start1 = st_line
                            end1 = self._compute_block_end_line(st.try_block, start1)
                            add_range(start1, end1)
                            process_block(st.try_block)

                            # Except handlers
                            for (_tname, _vname, blk) in (getattr(st, 'handlers', []) or []):
                                if blk and isinstance(blk, Block):
                                    handler_stmts = getattr(blk, 'statements', []) or []
                                    if handler_stmts:
                                        handler_start = int(getattr(handler_stmts[0], 'line', 0) or 0)
                                        handler_end = self._compute_block_end_line(blk, handler_start)
                                        if handler_start > 0:
                                            add_range(handler_start - 1, handler_end)
                                        process_block(blk)

                            # Else block
                            if getattr(st, 'else_block', None):
                                else_blk = st.else_block
                                if isinstance(else_blk, Block):
                                    else_stmts = getattr(else_blk, 'statements', []) or []
                                    if else_stmts:
                                        else_start = int(getattr(else_stmts[0], 'line', 0) or 0)
                                        else_end = self._compute_block_end_line(else_blk, else_start)
                                        if else_start > 0:
                                            add_range(else_start - 1, else_end)
                                        process_block(else_blk)

                            # Finally block
                            if getattr(st, 'finally_block', None):
                                finally_blk = st.finally_block
                                if isinstance(finally_blk, Block):
                                    finally_stmts = getattr(finally_blk, 'statements', []) or []
                                    if finally_stmts:
                                        finally_start = int(getattr(finally_stmts[0], 'line', 0) or 0)
                                        finally_end = self._compute_block_end_line(finally_blk, finally_start)
                                        if finally_start > 0:
                                            add_range(finally_start - 1, finally_end)
                                        process_block(finally_blk)

                    # Handle trailing import group
                    if import_start is not None and import_end is not None:
                        add_range(import_start, import_end, kind="imports")

                # Process the entire program
                process_block(prog)

            except Exception as e:
                _debug(f"folding range parse error: {e}")

            self.respond(req_id, ranges)
            return True
        except Exception as e:
            _debug(f"folding range error: {e}")
            self.respond(req_id, [])
            return True

    def _handle_semantic_tokens_range(self, req_id: Any, params: Dict[str, Any]) -> bool:
        """Generate semantic tokens for a specific range (e.g., visible area)."""
        try:
            td = params.get("textDocument", {}) if isinstance(params, dict) else {}
            uri = td.get("uri") if isinstance(td, dict) else None
            range_param = params.get("range", {}) if isinstance(params, dict) else {}

            if not isinstance(uri, str) or not isinstance(range_param, dict):
                self.respond(req_id, {"data": []})
                return True

            # Extract range boundaries
            start = range_param.get("start", {}) if isinstance(range_param, dict) else {}
            end = range_param.get("end", {}) if isinstance(range_param, dict) else {}
            start_line = start.get("line", 0) if isinstance(start, dict) else 0
            end_line = end.get("line", 0) if isinstance(end, dict) else 0

            text = self.docs.get(uri, "")
            if not text:
                self.respond(req_id, {"data": []})
                return True

            # Generate tokens for the full document, then filter to range
            # (More efficient than re-lexing just the range since we need symbol context)
            full_tokens = self._generate_semantic_tokens(uri, text)

            # Filter tokens to only those within the requested range
            filtered_data = []
            i = 0
            while i < len(full_tokens):
                if i == 0:
                    line = full_tokens[i]
                else:
                    # Reconstruct absolute line from deltas
                    line = full_tokens[i]
                    for j in range(0, i, 5):
                        if full_tokens[j] != 0:  # Delta line is non-zero
                            line += full_tokens[j]

                # Include tokens in range [start_line, end_line]
                if start_line <= line <= end_line:
                    filtered_data.extend(full_tokens[i:i+5])

                i += 5

            self.respond(req_id, {"data": filtered_data})
            return True

        except Exception as e:
            _debug(f"semantic tokens range error: {e}")
            self.respond(req_id, {"data": []})
            return True

    def _handle_semantic_tokens_full(self, req_id: Any, params: Dict[str, Any]) -> bool:
        """Generate semantic tokens for the entire document."""
        try:
            td = params.get("textDocument", {}) if isinstance(params, dict) else {}
            uri = td.get("uri") if isinstance(td, dict) else None

            if not isinstance(uri, str):
                self.respond(req_id, {"data": []})
                return True

            text = self.docs.get(uri, "")
            if not text:
                self.respond(req_id, {"data": []})
                return True

            data = self._generate_semantic_tokens(uri, text)
            self.respond(req_id, {"data": data})
            return True

        except Exception as e:
            _debug(f"semantic tokens error: {e}")
            self.respond(req_id, {"data": []})
            return True

    def _generate_semantic_tokens(self, uri: str, text: str) -> List[int]:
        """Core logic to generate semantic tokens from document text."""
        try:

            # Token type indices (must match the legend in capabilities)
            TOKEN_TYPES = {
                "namespace": 0, "class": 1, "enum": 2, "interface": 3,
                "struct": 4, "typeParameter": 5, "type": 6, "parameter": 7,
                "variable": 8, "property": 9, "enumMember": 10, "decorator": 11,
                "event": 12, "function": 13, "method": 14, "macro": 15,
                "label": 16, "comment": 17, "string": 18, "keyword": 19,
                "number": 20, "regexp": 21, "operator": 22
            }

            # Token modifiers (bit flags)
            TOKEN_MODIFIERS = {
                "declaration": 1 << 0,
                "definition": 1 << 1,
                "readonly": 1 << 2,
                "static": 1 << 3,
                "deprecated": 1 << 4,
                "abstract": 1 << 5,
                "async": 1 << 6,
                "modification": 1 << 7,
                "documentation": 1 << 8,
                "defaultLibrary": 1 << 9
            }

            # Get symbol information
            symbols, _ = self._index_symbols_for_file(_uri_to_path(uri))
            functions = symbols.get("functions", {})
            classes = symbols.get("classes", {})
            methods = symbols.get("methods", [])
            imports = symbols.get("imports", {})
            fn_params = symbols.get("fn_params", {})
            method_params = symbols.get("method_params", {})

            # Collect all tokens with their semantic information
            # Format: (line0, char0, length, tokenType, tokenModifiers)
            semantic_tokens: List[Tuple[int, int, int, int, int]] = []

            try:
                from .lexer import Lexer
                from .tokens import TokenType

                toks = Lexer(text).lex()

                for tok in toks:
                    tok_type = getattr(tok, 'type', None)
                    lexeme = str(getattr(tok, 'lexeme', ''))
                    line0 = int(getattr(tok, 'line', 1) or 1) - 1
                    col0 = max(0, int(getattr(tok, 'column', 1)) - 1)
                    length = len(lexeme)

                    # Determine semantic token type and modifiers
                    token_type_idx = None
                    modifiers = 0

                    if tok_type == TokenType.IDENT:
                        # Check if it's a known symbol
                        if lexeme in functions:
                            token_type_idx = TOKEN_TYPES["function"]
                            if functions[lexeme] == line0 + 1:  # Definition line
                                modifiers |= TOKEN_MODIFIERS["definition"]
                        elif lexeme in classes:
                            token_type_idx = TOKEN_TYPES["class"]
                            if classes[lexeme] == line0 + 1:  # Definition line
                                modifiers |= TOKEN_MODIFIERS["definition"]
                        elif lexeme in imports:
                            token_type_idx = TOKEN_TYPES["namespace"]
                            if imports[lexeme] == line0 + 1:  # Import line
                                modifiers |= TOKEN_MODIFIERS["declaration"]
                        else:
                            # Check if it's a method
                            is_method = False
                            for class_name, method_name, method_line in methods:
                                if method_name == lexeme:
                                    token_type_idx = TOKEN_TYPES["method"]
                                    if method_line == line0 + 1:  # Definition line
                                        modifiers |= TOKEN_MODIFIERS["definition"]
                                    is_method = True
                                    break

                            if not is_method:
                                # Check if it's a parameter
                                is_param = False
                                for func_name, param_info in fn_params.items():
                                    if lexeme in param_info.get("params", []):
                                        token_type_idx = TOKEN_TYPES["parameter"]
                                        modifiers |= TOKEN_MODIFIERS["declaration"]
                                        is_param = True
                                        break

                                if not is_param:
                                    # Check method parameters
                                    for (class_name, method_name), param_info in method_params.items():
                                        if lexeme in param_info.get("params", []):
                                            token_type_idx = TOKEN_TYPES["parameter"]
                                            modifiers |= TOKEN_MODIFIERS["declaration"]
                                            is_param = True
                                            break

                                if not is_param:
                                    # Default to variable
                                    token_type_idx = TOKEN_TYPES["variable"]

                    # Check if it's a keyword token (DEF, IF, WHILE, etc.)
                    elif tok_type in (TokenType.DEF, TokenType.RETURN, TokenType.IF, TokenType.ELIF,
                                     TokenType.ELSE, TokenType.WHILE, TokenType.FOR, TokenType.IN,
                                     TokenType.BREAK, TokenType.CONTINUE, TokenType.PASS,
                                     TokenType.ASSERT, TokenType.RAISE, TokenType.TRY,
                                     TokenType.EXCEPT, TokenType.FINALLY, TokenType.IMPORT,
                                     TokenType.FROM, TokenType.AS, TokenType.CLASS, TokenType.WITH,
                                     TokenType.MATCH, TokenType.CASE):
                        token_type_idx = TOKEN_TYPES["keyword"]

                    elif tok_type in (TokenType.STRING, TokenType.ISTRING):
                        token_type_idx = TOKEN_TYPES["string"]

                    elif tok_type == TokenType.NUMBER:
                        token_type_idx = TOKEN_TYPES["number"]

                    elif tok_type in (TokenType.TRUE, TokenType.FALSE, TokenType.NULL):
                        token_type_idx = TOKEN_TYPES["keyword"]  # Treat literals as keywords

                    elif tok_type in (TokenType.PLUS, TokenType.MINUS, TokenType.STAR, TokenType.SLASH,
                                     TokenType.SLASH2, TokenType.PERCENT, TokenType.POW,
                                     TokenType.EQEQ, TokenType.BANGEQ, TokenType.LT, TokenType.LTE,
                                     TokenType.GT, TokenType.GTE, TokenType.PLUSEQ, TokenType.MINUSEQ,
                                     TokenType.STAREQ, TokenType.SLASHEQ, TokenType.SLASH2EQ,
                                     TokenType.PERCENTEQ, TokenType.POWEQ):
                        token_type_idx = TOKEN_TYPES["operator"]

                    # Add token if we determined a type
                    if token_type_idx is not None:
                        semantic_tokens.append((line0, col0, length, token_type_idx, modifiers))

            except Exception as e:
                _debug(f"semantic tokens lexing error: {e}")

            # Sort tokens by position (line, then column)
            semantic_tokens.sort(key=lambda t: (t[0], t[1]))

            # Encode as delta-encoded array per LSP spec
            # Each token is 5 integers: deltaLine, deltaStart, length, tokenType, tokenModifiers
            data: List[int] = []
            prev_line = 0
            prev_start = 0

            for line0, col0, length, token_type_idx, modifiers in semantic_tokens:
                # Delta encoding
                delta_line = line0 - prev_line
                delta_start = col0 - prev_start if delta_line == 0 else col0

                data.extend([delta_line, delta_start, length, token_type_idx, modifiers])

                prev_line = line0
                prev_start = col0

            return data

        except Exception as e:
            _debug(f"_generate_semantic_tokens error: {e}")
            return []

    def _handle_signature_help(self, req_id: Any, params: Dict[str, Any]) -> bool:
        try:
            td = params.get("textDocument", {}) if isinstance(params, dict) else {}
            uri = td.get("uri") if isinstance(td, dict) else None
            pos = params.get("position", {}) if isinstance(params, dict) else {}
            line0 = pos.get("line") if isinstance(pos, dict) else None
            ch0 = pos.get("character") if isinstance(pos, dict) else None
            if not (isinstance(uri, str) and isinstance(line0, int) and isinstance(ch0, int)):
                self.respond(req_id, {"signatures": [], "activeSignature": 0, "activeParameter": 0})
                return True
            call = self._locate_call_at(uri, line0, ch0)
            if not call or not call.get("name"):
                self.respond(req_id, {"signatures": [], "activeSignature": 0, "activeParameter": 0})
                return True
            target_name = str(call.get("name"))
            active_param = int(call.get("commas", 0) or 0)
            def mk_sig(label: str, params_list: List[str]) -> Dict[str, Any]:
                return {
                    "label": f"{label}({', '.join(params_list)})",
                    "parameters": [{"label": p} for p in params_list],
                }
            sigs: List[Dict[str, Any]] = []
            for meta in self._resolve_callable_meta(uri, target_name):
                sigs.append(mk_sig(meta["label"], meta["params"]))
            self.respond(req_id, {"signatures": sigs, "activeSignature": 0, "activeParameter": active_param})
            return True
        except Exception as e:
            _debug(f"signatureHelp error: {e}")
            self.respond(req_id, {"signatures": [], "activeSignature": 0, "activeParameter": 0})
            return True
    # --- Main loop ---
    def run(self) -> None:
        while True:
            msg = _read_message(self.stdin)
            if msg is None:
                # EOF or bad message -> exit
                return
            try:
                method = msg.get("method")
                req_id = msg.get("id")
                params = msg.get("params")
            except Exception:
                method, req_id, params = None, None, None
            # Normalize params to a dict to avoid Optional member access diagnostics
            if not isinstance(params, dict):
                params = {}

            if method == "initialize":
                # Advertise Full sync to avoid handling incremental changes
                caps = {
                    "capabilities": {
                        "textDocumentSync": {
                            "openClose": True,
                            "change": 1,  # Full
                            "save": {"includeText": True},
                        },
                        # Phase 1: basic hover
                        "hoverProvider": True,
                        # Completion (MVP)
                        "completionProvider": {"triggerCharacters": ["."]},
                        # Signature help (MVP)
                        "signatureHelpProvider": {"triggerCharacters": ["(", ","]},
                        # References and highlights (MVP)
                        "referencesProvider": True,
                        "documentHighlightProvider": True,
                        # Quick fixes: disable-next and auto-fix when available
                        "codeActionProvider": {
                            "resolveProvider": False,
                            "codeActionKinds": ["quickfix"],
                        },
                        # Navigation and symbols (basic)
                        "definitionProvider": True,
                        "documentSymbolProvider": True,
                        # Workspace-wide symbol search (scoped to open docs for now)
                        "workspaceSymbolProvider": True,
                        # Folding ranges for code blocks
                        "foldingRangeProvider": True,
                        # Rename support with prepareRename
                        "renameProvider": {"prepareProvider": True},
                        # Call hierarchy for analyzing function calls
                        "callHierarchyProvider": True,
                        # Semantic tokens for semantic syntax highlighting
                        "semanticTokensProvider": {
                            "legend": {
                                "tokenTypes": [
                                    "namespace", "class", "enum", "interface",
                                    "struct", "typeParameter", "type", "parameter",
                                    "variable", "property", "enumMember", "decorator",
                                    "event", "function", "method", "macro",
                                    "label", "comment", "string", "keyword",
                                    "number", "regexp", "operator"
                                ],
                                "tokenModifiers": [
                                    "declaration", "definition", "readonly", "static",
                                    "deprecated", "abstract", "async", "modification",
                                    "documentation", "defaultLibrary"
                                ]
                            },
                            "range": True,   # Support range requests for large files
                            "full": True     # Support full document
                        },
                        # Progress reporting support
                        "window": {
                            "workDoneProgress": True
                        },
                        # Execute command for cache management
                        "executeCommandProvider": {
                            "commands": [
                                "el.clearCache",
                                "el.cacheStats",
                                "el.rebuildIndex"
                            ]
                        },
                    },
                    "serverInfo": {"name": "el-lsp", "version": self._load_server_version()},
                }
                # Capture workspace roots from initialize params
                try:
                    roots: List[str] = []
                    # rootUri or rootPath
                    root_uri = params.get("rootUri") if isinstance(params, dict) else None
                    if isinstance(root_uri, str) and root_uri:
                        rp = _uri_to_path(root_uri)
                        if isinstance(rp, str) and rp:
                            roots.append(rp)
                    root_path = params.get("rootPath") if isinstance(params, dict) else None
                    if isinstance(root_path, str) and root_path:
                        roots.append(root_path)
                    # workspaceFolders: [{uri, name}]
                    wsf = params.get("workspaceFolders") if isinstance(params, dict) else None
                    if isinstance(wsf, list):
                        for it in wsf:
                            try:
                                if isinstance(it, dict) and isinstance(it.get("uri"), str):
                                    roots.append(_uri_to_path(it["uri"]))
                            except Exception:
                                continue
                    # Dedup and keep only existing directories
                    norm = []
                    seen = set()
                    for r in roots:
                        try:
                            rr = os.path.abspath(r)
                            if rr not in seen and os.path.isdir(rr):
                                seen.add(rr)
                                norm.append(rr)
                        except Exception:
                            continue
                    self._workspace_roots = norm

                    # Start background workspace indexing if we have roots
                    if self._workspace_roots and self._enable_ws_scan:
                        import threading
                        indexing_thread = threading.Thread(target=self._build_workspace_index, daemon=True)
                        indexing_thread.start()
                        _debug(f"Started background indexing for {len(self._workspace_roots)} workspace root(s)")
                except Exception as e:
                    _debug(f"initialize roots parse error: {e}")
                self.respond(req_id, caps)
                continue
            if method == "initialized":
                # No-op
                continue
            if method == "shutdown":
                self.shutdown_requested = True
                self.respond(req_id, None)
                continue
            if method == "exit":
                # Honor shutdown if requested; otherwise error exit per LSP. Keep it simple: always 0.
                sys.exit(0)

            # Workspace configuration update
            if method == "workspace/didChangeConfiguration":
                try:
                    self._update_config(params)
                    # Re-lint all open documents
                    for u in list(self.docs.keys()):
                        self.lint_and_publish(u)
                except Exception as e:
                    _debug(f"config update error: {e}")
                continue

            # Execute command (cache management)
            if method == "workspace/executeCommand":
                try:
                    command = params.get("command") if isinstance(params, dict) else None
                    result = None

                    if command == "el.clearCache":
                        result = self._clear_cache()
                        _debug(f"Clear cache command executed: {result}")
                    elif command == "el.cacheStats":
                        result = self._get_cache_stats()
                        _debug(f"Cache stats command executed: {result}")
                    elif command == "el.rebuildIndex":
                        result = self._rebuild_index()
                        _debug(f"Rebuild index command executed: {result}")
                    else:
                        result = {"error": f"Unknown command: {command}"}

                    self.respond(req_id, result)
                    continue
                except Exception as e:
                    _debug(f"executeCommand error: {e}")
                    self.respond(req_id, {"error": str(e)})
                    continue

            # Notifications
            if method == "textDocument/didOpen":
                try:
                    doc = params.get("textDocument", {}) if isinstance(params, dict) else {}
                    uri = doc.get("uri") if isinstance(doc, dict) else None
                    text = doc.get("text", "") if isinstance(doc, dict) else ""
                    if isinstance(uri, str):
                        self.docs[uri] = text if isinstance(text, str) else ""
                        self._clear_symbols(uri)
                        self.lint_and_publish(uri)
                except Exception as e:
                    _debug(f"didOpen error: {e}")
                continue
            if method == "textDocument/didChange":
                try:
                    td = params.get("textDocument", {}) if isinstance(params, dict) else {}
                    uri = td.get("uri") if isinstance(td, dict) else None
                    changes = params.get("contentChanges", []) if isinstance(params, dict) else []
                    changes = changes or []
                    if isinstance(uri, str):
                        # Full sync: take the last change's text
                        new_text = None
                        for ch in changes:
                            if isinstance(ch, dict) and "text" in ch:
                                new_text = ch["text"]
                        if isinstance(new_text, str):
                            self.docs[uri] = new_text
                            self._clear_symbols(uri)
                            self.lint_and_publish(uri)
                except Exception as e:
                    _debug(f"didChange error: {e}")
                continue
            if method == "textDocument/didSave":
                try:
                    td2 = params.get("textDocument", {}) if isinstance(params, dict) else {}
                    uri = td2.get("uri") if isinstance(td2, dict) else None
                    if isinstance(uri, str):
                        text = params.get("text") if isinstance(params, dict) else None
                        if isinstance(text, str):
                            self.docs[uri] = text
                        self._clear_symbols(uri)
                        self.lint_and_publish(uri)
                        # Update workspace index for this file
                        path = _uri_to_path(uri)
                        if path:
                            self._update_workspace_index_for_file(path)
                except Exception as e:
                    _debug(f"didSave error: {e}")
            if method == "workspace/didChangeWatchedFiles":
                # Handle file system changes to keep workspace index up-to-date
                try:
                    changes = params.get("changes", []) if isinstance(params, dict) else []
                    for change in changes:
                        if not isinstance(change, dict):
                            continue
                        uri = change.get("uri")
                        change_type = change.get("type")  # 1=Created, 2=Changed, 3=Deleted
                        if not isinstance(uri, str):
                            continue

                        path = _uri_to_path(uri)
                        if not path or not path.endswith('.el'):
                            continue

                        if change_type == 3:  # Deleted
                            # Remove from workspace index
                            if path in self._workspace_index:
                                del self._workspace_index[path]
                                _debug(f"Removed deleted file from index: {path}")
                            if path in self._file_mtimes:
                                del self._file_mtimes[path]
                        elif change_type in (1, 2):  # Created or Changed
                            # Update workspace index for this file
                            self._update_workspace_index_for_file(path)
                except Exception as e:
                    _debug(f"didChangeWatchedFiles error: {e}")
            if method == "textDocument/didClose":
                try:
                    td3 = params.get("textDocument", {}) if isinstance(params, dict) else {}
                    uri = td3.get("uri") if isinstance(td3, dict) else None
                    if isinstance(uri, str):
                        # Remove document and clear diagnostics
                        self.docs.pop(uri, None)
                        self._clear_symbols(uri)
                        self.notify("textDocument/publishDiagnostics", {"uri": uri, "diagnostics": []})
                except Exception as e:
                    _debug(f"didClose error: {e}")
                continue

            # Hover
            if method == "textDocument/hover":
                handled = self._handle_hover(req_id, params)
                if handled:
                    continue

            # Code actions: quick fixes for diagnostics on the selected line
            if method == "textDocument/codeAction":
                try:
                    td = params.get("textDocument", {}) if isinstance(params, dict) else {}
                    uri = td.get("uri") if isinstance(td, dict) else None
                    rng = params.get("range", {}) if isinstance(params, dict) else {}
                    start = rng.get("start", {}) if isinstance(rng, dict) else {}
                    line0 = start.get("line") if isinstance(start, dict) else None
                    if not (isinstance(uri, str) and isinstance(line0, int)):
                        self.respond(req_id, [])
                        continue
                    text = self.docs.get(uri, "")
                    from .linter import lint_source, FIXABLE_RULES
                    from .fixer import apply_fixes
                    filename = _uri_to_path(uri)
                    diags = lint_source(text, filename, rules=self.rules)
                    target_line1 = line0 + 1
                    actions: List[Dict[str, Any]] = []
                    # line range for inserting a comment above current line: insert at start of current line
                    insert_pos = {"line": line0, "character": 0}
                    for d in diags:
                        try:
                            dline = int(getattr(d, "line", 0))
                        except Exception:
                            dline = 0
                        if dline != target_line1:
                            continue
                        code = str(getattr(d, "code", ""))
                        if not code:
                            continue
                        # 1) Disable-next quickfix
                        actions.append({
                            "title": f"Disable next: {code}",
                            "kind": "quickfix",
                            "isPreferred": False,
                            "edit": {
                                "changes": {
                                    uri: [{
                                        "range": {"start": insert_pos, "end": insert_pos},
                                        "newText": f"# ellint: disable-next={code}\n",
                                    }]
                                }
                            }
                        })
                        # 2) Auto-fix for this rule (if available): replace whole document if changed
                        if code in FIXABLE_RULES:
                            try:
                                new_src, changed = apply_fixes(text, rules=[code])
                            except Exception as _e:  # pragma: no cover - defensive
                                _debug(f"apply_fixes error: {_e}")
                                new_src, changed = text, False
                            # Compute full-range
                            try:
                                lines = text.splitlines()
                                end_line0 = max(0, len(lines) - 1)
                                end_char = len(lines[end_line0]) if lines else 0
                            except Exception:
                                end_line0, end_char = 0, 0
                            action_fix: Dict[str, Any] = {
                                "title": f"Apply auto-fix for {code}",
                                "kind": "quickfix",
                            }
                            if changed and isinstance(new_src, str):
                                action_fix["edit"] = {
                                    "changes": {
                                        uri: [{
                                            "range": {"start": {"line": 0, "character": 0}, "end": {"line": end_line0, "character": end_char}},
                                            "newText": new_src,
                                        }]
                                    }
                                }
                            else:
                                # Advertise but mark disabled when no change
                                action_fix["disabled"] = {"reason": "No changes for this rule"}
                            actions.append(action_fix)
                    # Global fix-all (safe) for the whole file
                    try:
                        new_all, changed_all = apply_fixes(text)
                    except Exception as _e:
                        _debug(f"apply_fixes(all) error: {_e}")
                        new_all, changed_all = text, False
                    if changed_all and isinstance(new_all, str):
                        try:
                            lines = text.splitlines()
                            end_line0 = max(0, len(lines) - 1)
                            end_char = len(lines[end_line0]) if lines else 0
                        except Exception:
                            end_line0, end_char = 0, 0
                        actions.append({
                            "title": "Fix all safe (file)",
                            "kind": "quickfix",
                            "isPreferred": True,
                            "edit": {
                                "changes": {
                                    uri: [{
                                        "range": {"start": {"line": 0, "character": 0}, "end": {"line": end_line0, "character": end_char}},
                                        "newText": new_all,
                                    }]
                                }
                            }
                        })
                    self.respond(req_id, actions)
                    continue
                except Exception as e:
                    _debug(f"codeAction error: {e}")
                    self.respond(req_id, [])
                    continue

            # Definition: go to function/class/method/import definitions (basic)
            if method == "textDocument/definition":
                try:
                    td = params.get("textDocument", {}) if isinstance(params, dict) else {}
                    uri = td.get("uri") if isinstance(td, dict) else None
                    pos = params.get("position", {}) if isinstance(params, dict) else {}
                    line0 = pos.get("line") if isinstance(pos, dict) else None
                    ch0 = pos.get("character") if isinstance(pos, dict) else None
                    if not (isinstance(uri, str) and isinstance(line0, int) and isinstance(ch0, int)):
                        self.respond(req_id, None)
                        continue
                    tok = self._token_at(uri, line0, ch0)
                    if not tok:
                        self.respond(req_id, None)
                        continue
                    name = tok[0]
                    index = self._index_symbols(uri)
                    text_str = str(self.docs.get(uri, ""))
                    def loc_for_line(l1: int) -> Dict[str, Any]:
                        rng = _make_lsp_range(text_str, l1)
                        return {"uri": uri, "range": rng}
                    # Prefer function, then class, then import; methods by name if unique
                    if name in index.get("functions", {}):
                        self.respond(req_id, loc_for_line(index["functions"][name]))
                        continue
                    if name in index.get("classes", {}):
                        self.respond(req_id, loc_for_line(index["classes"][name]))
                        continue
                    if name in index.get("imports", {}):
                        self.respond(req_id, loc_for_line(index["imports"][name]))
                        continue
                    # Find method by name (first match)
                    for (cls, m, l1) in index.get("methods", []) or []:
                        if m == name:
                            self.respond(req_id, loc_for_line(l1))
                            break
                    else:
                        # Cross-file: resolve from-import and import-alias bindings (best-effort)
                        try:
                            bind = (index.get("import_bindings", {}) or {}).get(name)
                            if isinstance(bind, dict):
                                mod = str(bind.get("module", ""))
                                orig_val = bind.get("orig", "")
                                orig = str(orig_val) if orig_val else name
                                rel = int(bind.get("rel", 0) or 0)
                                cur_path = _uri_to_path(uri)
                                cur_dir = os.path.dirname(cur_path)
                                mod_file = self._resolve_module_file(mod, cur_dir, rel)
                                if isinstance(mod_file, str) and os.path.isfile(mod_file):
                                    idx2, text2 = self._index_symbols_for_file(mod_file)
                                    def loc2(l1: int) -> Dict[str, Any]:
                                        return {"uri": _path_to_uri(str(mod_file)), "range": _make_lsp_range(text2, l1)}
                                    # If plain import alias or top-level package, jump to module start (line 1)
                                    if not orig_val:
                                        self.respond(req_id, loc2(1))
                                        continue
                                    if orig in idx2.get("functions", {}):
                                        self.respond(req_id, loc2(idx2["functions"][orig]))
                                        continue
                                    if orig in idx2.get("classes", {}):
                                        self.respond(req_id, loc2(idx2["classes"][orig]))
                                        continue
                                    for (_cls, m2, l2) in idx2.get("methods", []) or []:
                                        if m2 == orig:
                                            self.respond(req_id, loc2(l2))
                                            break
                                    else:
                                        self.respond(req_id, None)
                                        continue
                            # Attribute cases:
                            # 1) Local class method: base.attr where base is a class defined in this file
                            attr = self._attribute_at(uri, line0, ch0)
                            if attr:
                                base, member = attr
                                # Local class method
                                if base in (index.get("classes", {}) or {}):
                                    for (cls, m2, l2) in index.get("methods", []) or []:
                                        if cls == base and m2 == member:
                                            self.respond(req_id, loc_for_line(l2))
                                            break
                                    else:
                                        # If member equals the class name, jump to class def
                                        if member == base:
                                            cls_line = (index.get("classes", {}) or {}).get(base)
                                            if isinstance(cls_line, int):
                                                self.respond(req_id, loc_for_line(cls_line))
                                            else:
                                                self.respond(req_id, None)
                                        else:
                                            self.respond(req_id, None)
                                    continue
                                # 2) Imported binding base (with possible multi-hop chain m.sub.Foo)
                                if base in index.get("imports", {}):
                                    import_uri, import_line = index["imports"][base]
                                    # Check for multi-hop chains like m.sub.Foo
                                    chain = self._attribute_chain_at(uri, line0, ch0)
                                    def loc2(l1: int) -> Dict[str, Any]:
                                        mod_file_str = _uri_to_path(import_uri)
                                        text2 = ""
                                        if os.path.isfile(mod_file_str):
                                            try:
                                                with open(mod_file_str, "r", encoding="utf-8", errors="replace") as f:
                                                    text2 = f.read()
                                            except Exception:
                                                pass
                                        return {"uri": import_uri, "range": _make_lsp_range(text2, l1)}
                                    if not chain or len(chain) <= 1:
                                        # Simple case: jump to import
                                        self.respond(req_id, loc2(import_line))
                                        continue
                                    # Multi-hop chain: resolve in imported module
                                    try:
                                        idx2 = self._index_symbols(import_uri)
                                        # chain[0] is the base (already the import), chain[1:] is the path
                                        orig = chain[1]  # First member after base
                                        if len(chain) == 2:
                                            # Single member: e.g., m.sub or m.Class
                                            if orig in idx2.get("functions", {}):
                                                self.respond(req_id, loc2(idx2["functions"][orig]))
                                                continue
                                            if orig in idx2.get("classes", {}):
                                                self.respond(req_id, loc2(idx2["classes"][orig]))
                                                continue
                                            for (_cls, m2, l2) in idx2.get("methods", []) or []:
                                                if m2 == orig:
                                                    self.respond(req_id, loc2(l2))
                                                    break
                                            else:
                                                self.respond(req_id, None)
                                                continue
                                        else:
                                            # Multi-level: e.g., m.sub.Class.method
                                            # chain[1] should be a class or submodule
                                            target = chain[-1]  # Final member
                                            if orig in (idx2.get("classes", {}) or {}):
                                                # Look for method inside that class
                                                for (_cls, m2, l2) in idx2.get("methods", []) or []:
                                                    if _cls == orig and m2 == target:
                                                        self.respond(req_id, loc2(l2))
                                                        break
                                                else:
                                                    # Fallback: jump to the class itself if member not found
                                                    self.respond(req_id, loc2((idx2.get("classes", {}) or {}).get(orig, 1)))
                                                continue
                                            # If orig is not a class, fall back to resolving target as a top-level symbol
                                            if target in idx2.get("functions", {}):
                                                self.respond(req_id, loc2(idx2["functions"][target]))
                                                continue
                                            if target in idx2.get("classes", {}):
                                                self.respond(req_id, loc2(idx2["classes"][target]))
                                                continue
                                            for (_cls, m2, l2) in idx2.get("methods", []) or []:
                                                if m2 == target:
                                                    self.respond(req_id, loc2(l2))
                                                    break
                                            else:
                                                self.respond(req_id, None)
                                                continue
                                    except Exception as _e:
                                        _debug(f"multi-hop chain resolution error: {_e}")
                                        self.respond(req_id, None)
                                        continue
                        except Exception as _e:
                            _debug(f"cross-file definition error: {_e}")
                            self.respond(req_id, None)
                            continue
                    continue
                except Exception as e:
                    _debug(f"definition error: {e}")
                    self.respond(req_id, None)
                    continue

            # Document symbols: top-level functions/classes/methods/imports (flat)
            if method == "textDocument/documentSymbol":
                try:
                    td = params.get("textDocument", {}) if isinstance(params, dict) else {}
                    uri = td.get("uri") if isinstance(td, dict) else None
                    if not isinstance(uri, str):
                        self.respond(req_id, [])
                        continue
                    index = self._index_symbols(uri)
                    text_str = str(self.docs.get(uri, ""))
                    syms: List[Dict[str, Any]] = []
                    # LSP SymbolKind: 5=Class, 6=Method, 12=Function, 2=Module, 13=Variable
                    def mk(name: str, kind: int, line1: int, container: Optional[str] = None) -> Dict[str, Any]:
                        return {
                            "name": name,
                            "kind": kind,
                            "location": {"uri": uri, "range": _make_lsp_range(text_str, line1)},
                            **({"containerName": container} if container else {}),
                        }
                    for n, l1 in sorted(index.get("classes", {}).items()):
                        syms.append(mk(n, 5, l1))
                    for n, l1 in sorted(index.get("functions", {}).items()):
                        syms.append(mk(n, 12, l1))
                    for (cls, m, l1) in sorted(index.get("methods", [])):
                        syms.append(mk(m, 6, l1, container=cls))
                    for n, l1 in sorted(index.get("imports", {}).items()):
                        syms.append(mk(n, 2, l1))
                    self.respond(req_id, syms)
                    continue
                except Exception as e:
                    _debug(f"documentSymbol error: {e}")
                    self.respond(req_id, [])
                    continue

            # Workspace symbols: search across open documents and workspace index
            if method == "workspace/symbol":
                try:
                    query = params.get("query") if isinstance(params, dict) else None
                    q = str(query or "").strip()
                    if not q:
                        self.respond(req_id, [])
                        continue
                    ql = q.lower()
                    out_syms: List[Dict[str, Any]] = []

                    # First, search open documents (always fastest)
                    for uri, text in list(self.docs.items()):
                        try:
                            index = self._index_symbols(uri)
                            text_str = str(text)
                            def push_ws(name: str, kind: int, line1: int, container: Optional[str] = None) -> None:
                                if ql in name.lower():
                                    item: Dict[str, Any] = {
                                        "name": name,
                                        "kind": kind,
                                        "location": {"uri": uri, "range": _make_lsp_range(text_str, line1)},
                                    }
                                    if container:
                                        item["containerName"] = container
                                    out_syms.append(item)
                            for n, l1 in (index.get("classes", {}) or {}).items():
                                push_ws(n, 5, l1)
                            for n, l1 in (index.get("functions", {}) or {}).items():
                                push_ws(n, 12, l1)
                            for (cls, m, l1) in (index.get("methods", []) or []):
                                push_ws(m, 6, l1, container=cls)
                            for n, l1 in (index.get("imports", {}) or {}).items():
                                push_ws(n, 2, l1)
                        except Exception:
                            continue

                    # If workspace index is ready, query it (much faster than walking filesystem)
                    if self._workspace_index_ready:
                        workspace_results = self._query_workspace_index(q)
                        # Filter out duplicates from open documents
                        open_uris = set(self.docs.keys())
                        for result in workspace_results:
                            result_uri = result.get("location", {}).get("uri", "")
                            if result_uri not in open_uris:
                                out_syms.append(result)
                    else:
                        # Fallback to old behavior: scan workspace on-demand (for backward compatibility)
                        try:
                            if self._enable_ws_scan and self._workspace_roots and len(self._ws_indexed_paths) < int(self._ws_symbol_max):
                                budget = int(self._ws_symbol_max) - len(self._ws_indexed_paths)
                                for root in list(self._workspace_roots):
                                    if budget <= 0:
                                        break
                                    for dirpath, _dirnames, filenames in os.walk(root):
                                        if budget <= 0:
                                            break
                                        for fn in filenames:
                                            if budget <= 0:
                                                break
                                            if not fn.endswith('.el'):
                                                continue
                                            p = os.path.abspath(os.path.join(dirpath, fn))
                                            if p in self._ws_indexed_paths:
                                                continue
                                            # Index and push matches
                                            idx2, text2 = self._index_symbols_for_file(p)
                                            text2s = str(text2)
                                            def push2(name: str, kind: int, line1: int, container: Optional[str] = None) -> None:
                                                if ql in name.lower():
                                                    item: Dict[str, Any] = {
                                                        "name": name,
                                                        "kind": kind,
                                                        "location": {"uri": _path_to_uri(p), "range": _make_lsp_range(text2s, line1)},
                                                    }
                                                    if container:
                                                        item["containerName"] = container
                                                    out_syms.append(item)
                                            for n, l1 in (idx2.get("classes", {}) or {}).items():
                                                push2(n, 5, l1)
                                            for n, l1 in (idx2.get("functions", {}) or {}).items():
                                                push2(n, 12, l1)
                                            for (cls, m, l1) in (idx2.get("methods", []) or []):
                                                push2(m, 6, l1, container=cls)
                                            for n, l1 in (idx2.get("imports", {}) or {}).items():
                                                push2(n, 2, l1)
                                            self._ws_indexed_paths.add(p)
                                            budget -= 1
                                            if budget <= 0:
                                                break
                        except Exception as _e:
                            _debug(f"workspace/symbol scan error: {_e}")

                    self.respond(req_id, out_syms)
                    continue
                except Exception as e:
                    _debug(f"workspace/symbol error: {e}")
                    self.respond(req_id, [])
                    continue

            # References: return all IDENT matches of the token under cursor in current file (simple)
            if method == "textDocument/references":
                handled = self._handle_references(req_id, params)
                if handled:
                    continue

            # Document highlights: simple same-token occurrences in the file
            if method == "textDocument/documentHighlight":
                handled = self._handle_document_highlight(req_id, params)
                if handled:
                    continue

            # Completion: offer local symbols and simple attribute-aware suggestions
            if method == "textDocument/completion":
                handled = self._handle_completion(req_id, params)
                if handled:
                    continue

            # Folding ranges
            if method == "textDocument/foldingRange":
                handled = self._handle_folding_range(req_id, params)
                if handled:
                    continue

            # Semantic tokens (full document)
            if method == "textDocument/semanticTokens/full":
                handled = self._handle_semantic_tokens_full(req_id, params)
                if handled:
                    continue

            # Semantic tokens (range only - for large files)
            if method == "textDocument/semanticTokens/range":
                handled = self._handle_semantic_tokens_range(req_id, params)
                if handled:
                    continue

            # Signature help
            if method == "textDocument/signatureHelp":
                handled = self._handle_signature_help(req_id, params)
                if handled:
                    continue

            # Prepare rename: validate rename is possible
            if method == "textDocument/prepareRename":
                handled = self._handle_prepare_rename(req_id, params)
                if handled:
                    continue

            # Rename: rename symbol across all references
            if method == "textDocument/rename":
                handled = self._handle_rename(req_id, params)
                if handled:
                    continue

            # Call Hierarchy: prepare
            if method == "textDocument/prepareCallHierarchy":
                handled = self._handle_prepare_call_hierarchy(req_id, params)
                if handled:
                    continue

            # Call Hierarchy: incoming calls
            if method == "callHierarchy/incomingCalls":
                handled = self._handle_call_hierarchy_incoming(req_id, params)
                if handled:
                    continue

            # Call Hierarchy: outgoing calls
            if method == "callHierarchy/outgoingCalls":
                handled = self._handle_call_hierarchy_outgoing(req_id, params)
                if handled:
                    continue

            # Unknown method: if it has an id, respond with MethodNotFound (-32601)
            if "id" in (msg or {}):
                self.respond_error(req_id, -32601, f"Method not found: {method}")


def main() -> None:
    # Ensure binary mode for stdio is used; Python already exposes .buffer
    srv = Server()
    srv.run()


if __name__ == "__main__":
    main()
