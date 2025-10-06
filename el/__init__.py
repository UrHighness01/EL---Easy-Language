from . import lexer, parser, ast_nodes, interpreter, builtins, errors  # re-export modules

__all__ = [
    "lexer",
    "parser",
    "ast_nodes",
    "interpreter",
    "builtins",
    "errors",
]

# Best-effort package version for tools (e.g., LSP server)
try:
    from importlib.metadata import version as _pkg_version  # Python 3.8+
    __version__ = _pkg_version("el-lang")
except Exception:  # pragma: no cover
    __version__ = "0.0.0"
