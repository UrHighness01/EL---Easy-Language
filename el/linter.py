from __future__ import annotations

from dataclasses import dataclass
import difflib
from typing import Any, Dict, List, Optional, Set, Tuple

from .ast_nodes import (
    Block,
    Stmt,
    Expr,
    Var,
    Assign,
    DestructureAssign,
    DestructureAssignNested,
    TupleLiteral,
    For,
    FuncDef,
    ClassDef,
    ImportStmt,
    FromImportStmt,
    With,
    TryExcept,
    ExprStmt,
    Return,
    If,
    While,
    Match,
    PassStmt,
)


@dataclass
class Diagnostic:
    filename: str
    line: int
    code: str  # e.g., L1001
    level: str  # "warning" or "error"
    message: str


# Rule reference: code -> (default_level, description)
RULES: Dict[str, Tuple[str, str]] = {
    'L1001': ('error', 'Undefined name'),
    'L2001': ('warning', 'Unused local in function'),
    'L2002': ('warning', 'Shadowed variable'),
    'L2005': ('warning', "Shadows builtin"),
    'L2006': ('warning', 'Unused import'),
    'L2007': ('warning', 'Redefines imported name at module scope'),
    'L2008': ('warning', 'Shadows imported name in inner scope'),
    'L2009': ('warning', 'Unused module variable'),
    'L3001': ('warning', 'Duplicate dict key in literal'),
    'L3002': ('warning', 'Unreachable match case'),
    'L3003': ('warning', 'Constant condition in if/while'),
    'L3004': ('warning', 'Unreachable code after terminator'),
    'L3005': ('warning', 'Unreachable elif/else after constant-true branch'),
    'L3006': ('warning', 'Duplicate literal in OR-pattern'),
    'L3007': ('warning', 'Inconsistent return paths in function'),
    'L3008': ('warning', 'Duplicate literal across match cases'),
    'L3009': ('error', 'Zero slice step (invalid)'),
    'L3010': ('error', 'Duplicate keyword argument in call'),
    'L3011': ('error', "Duplicate keyword from '**' mapping in call"),
    'L3012': ('error', "Conflicting keys across multiple '**' mappings in call"),
    'L3013': ('error', 'Positional argument after keyword argument in call'),
    'L3014': ('error', 'Too many positional arguments for call (messages include a concise signature when available)'),
    'L3015': ('error', 'Missing required argument(s) for call (messages include a concise signature when available)'),
    'L3016': ('error', 'Unexpected keyword argument for call (messages include a concise signature when available)'),
    'L3017': ('error', 'Multiple values for argument in call (messages include a concise signature when available)'),
    'L3018': ('error', "Unknown method or invalid method call (suggests close matches when possible)"),
    'L3020': ('warning', 'Redundant boolean comparison'),
    'L3021': ('warning', 'Unnecessary else after terminator'),
    'L3022': ('warning', "Dead store: value overwritten before it's read"),
    'L3023': ('warning', 'Useless expression statement (literal value)'),
    'L3024': ('warning', "Return-boolean if/else can be simplified (return cond or return not cond)"),
    'L3025': ('warning', 'Double negation can be simplified'),
    'L3026': ('warning', 'Redundant parentheses in trivial if condition'),
    'L3027': ('warning', 'Redundant parentheses in trivial while condition'),
    'L3028': ('warning', 'Redundant parentheses in trivial return'),
    'L3029': ('warning', 'Redundant parentheses in trivial assignment'),
    'L3030': ('warning', 'Redundant parentheses in trivial for-in iterable'),
    'L3031': ('warning', 'Redundant parentheses in trivial with statement'),
    'L3032': ('warning', 'Redundant pass statement'),
    'L3033': ('warning', 'Empty else block'),
    'L3034': ('warning', 'Empty except block'),
    'L3035': ('warning', 'Empty finally block'),
    'L3036': ('warning', 'Empty try-else block'),
    'L3037': ('warning', 'Empty elif block'),
    'L2010': ('warning', 'Unused comprehension variable'),
    'L2011': ('warning', 'Duplicate parameter name'),
}


FIXABLE_RULES: Set[str] = {
    'L2006', 'L3020', 'L3021', 'L3022', 'L3023', 'L3024', 'L3025', 'L3026', 'L3027', 'L3028', 'L3029', 'L3030', 'L3031', 'L3032', 'L3033', 'L3034', 'L3035', 'L3036', 'L3037'
}

# Cache of builtin names to avoid repeated Interpreter construction per file
_BUILTINS_CACHE: Optional[Set[str]] = None


def get_rule_reference() -> List[Dict[str, Any]]:
    # Optional, curated hints for select rules.
    HINTS: Dict[str, str] = {
        'L1001': "Name isn't defined in any visible scope; check for typos or missing imports. Suggestions are shown when a close match exists.",
        'L3009': "Slice steps of zero are invalid; use a nonzero integer step.",
        'L3014': "Too many positional arguments; check the callable's signature shown in the message.",
        'L3015': "Some required parameters weren't provided; supply them by position or keyword.",
        'L3016': "An unexpected keyword was provided; remove it or correct the name.",
        'L3017': "A parameter was given more than once (e.g., both by position and keyword).",
        'L3018': "Unknown method on a known class/instance; suggestions include close matches across the class and its bases.",
        'L3022': "A value is written and then overwritten before being read; consider removing the first write.",
        'L3023': "A literal-only expression statement has no effect; remove it or assign its value.",
        'L3033': "Else block has no real statements (only pass/comments); it can be removed.",
        'L3034': "Except handler has no real statements; remove it only when other handlers remain or a finally exists.",
        'L3035': "Finally block has no real statements; remove it only when the try also has at least one except.",
        'L3036': "Try-else block's else has no real statements; the else can be removed.",
        'L3037': "Elif block has no real statements (only pass/comments); it can be removed.",
    }
    EXAMPLES: Dict[str, str] = {
        'L1001': "print(x)  # x is not defined",
        'L3009': "xs[::0]  # step can't be zero",
        'L3014': "def f(a): pass\nf(1, 2)  # too many positionals",
        'L3015': "def f(a, b): pass\nf(1)  # missing required 'b'",
        'L3016': "def f(a): pass\nf(a=1, z=2)  # unexpected keyword 'z'",
        'L3017': "def f(a): pass\nf(1, a=2)  # multiple values for 'a'",
        'L3018': "class C:\n    def m(x): pass\nc = C()\nc.n(1)  # unknown method 'n' (did you mean 'm'?)",
        'L3021': "if cond:\n    return 1\nelse:\n    return 2  # unnecessary else after return",
        'L3022': "x = 1\nx = 2  # first assignment is a dead store",
        'L3023': "'hello'  # literal-only statement has no effect",
        'L3033': "if x:\n    do()\nelse:\n    pass",
        'L3034': "try:\n    do()\nexcept E:\n    pass\nexcept F:\n    handle()",
        'L3035': "try:\n    do()\nexcept E:\n    handle()\nfinally:\n    pass",
        'L3036': "try:\n    do()\nexcept E:\n    handle()\nelse:\n    pass",
        'L3037': "if a:\n    do()\nelif b:\n    pass\nelse:\n    do2()",
    }
    out: List[Dict[str, Any]] = []
    for code, (level, desc) in sorted(RULES.items()):
        item: Dict[str, Any] = {'code': code, 'default_level': level, 'description': desc, 'auto_fix': (code in FIXABLE_RULES)}
        hint = HINTS.get(code)
        if hint:
            item['hint'] = hint
        ex = EXAMPLES.get(code)
        if ex:
            item['example'] = ex
        out.append(item)
    return out


def preprocess_source(src: str) -> str:
    """Normalize source for linting: dedent and strip leading blank lines.

    This matches the behavior used historically by lint_source to keep line numbers
    and suppression comment parsing consistent across code paths.
    """
    import textwrap
    return textwrap.dedent(src).lstrip('\n')


def compute_suppressions(clean_src: str) -> Tuple[Dict[int, Set[str]], Dict[int, Set[str]], Set[str]]:
    """Scan a cleaned source string for suppression comments.

    Returns (disable_on_line, disable_next, file_disable)
    """
    disable_on_line: Dict[int, Set[str]] = {}
    disable_next: Dict[int, Set[str]] = {}
    file_disable: Set[str] = set()
    for idx, line in enumerate(clean_src.splitlines(), start=1):
        l = line
        if '#' in l:
            try:
                comment = l[l.index('#')+1:]
            except ValueError:
                comment = ''
            text = comment.strip()
            if text.startswith('ellint:'):
                rest = text[len('ellint:'):].strip()
                if rest.startswith('disable-next='):
                    val = rest[len('disable-next='):].strip()
                    codes = {c.strip() for c in val.split(',') if c.strip()}
                    disable_next[idx] = codes or {'all'}
                elif rest.startswith('disable='):
                    val = rest[len('disable='):].strip()
                    codes = {c.strip() for c in val.split(',') if c.strip()}
                    disable_on_line[idx] = codes or {'all'}
                elif rest.startswith('file-disable='):
                    val = rest[len('file-disable='):].strip()
                    codes = {c.strip() for c in val.split(',') if c.strip()}
                    file_disable |= (codes or {'all'})
    return disable_on_line, disable_next, file_disable


def _apply_rule_toggles(diags: List[Diagnostic], rules: Optional[Dict[str, bool]]) -> List[Diagnostic]:
    if not rules:
        return diags
    return [d for d in diags if rules.get(d.code, True)]


def _apply_suppressions(diags: List[Diagnostic], suppressions: Tuple[Dict[int, Set[str]], Dict[int, Set[str]], Set[str]]) -> List[Diagnostic]:
    disable_on_line, disable_next, file_disable = suppressions
    filtered: List[Diagnostic] = []
    for d in diags:
        # File-level
        if file_disable:
            if 'all' in file_disable or d.code in file_disable:
                continue
        if d.line in disable_on_line:
            codes = disable_on_line[d.line]
            if 'all' in codes or d.code in codes:
                continue
        # disable-next on previous line
        prev = d.line - 1
        if prev in disable_next:
            codes = disable_next[prev]
            if 'all' in codes or d.code in codes:
                continue
        filtered.append(d)
    return filtered


def lint_ast(block: Block, filename: str = "<stdin>", *, rules: Optional[Dict[str, bool]] = None, suppressions: Optional[Tuple[Dict[int, Set[str]], Dict[int, Set[str]], Set[str]]] = None) -> List[Diagnostic]:
    """Lint a pre-parsed AST Block, applying optional rule toggles and suppressions."""
    from .interpreter import Interpreter
    global _BUILTINS_CACHE
    if _BUILTINS_CACHE is None:
        interp = Interpreter()
        _BUILTINS_CACHE = set(interp.globals.values.keys())
    builtin_names = set(_BUILTINS_CACHE)
    diags = lint_block(block, filename, builtin_names)
    diags = _apply_rule_toggles(diags, rules)
    if suppressions is not None:
        diags = _apply_suppressions(diags, suppressions)
    return diags


class Scope:
    def __init__(self, kind: str, parent: Optional["Scope"], filename: str):
        self.kind = kind  # module|function|class|block
        self.parent = parent
        self.filename = filename
        self.defs: Set[str] = set()  # names definitely defined in this scope
        self.reads: Set[str] = set()  # names read in this scope
        # Track function definitions in this scope for basic signature checks
        self.func_defs: Dict[str, FuncDef] = {}
        # Track class information
        self.class_defs: Dict[str, ClassDef] = {}
        self.class_methods: Dict[str, Dict[str, FuncDef]] = {}
        self.class_bases: Dict[str, Optional[str]] = {}
        # Track simple variable -> class bindings (best-effort local inference)
        self.var_types: Dict[str, str] = {}
        # For function scopes inside classes, record the owning class name
        self.current_class: Optional[str] = None
        # For method scopes, track simple self attribute -> class bindings
        self.self_attr_types: Dict[str, str] = {}

    def is_function(self) -> bool:
        return self.kind == 'function'

    def lookup(self, name: str) -> bool:
        cur: Optional[Scope] = self
        while cur is not None:
            if name in cur.defs:
                return True
            cur = cur.parent
        return False

    def lookup_in_parents(self, name: str) -> bool:
        cur: Optional[Scope] = self.parent
        while cur is not None:
            if name in cur.defs:
                return True
            cur = cur.parent
        return False

    def lookup_funcdef(self, name: str) -> Optional[FuncDef]:
        cur: Optional[Scope] = self
        while cur is not None:
            if name in cur.func_defs:
                return cur.func_defs[name]
            cur = cur.parent
        return None

    def lookup_class_methods(self, name: str) -> Optional[Dict[str, FuncDef]]:
        cur: Optional[Scope] = self
        while cur is not None:
            if name in cur.class_methods:
                return cur.class_methods[name]
            cur = cur.parent
        return None

    def lookup_class_base(self, name: str) -> Optional[str | None]:
        cur: Optional[Scope] = self
        while cur is not None:
            if name in cur.class_bases:
                return cur.class_bases[name]
            cur = cur.parent
        return None

    def lookup_vartype(self, name: str) -> Optional[str]:
        cur: Optional[Scope] = self
        while cur is not None:
            if name in cur.var_types:
                return cur.var_types[name]
            cur = cur.parent
        return None


def _collect_tuple_names(t: TupleLiteral, out: Set[str]):
    from .ast_nodes import Var as _Var, TupleLiteral as _TL, StarPattern as _Star
    for el in t.elements:
        if isinstance(el, _Var):
            out.add(el.name)
        elif isinstance(el, _TL):
            _collect_tuple_names(el, out)
        elif isinstance(el, _Star):
            out.add(el.name)


def lint_block(block: Block, filename: str, builtins: Set[str] | None = None) -> List[Diagnostic]:
    # builtins helps suppress undefined-name for known built-ins
    diags: List[Diagnostic] = []
    root = Scope('module', None, filename)
    # Track names introduced by import statements for unused-import checks
    import_defs: Set[str] = set()
    import_lines: Dict[str, int] = {}
    # Track simple module-level variable assignments for unused module var rule
    module_assigned_vars: Set[str] = set()
    module_assigned_lines: Dict[str, int] = {}

    def _warn_builtin_shadow(name: str, scope: Scope, line: int | None = None):
        if not builtins:
            return
        if name in builtins:
            diags.append(Diagnostic(scope.filename, (line or 0), 'L2005', 'warning', f"Shadows builtin '{name}'"))

    def _is_pure_literal_expr(e: Expr) -> bool:
        # Returns True when e is a literal or a fully literal collection/interpolated string
        from .ast_nodes import Literal as _Lit, ListLiteral as _LL, TupleLiteral as _TL, SetLiteral as _SL, DictLiteral as _DL, InterpString as _IS
        if isinstance(e, _Lit):
            return True
        if isinstance(e, _LL):
            return all(_is_pure_literal_expr(x) for x in e.elements)
        if isinstance(e, _TL):
            return all(_is_pure_literal_expr(x) for x in e.elements)
        if isinstance(e, _SL):
            return all(_is_pure_literal_expr(x) for x in e.elements)
        if isinstance(e, _DL):
            # require both key and value to be pure literal expressions
            return all(_is_pure_literal_expr(k) and _is_pure_literal_expr(v) for (k, v) in e.entries)
        if isinstance(e, _IS):
            # only literal parts (plain strings) are allowed
            return all(isinstance(p, _Lit) for p in e.parts)
        return False

    def walk_stmt(stmt: Stmt, scope: Scope):
        from .ast_nodes import AttrAssign as _AttrAssign
        # Assignments define names
        if isinstance(stmt, Assign):
            # Attribute assignments are parsed as AttrAssign; Assign here is for simple names
            # Shadowing check: warn if this name exists in parent scopes
            if scope.lookup_in_parents(stmt.name):
                diags.append(Diagnostic(filename, getattr(stmt, 'line', 0) or 0, 'L2002', 'warning', f"Shadowed variable '{stmt.name}'"))
            # Overshadowing imported name in inner scope
            if scope is not root and stmt.name in import_defs and scope.lookup_in_parents(stmt.name):
                diags.append(Diagnostic(filename, getattr(stmt, 'line', 0) or 0, 'L2008', 'warning', f"Shadows imported name '{stmt.name}'"))
            # Redefinition of an imported name at module scope
            if scope is root and stmt.name in import_defs:
                diags.append(Diagnostic(filename, getattr(stmt, 'line', 0) or 0, 'L2007', 'warning', f"Redefines imported name '{stmt.name}'"))
            _warn_builtin_shadow(stmt.name, scope, getattr(stmt, 'line', 0))
            scope.defs.add(stmt.name)
            # Record module-level assigned variable for unused-module-var rule
            if scope is root and stmt.name not in import_defs:
                module_assigned_vars.add(stmt.name)
                module_assigned_lines[stmt.name] = getattr(stmt, 'line', 0) or 0
            # Infer simple var->class binding when RHS is a class name call like C(...)
            def _infer_vartype_from_expr(name: str, value: Expr, sc: Scope):
                from .ast_nodes import Call as __Call, Var as __Var, Binary as __Bin, Literal as __Lit
                if isinstance(value, __Call) and isinstance(value.callee, __Var):
                    cls = value.callee.name
                    if sc.lookup_class_methods(cls) is not None:
                        sc.var_types[name] = cls
                # Propagate simple alias: y = x where x is known instance type
                elif isinstance(value, __Var):
                    vt = sc.lookup_vartype(value.name)
                    if vt is not None:
                        sc.var_types[name] = vt
                # Propagate alias from self attribute: y = self.attr when attr type is known in current method
                elif isinstance(value, __Bin) and value.op == 'attr' and isinstance(value.left, __Var) and value.left.name == 'self' and isinstance(value.right, __Lit) and isinstance(value.right.value, str):
                    # Find nearest enclosing method scope to access self_attr_types
                    cur = sc
                    mscope = None
                    while cur is not None:
                        if cur.kind == 'function' and cur.current_class:
                            mscope = cur
                            break
                        cur = cur.parent
                    if mscope is not None:
                        v = mscope.self_attr_types.get(value.right.value)
                        if v:
                            sc.var_types[name] = v
            _infer_vartype_from_expr(stmt.name, stmt.value, scope)
            walk_expr(stmt.value, scope)
            return
        # Attribute assignment on self: track self.attr type within method scopes
        if isinstance(stmt, _AttrAssign):
            # Always walk value for nested analyses
            walk_expr(stmt.value, scope)
            from .ast_nodes import Var as __Var, Call as __Call, Binary as __Bin, Literal as __Lit
            # Find the nearest enclosing method scope (function scope with current_class)
            def _nearest_method_scope(sc: Scope) -> Optional[Scope]:
                cur = sc
                while cur is not None:
                    if cur.kind == 'function' and cur.current_class:
                        return cur
                    cur = cur.parent
                return None
            mscope = _nearest_method_scope(scope)
            if mscope and isinstance(stmt.obj, __Var) and stmt.obj.name == 'self':
                # Infer class type for self.attr based on RHS
                rhs = stmt.value
                inferred: Optional[str] = None
                if isinstance(rhs, __Call) and isinstance(rhs.callee, __Var):
                    cls = rhs.callee.name
                    if scope.lookup_class_methods(cls) is not None:
                        inferred = cls
                elif isinstance(rhs, __Var):
                    vt = scope.lookup_vartype(rhs.name)
                    if vt is not None:
                        inferred = vt
                elif isinstance(rhs, __Bin) and rhs.op == 'attr' and isinstance(rhs.left, __Var) and rhs.left.name == 'self' and isinstance(rhs.right, __Lit) and isinstance(rhs.right.value, str):
                    # Alias from another self attribute
                    other = rhs.right.value
                    inferred = mscope.self_attr_types.get(other)
                if inferred:
                    mscope.self_attr_types[stmt.attr] = inferred
            return
        if isinstance(stmt, DestructureAssign):
            names: Set[str] = set()
            for n in stmt.names:
                names.add(n)
            # Shadowing check for any bound names
            for n in names:
                if scope.lookup_in_parents(n):
                    diags.append(Diagnostic(filename, getattr(stmt, 'line', 0) or 0, 'L2002', 'warning', f"Shadowed variable '{n}'"))
                if scope is not root and n in import_defs and scope.lookup_in_parents(n):
                    diags.append(Diagnostic(filename, getattr(stmt, 'line', 0) or 0, 'L2008', 'warning', f"Shadows imported name '{n}'"))
                if scope is root and n in import_defs:
                    diags.append(Diagnostic(filename, getattr(stmt, 'line', 0) or 0, 'L2007', 'warning', f"Redefines imported name '{n}'"))
                _warn_builtin_shadow(n, scope, getattr(stmt, 'line', 0))
            scope.defs |= names
            if scope is root:
                for n in names:
                    if n not in import_defs:
                        module_assigned_vars.add(n)
                        module_assigned_lines[n] = getattr(stmt, 'line', 0) or 0
            # No robust inference for destructure into multiple names; still walk value
            walk_expr(stmt.value, scope)
            return
        if isinstance(stmt, DestructureAssignNested):
            names: Set[str] = set()
            _collect_tuple_names(stmt.pattern, names)
            for n in names:
                if scope.lookup_in_parents(n):
                    diags.append(Diagnostic(filename, getattr(stmt, 'line', 0) or 0, 'L2002', 'warning', f"Shadowed variable '{n}'"))
                if scope is not root and n in import_defs and scope.lookup_in_parents(n):
                    diags.append(Diagnostic(filename, getattr(stmt, 'line', 0) or 0, 'L2008', 'warning', f"Shadows imported name '{n}'"))
                if scope is root and n in import_defs:
                    diags.append(Diagnostic(filename, getattr(stmt, 'line', 0) or 0, 'L2007', 'warning', f"Redefines imported name '{n}'"))
                _warn_builtin_shadow(n, scope, getattr(stmt, 'line', 0))
            scope.defs |= names
            if scope is root:
                for n in names:
                    if n not in import_defs:
                        module_assigned_vars.add(n)
                        module_assigned_lines[n] = getattr(stmt, 'line', 0) or 0
            walk_expr(stmt.value, scope)
            return
        if isinstance(stmt, For):
            # loop var defines name in current scope
            if scope.lookup_in_parents(stmt.var):
                diags.append(Diagnostic(filename, getattr(stmt, 'line', 0) or 0, 'L2002', 'warning', f"Shadowed variable '{stmt.var}'"))
            if scope is not root and stmt.var in import_defs and scope.lookup_in_parents(stmt.var):
                diags.append(Diagnostic(filename, getattr(stmt, 'line', 0) or 0, 'L2008', 'warning', f"Shadows imported name '{stmt.var}'"))
            if scope is root and stmt.var in import_defs:
                diags.append(Diagnostic(filename, getattr(stmt, 'line', 0) or 0, 'L2007', 'warning', f"Redefines imported name '{stmt.var}'"))
            _warn_builtin_shadow(stmt.var, scope, getattr(stmt, 'line', 0))
            scope.defs.add(stmt.var)
            walk_expr(stmt.iterable, scope)
            _inner_for = Scope('block', scope, filename)
            _inner_for.current_class = scope.current_class
            walk_block(stmt.body, _inner_for)
            return
        if isinstance(stmt, FuncDef):
            # function name defined in current scope
            if scope.lookup_in_parents(stmt.name):
                diags.append(Diagnostic(filename, getattr(stmt, 'line', 0) or 0, 'L2002', 'warning', f"Shadowed variable '{stmt.name}'"))
            if scope is not root and stmt.name in import_defs and scope.lookup_in_parents(stmt.name):
                diags.append(Diagnostic(filename, getattr(stmt, 'line', 0) or 0, 'L2008', 'warning', f"Shadows imported name '{stmt.name}'"))
            if scope is root and stmt.name in import_defs:
                diags.append(Diagnostic(filename, getattr(stmt, 'line', 0) or 0, 'L2007', 'warning', f"Redefines imported name '{stmt.name}'"))
            _warn_builtin_shadow(stmt.name, scope, getattr(stmt, 'line', 0))
            scope.defs.add(stmt.name)
            scope.func_defs[stmt.name] = stmt
            # new function scope
            fn_scope = Scope('function', scope, filename)
            # If we're in a class body, remember the class context
            fn_scope.current_class = scope.current_class
            # In methods, 'self' is implicitly available (injected at runtime)
            if fn_scope.current_class:
                fn_scope.defs.add('self')
            seen_params: set[str] = set()
            for p in stmt.params:
                if scope.lookup(p):
                    diags.append(Diagnostic(filename, getattr(stmt, 'line', 0) or 0, 'L2002', 'warning', f"Shadowed variable '{p}'"))
                if scope is not root and p in import_defs and scope.lookup_in_parents(p):
                    diags.append(Diagnostic(filename, getattr(stmt, 'line', 0) or 0, 'L2008', 'warning', f"Shadows imported name '{p}'"))
                _warn_builtin_shadow(p, fn_scope, getattr(stmt, 'line', 0))
                fn_scope.defs.add(p)
                if p in seen_params:
                    diags.append(Diagnostic(filename, getattr(stmt, 'line', 0) or 0, 'L2011', 'warning', f"Duplicate parameter name '{p}' in function '{stmt.name}'"))
                else:
                    seen_params.add(p)
            # vararg/kwvar
            if getattr(stmt, 'vararg', None):
                _v = getattr(stmt, 'vararg')
                _warn_builtin_shadow(_v, fn_scope, getattr(stmt, 'line', 0))
                fn_scope.defs.add(_v)
            if getattr(stmt, 'kwvar', None):
                _k = getattr(stmt, 'kwvar')
                _warn_builtin_shadow(_k, fn_scope, getattr(stmt, 'line', 0))
                fn_scope.defs.add(_k)
            walk_block(stmt.body, fn_scope)
            # Inconsistent return analysis: warn when function returns with value on some paths
            # and returns without value or falls through on others.
            def _analyze_block_returns(blk: Block) -> tuple[bool, bool, bool]:
                # returns (has_value_return, has_novalue_return, always_returns)
                hv = False
                hn = False
                always = False
                from .ast_nodes import Return as _R, If as _If, With as _With, TryExcept as _TE, While as _Wh, For as _Fo
                # Recursive detector for break/continue anywhere in a block
                def _has_break_or_continue_rec(block: Block) -> bool:
                    from .ast_nodes import Break as _B, Continue as _C, If as __If, With as __With, TryExcept as __TE, While as __Wh, For as __Fo, Match as __Ma
                    for _s in block.statements:
                        if isinstance(_s, (_B, _C)):
                            return True
                        if isinstance(_s, __If):
                            if _has_break_or_continue_rec(_s.then_branch):
                                return True
                            for (_e, _b) in _s.elifs:
                                if _has_break_or_continue_rec(_b):
                                    return True
                            if _s.else_branch and _has_break_or_continue_rec(_s.else_branch):
                                return True
                        elif isinstance(_s, __With):
                            if _has_break_or_continue_rec(_s.body):
                                return True
                        elif isinstance(_s, __TE):
                            if _has_break_or_continue_rec(_s.try_block):
                                return True
                            for (_t, _v, _blk) in _s.handlers:
                                if _has_break_or_continue_rec(_blk):
                                    return True
                            if _s.else_block and _has_break_or_continue_rec(_s.else_block):
                                return True
                            if _s.finally_block and _has_break_or_continue_rec(_s.finally_block):
                                return True
                        elif isinstance(_s, __Wh):
                            if _has_break_or_continue_rec(_s.body):
                                return True
                        elif isinstance(_s, __Fo):
                            if _has_break_or_continue_rec(_s.body):
                                return True
                        elif isinstance(_s, __Ma):
                            for _c in _s.cases:
                                if _has_break_or_continue_rec(_c.body):
                                    return True
                    return False
                for st in blk.statements:
                    # Direct return
                    if isinstance(st, _R):
                        if st.value is not None:
                            hv = True
                        else:
                            hn = True
                        always = True
                        # Subsequent statements are unreachable for always-return guarantee
                        break
                    # If/elif/else analysis
                    if isinstance(st, _If):
                        tv, tn, ta = _analyze_block_returns(st.then_branch)
                        # collect elifs
                        ev_total_v = False
                        ev_total_n = False
                        ev_all = True  # become False if any branch doesn't always return
                        for (_e, _b) in st.elifs:
                            v2, n2, a2 = _analyze_block_returns(_b)
                            ev_total_v |= v2
                            ev_total_n |= n2
                            ev_all = ev_all and a2
                        hv |= tv or ev_total_v
                        hn |= tn or ev_total_n
                        ebb = st.else_branch
                        if ebb is not None:
                            bv, bn, ba = _analyze_block_returns(ebb)
                            hv |= bv
                            hn |= bn
                            if ta and ev_all and ba:
                                always = True
                                break
                        # If no else or not all branches return, cannot mark always=True; continue scanning
                        continue
                    # Try/except[/else][/finally] analysis (conservative but precise for common cases):
                    # - If finally always returns, the whole statement always returns (dominates).
                    # - Otherwise, consider two disjoint flows:
                    #   a) Normal (no exception): either try returns somewhere OR, if provided, else always returns.
                    #      Thus normal_always = (ta) if no else, else (ta or ea).
                    #   b) Exception handled: if handlers exist, require all handlers always return.
                    #      If no handlers, we ignore exception paths for purposes of "always returns" (exceptions may propagate).
                    if isinstance(st, _TE):
                        tv, tn, ta = _analyze_block_returns(st.try_block)
                        hv |= tv
                        hn |= tn
                        # Analyze handlers
                        handlers_all_always = True  # vacuously true; refined below
                        handlers_any_v = False
                        handlers_any_n = False
                        for (_t, _var, _blk) in st.handlers:
                            hv_h, hn_h, ha_h = _analyze_block_returns(_blk)
                            handlers_any_v |= hv_h
                            handlers_any_n |= hn_h
                            handlers_all_always = handlers_all_always and ha_h
                            hv |= hv_h
                            hn |= hn_h
                        # Else block executed only when no exception raised
                        else_all_always = False
                        if st.else_block:
                            ev, en, ea = _analyze_block_returns(st.else_block)
                            hv |= ev
                            hn |= en
                            else_all_always = ea
                        # Finally block runs regardless
                        finally_all_always = False
                        if st.finally_block:
                            fv, fn, fa = _analyze_block_returns(st.finally_block)
                            hv |= fv
                            hn |= fn
                            if fa:
                                always = True
                                break
                        # If not dominated by finally, determine normal/exception path coverage
                        normal_always = (ta or else_all_always) if st.else_block else ta
                        handlers_required_always = handlers_all_always if st.handlers else True
                        if normal_always and handlers_required_always:
                            always = True
                            break
                        continue
                    # With statement: body executed unconditionally, so propagate
                    if isinstance(st, _With):
                        bv, bn, ba = _analyze_block_returns(st.body)
                        hv |= bv
                        hn |= bn
                        if ba:
                            always = True
                            break
                        continue
                    # Loops: returns inside loop bodies are possible returns, but loops may not execute
                    if isinstance(st, _Wh):
                        # Analyze body
                        bv, bn, ba = _analyze_block_returns(st.body)
                        hv |= bv
                        hn |= bn
                        # If condition is a constant truthy value and body always returns, then loop returns on first iteration
                        from .ast_nodes import Literal as _Lit
                        # Heuristic: if the body (recursively) contains break/continue, don't mark as always
                        if isinstance(st.cond, _Lit):
                            try:
                                if bool(st.cond.value) and ba and not _has_break_or_continue_rec(st.body):
                                    always = True
                                    break
                            except Exception:
                                pass
                        continue
                    if isinstance(st, _Fo):
                        # Analyze body
                        bv, bn, ba = _analyze_block_returns(st.body)
                        hv |= bv
                        hn |= bn
                        # If iterable is a non-empty literal collection and body always returns, loop returns at first iteration
                        from .ast_nodes import ListLiteral as _LL, TupleLiteral as _TL, SetLiteral as _SL, DictLiteral as _DL
                        it = st.iterable
                        try:
                            non_empty_literal = (
                                (isinstance(it, _LL) and len(it.elements) > 0) or
                                (isinstance(it, _TL) and len(it.elements) > 0) or
                                (isinstance(it, _SL) and len(it.elements) > 0) or
                                (isinstance(it, _DL) and len(it.entries) > 0)
                            )
                        except Exception:
                            non_empty_literal = False
                        if non_empty_literal and ba and not _has_break_or_continue_rec(st.body):
                            always = True
                            break
                        continue
                    # Other statements: walk nested blocks for exprs to update reads, but they don't guarantee return
                    # No change to always flag
                return hv, hn, always
            hv, hn, always = _analyze_block_returns(stmt.body)
            # If any value return exists and either a no-value return exists or not all paths return, warn
            if hv and (hn or not always):
                diags.append(Diagnostic(filename, getattr(stmt, 'line', 0) or 0, 'L3007', 'warning', f"Inconsistent return paths in function '{stmt.name}'"))
            # Dead store detection (conservative): scan sequential blocks for overwrites of locals without intervening reads.
            def _scan_expr_reads(e) -> Set[str]:
                # Returns set of variable names read by expression e
                from .ast_nodes import Binary as __Bin, Call as __Call, Index as __Idx, SliceExpr as __Slice, ListLiteral as __LL, DictLiteral as __DL, SetLiteral as __SL, TupleLiteral as __TL, InterpString as __IS, Unary as __Un, ListComprehension as __LC, DictComprehension as __DC, SetComprehension as __SC, Literal as __Lit
                reads: Set[str] = set()
                def walk(e2):
                    if e2 is None:
                        return
                    if isinstance(e2, Var):
                        reads.add(e2.name)
                        return
                    if isinstance(e2, __Bin):
                        walk(e2.left)
                        walk(e2.right)
                        return
                    if isinstance(e2, __Call):
                        walk(e2.callee)
                        for a in (e2.args or []):
                            walk(a)
                        for (_k, v) in (e2.kw_args or []):
                            walk(v)
                        for s in (getattr(e2, 'star_args', []) or []):
                            walk(s)
                        for s in (getattr(e2, 'kw_star_args', []) or []):
                            walk(s)
                        return
                    if isinstance(e2, __Idx):
                        walk(e2.sequence)
                        walk(e2.index)
                        return
                    if isinstance(e2, __Slice):
                        walk(e2.sequence)
                        walk(e2.start)
                        walk(e2.end)
                        walk(e2.step)
                        return
                    if isinstance(e2, __LL):
                        for el in e2.elements:
                            walk(el)
                        return
                    if isinstance(e2, __DL):
                        for k, v in e2.entries:
                            walk(k)
                            walk(v)
                        return
                    if isinstance(e2, __SL):
                        for el in e2.elements:
                            walk(el)
                        return
                    if isinstance(e2, __TL):
                        for el in e2.elements:
                            walk(el)
                        return
                    if isinstance(e2, __IS):
                        for p in e2.parts:
                            walk(p)
                        return
                    if isinstance(e2, __Un):
                        walk(e2.right)
                        return
                    if isinstance(e2, __LC):
                        walk(e2.iterable)
                        if e2.condition:
                            walk(e2.condition)
                        for c in (getattr(e2, 'extra_clauses', []) or []):
                            walk(c.iterable)
                            if c.condition:
                                walk(c.condition)
                        walk(e2.expr)
                        return
                    if isinstance(e2, __DC):
                        walk(e2.iterable)
                        if e2.condition:
                            walk(e2.condition)
                        for c in (getattr(e2, 'extra_clauses', []) or []):
                            walk(c.iterable)
                            if c.condition:
                                walk(c.condition)
                        walk(e2.key)
                        walk(e2.value)
                        return
                    if isinstance(e2, __SC):
                        walk(e2.iterable)
                        if e2.condition:
                            walk(e2.condition)
                        for c in (getattr(e2, 'extra_clauses', []) or []):
                            walk(c.iterable)
                            if c.condition:
                                walk(c.condition)
                        walk(e2.expr)
                        return
                    # Literals and others: nothing to read
                    return
                walk(e)
                return reads
            def _bound_names_from_pattern(t: TupleLiteral) -> Set[str]:
                names: Set[str] = set()
                _collect_tuple_names(t, names)
                return names
            def _scan_block_for_dead_stores(blk: Block, ignore_initial: Set[str]):
                # state: name -> (last_write_line, unread)
                state: Dict[str, Tuple[int, bool]] = {}
                for st in blk.statements:
                    sline = getattr(st, 'line', 0) or getattr(stmt, 'line', 0) or 0
                    from .ast_nodes import Return as __R, RaiseStmt as __Ra
                    # Stop at terminators in this block
                    if isinstance(st, (__R, __Ra)):
                        # RHS reads of return
                        if isinstance(st, __R) and st.value is not None:
                            for nm in _scan_expr_reads(st.value):
                                if nm in state:
                                    # mark read
                                    state[nm] = (state[nm][0], False)
                        break
                    from .ast_nodes import Assign as __As, DestructureAssign as __DA, DestructureAssignNested as __DAN, If as __If, While as __Wh, For as __Fo, With as __Wi, TryExcept as __TE, ExprStmt as __ES, Match as __Ma
                    if isinstance(st, __As):
                        # First, accumulate reads in RHS
                        for nm in _scan_expr_reads(st.value):
                            if nm in state:
                                state[nm] = (state[nm][0], False)
                        # Then process write to the name
                        target = st.name
                        if target not in ignore_initial and target in state and state[target][1]:
                            diags.append(Diagnostic(filename, sline, 'L3022', 'warning', f"Dead store: value of '{target}' overwritten before it's read"))
                        state[target] = (sline, True)
                        continue
                    if isinstance(st, __DA):
                        for nm in _scan_expr_reads(st.value):
                            if nm in state:
                                state[nm] = (state[nm][0], False)
                        for n in st.names:
                            if n not in ignore_initial and n in state and state[n][1]:
                                diags.append(Diagnostic(filename, sline, 'L3022', 'warning', f"Dead store: value of '{n}' overwritten before it's read"))
                            state[n] = (sline, True)
                        continue
                    if isinstance(st, __DAN):
                        for nm in _scan_expr_reads(st.value):
                            if nm in state:
                                state[nm] = (state[nm][0], False)
                        for n in _bound_names_from_pattern(st.pattern):
                            if n not in ignore_initial and n in state and state[n][1]:
                                diags.append(Diagnostic(filename, sline, 'L3022', 'warning', f"Dead store: value of '{n}' overwritten before it's read"))
                            state[n] = (sline, True)
                        continue
                    if isinstance(st, __Fo):
                        # Reads in iterable
                        for nm in _scan_expr_reads(st.iterable):
                            if nm in state:
                                state[nm] = (state[nm][0], False)
                        # Write to loop var
                        v = st.var
                        if v not in ignore_initial and v in state and state[v][1]:
                            diags.append(Diagnostic(filename, sline, 'L3022', 'warning', f"Dead store: value of '{v}' overwritten before it's read"))
                        state[v] = (sline, True)
                        # Scan body separately (no state propagation to avoid complex merges)
                        _scan_block_for_dead_stores(st.body, ignore_initial)
                        continue
                    if isinstance(st, __Wi):
                        # Reads in context expr
                        for nm in _scan_expr_reads(st.expr):
                            if nm in state:
                                state[nm] = (state[nm][0], False)
                        if st.var:
                            v = st.var
                            if v not in ignore_initial and v in state and state[v][1]:
                                diags.append(Diagnostic(filename, sline, 'L3022', 'warning', f"Dead store: value of '{v}' overwritten before it's read"))
                            state[v] = (sline, True)
                        _scan_block_for_dead_stores(st.body, ignore_initial)
                        continue
                    if isinstance(st, __If):
                        # Condition reads
                        for nm in _scan_expr_reads(st.cond):
                            if nm in state:
                                state[nm] = (state[nm][0], False)
                        # Scan branches without state propagation
                        _scan_block_for_dead_stores(st.then_branch, ignore_initial)
                        for (_e, _b) in st.elifs:
                            _scan_block_for_dead_stores(_b, ignore_initial)
                        if st.else_branch:
                            _scan_block_for_dead_stores(st.else_branch, ignore_initial)
                        continue
                    if isinstance(st, __Wh):
                        for nm in _scan_expr_reads(st.cond):
                            if nm in state:
                                state[nm] = (state[nm][0], False)
                        _scan_block_for_dead_stores(st.body, ignore_initial)
                        continue
                    if isinstance(st, __TE):
                        _scan_block_for_dead_stores(st.try_block, ignore_initial)
                        for (_t, _v, _blk) in st.handlers:
                            _scan_block_for_dead_stores(_blk, ignore_initial)
                        if st.else_block:
                            _scan_block_for_dead_stores(st.else_block, ignore_initial)
                        if st.finally_block:
                            _scan_block_for_dead_stores(st.finally_block, ignore_initial)
                        continue
                    if isinstance(st, __Ma):
                        # Scan scrutinee reads
                        for nm in _scan_expr_reads(st.expr):
                            if nm in state:
                                state[nm] = (state[nm][0], False)
                        for _case in st.cases:
                            _scan_block_for_dead_stores(_case.body, ignore_initial)
                        continue
                    if isinstance(st, __ES):
                        for nm in _scan_expr_reads(st.expr):
                            if nm in state:
                                state[nm] = (state[nm][0], False)
                        continue
                # end for st
            # Pre-seed state for params so that a first assignment doesn't warn immediately (treat as already read)
            preseed: Set[str] = set(stmt.params)
            if getattr(stmt, 'vararg', None):
                preseed.add(getattr(stmt, 'vararg'))
            if getattr(stmt, 'kwvar', None):
                preseed.add(getattr(stmt, 'kwvar'))
            # Create a tiny wrapper block to inject initial state
            def _scan_with_preseed(blk: Block):
                # Local state in closure
                state: Dict[str, Tuple[int, bool]] = {p: (getattr(stmt, 'line', 0) or 0, False) for p in preseed}
                # Reuse inner function by shadowing its state via default arg trick
                def _scan_block_with_state(b: Block, ignore_initial: Set[str], _state=state):
                    # copy of original function with external state reference
                    for st in b.statements:
                        sline = getattr(st, 'line', 0) or getattr(stmt, 'line', 0) or 0
                        from .ast_nodes import Return as __R, RaiseStmt as __Ra
                        if isinstance(st, (__R, __Ra)):
                            if isinstance(st, __R) and st.value is not None:
                                for nm in _scan_expr_reads(st.value):
                                    if nm in _state:
                                        _state[nm] = (_state[nm][0], False)
                            break
                        from .ast_nodes import Assign as __As, DestructureAssign as __DA, DestructureAssignNested as __DAN, If as __If, While as __Wh, For as __Fo, With as __Wi, TryExcept as __TE, ExprStmt as __ES, Match as __Ma
                        if isinstance(st, __As):
                            for nm in _scan_expr_reads(st.value):
                                if nm in _state:
                                    _state[nm] = (_state[nm][0], False)
                            target = st.name
                            if target in _state and _state[target][1]:
                                diags.append(Diagnostic(filename, sline, 'L3022', 'warning', f"Dead store: value of '{target}' overwritten before it's read"))
                            _state[target] = (sline, True)
                            continue
                        if isinstance(st, __DA):
                            for nm in _scan_expr_reads(st.value):
                                if nm in _state:
                                    _state[nm] = (_state[nm][0], False)
                            for n in st.names:
                                if n in _state and _state[n][1]:
                                    diags.append(Diagnostic(filename, sline, 'L3022', 'warning', f"Dead store: value of '{n}' overwritten before it's read"))
                                _state[n] = (sline, True)
                            continue
                        if isinstance(st, __DAN):
                            for nm in _scan_expr_reads(st.value):
                                if nm in _state:
                                    _state[nm] = (_state[nm][0], False)
                            for n in _bound_names_from_pattern(st.pattern):
                                if n in _state and _state[n][1]:
                                    diags.append(Diagnostic(filename, sline, 'L3022', 'warning', f"Dead store: value of '{n}' overwritten before it's read"))
                                _state[n] = (sline, True)
                            continue
                        if isinstance(st, __Fo):
                            for nm in _scan_expr_reads(st.iterable):
                                if nm in _state:
                                    _state[nm] = (_state[nm][0], False)
                            v = st.var
                            if v in _state and _state[v][1]:
                                diags.append(Diagnostic(filename, sline, 'L3022', 'warning', f"Dead store: value of '{v}' overwritten before it's read"))
                            _state[v] = (sline, True)
                            _scan_block_with_state(st.body, ignore_initial, _state)
                            continue
                        if isinstance(st, __Wi):
                            for nm in _scan_expr_reads(st.expr):
                                if nm in _state:
                                    _state[nm] = (_state[nm][0], False)
                            if st.var:
                                v = st.var
                                if v in _state and _state[v][1]:
                                    diags.append(Diagnostic(filename, sline, 'L3022', 'warning', f"Dead store: value of '{v}' overwritten before it's read"))
                                _state[v] = (sline, True)
                            _scan_block_with_state(st.body, ignore_initial, _state)
                            continue
                        if isinstance(st, __If):
                            for nm in _scan_expr_reads(st.cond):
                                if nm in _state:
                                    _state[nm] = (_state[nm][0], False)
                            _scan_block_with_state(st.then_branch, ignore_initial, _state)
                            for (_e, _b) in st.elifs:
                                _scan_block_with_state(_b, ignore_initial, _state)
                            if st.else_branch:
                                _scan_block_with_state(st.else_branch, ignore_initial, _state)
                            continue
                        if isinstance(st, __Wh):
                            for nm in _scan_expr_reads(st.cond):
                                if nm in _state:
                                    _state[nm] = (_state[nm][0], False)
                            _scan_block_with_state(st.body, ignore_initial, _state)
                            continue
                        if isinstance(st, __TE):
                            _scan_block_with_state(st.try_block, ignore_initial, _state)
                            for (_t, _v, _blk) in st.handlers:
                                _scan_block_with_state(_blk, ignore_initial, _state)
                            if st.else_block:
                                _scan_block_with_state(st.else_block, ignore_initial, _state)
                            if st.finally_block:
                                _scan_block_with_state(st.finally_block, ignore_initial, _state)
                            continue
                        if isinstance(st, __Ma):
                            for nm in _scan_expr_reads(st.expr):
                                if nm in _state:
                                    _state[nm] = (_state[nm][0], False)
                            for _case in st.cases:
                                _scan_block_with_state(_case.body, ignore_initial, _state)
                            continue
                        if isinstance(st, __ES):
                            for nm in _scan_expr_reads(st.expr):
                                if nm in _state:
                                    _state[nm] = (_state[nm][0], False)
                            continue
                _scan_block_with_state(blk, set())
            _scan_with_preseed(stmt.body)
            # Report unused locals: only variables (exclude names starting with '_')
            for name in sorted(fn_scope.defs):
                # Convention: underscore-prefixed locals/params are intentionally unused
                if name.startswith('_'):
                    continue
                # 'self' is implicitly injected in methods; allow it to be unused
                if name == 'self' and fn_scope.current_class:
                    continue
                if name not in fn_scope.reads:
                    diags.append(Diagnostic(filename, getattr(stmt, 'line', 0) or 0, 'L2001', 'warning', f"Unused local '{name}' in function '{stmt.name}'"))
            return
        if isinstance(stmt, ClassDef):
            # define class name; class body executes in its own env but we won't lint internals for now
            if scope is not root and stmt.name in import_defs and scope.lookup_in_parents(stmt.name):
                diags.append(Diagnostic(filename, getattr(stmt, 'line', 0) or 0, 'L2008', 'warning', f"Shadows imported name '{stmt.name}'"))
            if scope is root and stmt.name in import_defs:
                diags.append(Diagnostic(filename, getattr(stmt, 'line', 0) or 0, 'L2007', 'warning', f"Redefines imported name '{stmt.name}'"))
            _warn_builtin_shadow(stmt.name, scope, getattr(stmt, 'line', 0))
            scope.defs.add(stmt.name)
            # Record class definition
            scope.class_defs[stmt.name] = stmt
            # Prepare class scope to collect methods
            cls_scope = Scope('class', scope, filename)
            cls_scope.current_class = stmt.name
            # Pre-compute base name so lookups like super() inside body can resolve during analysis
            base_name = None
            try:
                if getattr(stmt, 'base', None) is not None:
                    base_name = getattr(stmt.base, 'name', None)
            except Exception:
                base_name = None
            # Seed base info in the class scope so nested function scopes can find it
            cls_scope.class_bases[stmt.name] = base_name
            # Walk body to fill defs and collect methods
            walk_block(stmt.body, cls_scope)
            # Collect methods from class scope
            methods: Dict[str, FuncDef] = {}
            for name, fndef in cls_scope.func_defs.items():
                methods[name] = fndef
            scope.class_methods[stmt.name] = methods
            # Record base class name (simple Var only) at the outer scope too
            scope.class_bases[stmt.name] = base_name
            return
        if isinstance(stmt, ImportStmt):
            # define the top-level name of imported module
            alias = stmt.name.split('.')[-1]
            _warn_builtin_shadow(alias, scope, getattr(stmt, 'line', 0))
            scope.defs.add(alias)
            if scope is root:
                import_defs.add(alias)
                import_lines[alias] = getattr(stmt, 'line', 0) or 0
            return
        if isinstance(stmt, FromImportStmt):
            for _orig, alias in stmt.names:
                _warn_builtin_shadow(alias, scope, getattr(stmt, 'line', 0))
                scope.defs.add(alias)
                if scope is root:
                    import_defs.add(alias)
                    import_lines[alias] = getattr(stmt, 'line', 0) or 0
            return
        if isinstance(stmt, With):
            walk_expr(stmt.expr, scope)
            inner = Scope('block', scope, filename)
            inner.current_class = scope.current_class
            if stmt.var:
                if scope is not root and stmt.var in import_defs and scope.lookup_in_parents(stmt.var):
                    diags.append(Diagnostic(filename, getattr(stmt, 'line', 0) or 0, 'L2008', 'warning', f"Shadows imported name '{stmt.var}'"))
                if scope is root and stmt.var in import_defs:
                    diags.append(Diagnostic(filename, getattr(stmt, 'line', 0) or 0, 'L2007', 'warning', f"Redefines imported name '{stmt.var}'"))
                _warn_builtin_shadow(stmt.var, inner, getattr(stmt, 'line', 0))
                inner.defs.add(stmt.var)
            walk_block(stmt.body, inner)
            return
        if isinstance(stmt, TryExcept):
            _inner_try = Scope('block', scope, filename)
            _inner_try.current_class = scope.current_class
            walk_block(stmt.try_block, _inner_try)
            for (_type, var, blk) in stmt.handlers:
                hscope = Scope('block', scope, filename)
                hscope.current_class = scope.current_class
                if var:
                    hscope.defs.add(var)
                walk_block(blk, hscope)
                # Empty except block (all PassStmt)
                try:
                    _hstmts = getattr(blk, 'statements', [])
                    if _hstmts and all(isinstance(x, PassStmt) for x in _hstmts):
                        first_line = getattr(_hstmts[0], 'line', 0) or getattr(stmt, 'line', 0) or 0
                        diags.append(Diagnostic(filename, first_line, 'L3034', 'warning', 'Empty except block'))
                except Exception:
                    pass
            if stmt.else_block:
                _inner_else = Scope('block', scope, filename)
                _inner_else.current_class = scope.current_class
                walk_block(stmt.else_block, _inner_else)
                # Empty try-else block: else has only pass
                try:
                    _estmts = getattr(stmt.else_block, 'statements', [])
                    if _estmts and all(isinstance(x, PassStmt) for x in _estmts):
                        first_line = getattr(_estmts[0], 'line', 0) or getattr(stmt, 'line', 0) or 0
                        diags.append(Diagnostic(filename, first_line, 'L3036', 'warning', 'Empty try-else block'))
                except Exception:
                    pass
            if stmt.finally_block:
                _inner_finally = Scope('block', scope, filename)
                _inner_finally.current_class = scope.current_class
                walk_block(stmt.finally_block, _inner_finally)
                # Empty finally block (all PassStmt)
                try:
                    _fstmts = getattr(stmt.finally_block, 'statements', [])
                    if _fstmts and all(isinstance(x, PassStmt) for x in _fstmts):
                        first_line = getattr(_fstmts[0], 'line', 0) or getattr(stmt, 'line', 0) or 0
                        diags.append(Diagnostic(filename, first_line, 'L3035', 'warning', 'Empty finally block'))
                except Exception:
                    pass
            return
        if isinstance(stmt, If):
            # Constant condition detection
            from .ast_nodes import Literal as _Lit
            def _const_truthiness(e: Expr) -> tuple[bool, Optional[bool]]:
                # returns (is_constant, truthy) where truthy is None if not determinable
                if isinstance(e, _Lit) and isinstance(e.value, (bool, int, float, str)):
                    v = e.value
                    try:
                        if isinstance(v, bool):
                            return True, v
                        if isinstance(v, (int, float)):
                            return True, (v != 0)
                        if isinstance(v, str):
                            return True, (v != "")
                    except Exception:
                        return True, None
                return False, None
            is_const, truthy = _const_truthiness(stmt.cond)
            if is_const:
                # Booleans and truthy/falsy literals warn
                diags.append(Diagnostic(filename, getattr(stmt, 'line', 0) or 0, 'L3003', 'warning', 'Constant condition in if statement'))
            walk_expr(stmt.cond, scope)
            # Then branch
            _inner_then = Scope('block', scope, filename)
            _inner_then.current_class = scope.current_class
            walk_block(stmt.then_branch, _inner_then)
            # Unnecessary else when then-branch is an obvious terminator (conservative heuristic)
            _promote_else_self_attrs = False
            if stmt.else_branch is not None:
                try:
                    from .ast_nodes import Return as __R, RaiseStmt as __Ra
                    then_stmts = stmt.then_branch.statements
                    if len(then_stmts) == 1 and isinstance(then_stmts[0], (__R, __Ra)):
                        diags.append(Diagnostic(filename, getattr(stmt, 'line', 0) or 0, 'L3021', 'warning', 'Unnecessary else after terminator'))
                        # Since the then-branch is a single terminator, the else-branch is the only continuation.
                        # We'll record a flag to promote else-branch self-attr types after we walk it.
                        _promote_else_self_attrs = True
                    else:
                        _promote_else_self_attrs = False
                except Exception:
                    _promote_else_self_attrs = False
            prior_const_true = (truthy is True)
            # Collect elif branches for trivial self-attr inference merging
            elif_scopes: list[Scope] = []
            for (e, b) in stmt.elifs:
                walk_expr(e, scope)
                # If any previous branch was definitely true, this elif is unreachable
                if prior_const_true:
                    diags.append(Diagnostic(filename, getattr(e, 'line', 0) or getattr(stmt, 'line', 0) or 0, 'L3005', 'warning', 'Unreachable elif (previous constant-true branch)'))
                _inner_el = Scope('block', scope, filename)
                _inner_el.current_class = scope.current_class
                walk_block(b, _inner_el)
                elif_scopes.append(_inner_el)
                # Empty elif block (all PassStmt)
                try:
                    _estmts = getattr(b, 'statements', [])
                    if _estmts and all(isinstance(x, PassStmt) for x in _estmts):
                        first_line = getattr(_estmts[0], 'line', 0) or getattr(stmt, 'line', 0) or 0
                        diags.append(Diagnostic(filename, first_line, 'L3037', 'warning', 'Empty elif block'))
                except Exception:
                    pass
                # Update prior_const_true if this elif is a constant-true
                if not prior_const_true:
                    _is_c, _truth = _const_truthiness(e)
                    if _is_c and _truth is True:
                        prior_const_true = True
            if stmt.else_branch:
                if prior_const_true:
                    diags.append(Diagnostic(filename, getattr(stmt.else_branch, 'line', 0) or getattr(stmt, 'line', 0) or 0, 'L3005', 'warning', 'Unreachable else (previous constant-true branch)'))
                _inner_else2 = Scope('block', scope, filename)
                _inner_else2.current_class = scope.current_class
                walk_block(stmt.else_branch, _inner_else2)
                # Empty else block (all PassStmt)
                try:
                    _stmts = getattr(stmt.else_branch, 'statements', [])
                    if _stmts and all(isinstance(x, PassStmt) for x in _stmts):
                        first_line = getattr(_stmts[0], 'line', 0) or getattr(stmt, 'line', 0) or 0
                        diags.append(Diagnostic(filename, first_line, 'L3033', 'warning', 'Empty else block'))
                except Exception:
                    pass
                # If then-branch is a single terminator, promote else-branch self-attr types for subsequent analysis
                try:
                    if scope.current_class and '_promote_else_self_attrs' in locals() and _promote_else_self_attrs:
                        # Find nearest method scope to write into
                        def _nearest_method_scope(sc: Scope) -> Optional[Scope]:
                            cur = sc
                            while cur is not None:
                                if cur.kind == 'function' and cur.current_class:
                                    return cur
                                cur = cur.parent
                            return None
                        mscope = _nearest_method_scope(scope)
                        if mscope:
                            for k, v in getattr(_inner_else2, 'self_attr_types', {}).items():
                                if v is not None:
                                    mscope.self_attr_types[k] = v
                except Exception:
                    pass
                # Trivially merge self-attribute types from branches for subsequent analysis
                try:
                    # Only attempt when inside a class method context
                    if scope.current_class:
                        branch_maps: list[dict[str, str]] = []
                        # then
                        branch_maps.append(getattr(_inner_then, 'self_attr_types', {}))
                        # elifs
                        for sc in elif_scopes:
                            branch_maps.append(getattr(sc, 'self_attr_types', {}))
                        # else
                        branch_maps.append(getattr(_inner_else2, 'self_attr_types', {}))
                        # Merge: if all branches agree on a type for an attr, promote into current function scope
                        # Find nearest method scope to write into
                        def _nearest_method_scope(sc: Scope) -> Optional[Scope]:
                            cur = sc
                            while cur is not None:
                                if cur.kind == 'function' and cur.current_class:
                                    return cur
                                cur = cur.parent
                            return None
                        mscope = _nearest_method_scope(scope)
                        if mscope:
                            # Collect all attr keys
                            keys: set[str] = set()
                            for m in branch_maps:
                                keys |= set(m.keys())
                            for k in keys:
                                vals = [m.get(k) for m in branch_maps if k in m]
                                # All present and identical and non-None
                                if vals and all((v is not None and v == vals[0]) for v in vals):
                                    v0 = vals[0]
                                    if v0 is not None:
                                        mscope.self_attr_types[k] = v0
                except Exception:
                    pass
            else:
                # No else branch: if all observed branches (then + elifs) assign the same type to a self attr,
                # promote that consensus; require presence in every observed branch to avoid optimistic guesses.
                try:
                    if scope.current_class:
                        branch_maps: list[dict[str, str]] = []
                        branch_maps.append(getattr(_inner_then, 'self_attr_types', {}))
                        for sc in elif_scopes:
                            branch_maps.append(getattr(sc, 'self_attr_types', {}))
                        # Only promote when at least one branch exists (always true here) and all included maps agree
                        def _nearest_method_scope(sc: Scope) -> Optional[Scope]:
                            cur = sc
                            while cur is not None:
                                if cur.kind == 'function' and cur.current_class:
                                    return cur
                                cur = cur.parent
                            return None
                        mscope = _nearest_method_scope(scope)
                        if mscope and branch_maps:
                            # Intersection of keys across all branch maps ensures presence in every branch
                            common_keys: set[str] = set(branch_maps[0].keys())
                            for m in branch_maps[1:]:
                                common_keys &= set(m.keys())
                            for k in sorted(common_keys):
                                vals = [m.get(k) for m in branch_maps]
                                if vals and all((v is not None and v == vals[0]) for v in vals):
                                    mscope.self_attr_types[k] = vals[0]  # type: ignore[index]
                except Exception:
                    pass
            return
        if isinstance(stmt, While):
            # Constant condition detection
            from .ast_nodes import Literal as _Lit
            if isinstance(stmt.cond, _Lit) and isinstance(stmt.cond.value, (bool, int, float, str)):
                diags.append(Diagnostic(filename, getattr(stmt, 'line', 0) or 0, 'L3003', 'warning', 'Constant condition in while loop'))
            walk_expr(stmt.cond, scope)
            _inner_while = Scope('block', scope, filename)
            _inner_while.current_class = scope.current_class
            walk_block(stmt.body, _inner_while)
            return
        if isinstance(stmt, Match):
            # Conservatively walk the scrutinee and each case's body
            walk_expr(stmt.expr, scope)
            # Unreachable case detection: track covered literal patterns and wildcard
            covered_literals: set[Any] = set()
            covered_all = False
            from .ast_nodes import LiteralPattern as _LP, OrPattern as _OP, WildcardPattern as _WP
            # Track seen literals across cases to warn on partial overlaps
            seen_case_literals: set[Any] = set()
            # Map each literal to the first line where it appeared (for hinting)
            first_seen_line: dict[Any, int] = {}
            # Helper to evaluate simple constant guards
            def _guard_const_truth(e: Expr | None) -> tuple[bool, Optional[bool]]:
                if e is None:
                    return False, None
                from .ast_nodes import Literal as _Lit
                if isinstance(e, _Lit):
                    try:
                        return True, bool(e.value)
                    except Exception:
                        return True, None
                return False, None
            # Detect duplicate literals within a single OR-pattern (e.g., `case 1 | 1 | 2:`)
            def _dup_literals_in_or(pat) -> list[Any]:
                if isinstance(pat, _OP):
                    seen: dict[Any, int] = {}
                    dups: list[Any] = []
                    for sub in pat.options:
                        if isinstance(sub, _LP):
                            val = sub.value
                            if val in seen and val not in dups:
                                dups.append(val)
                            else:
                                seen[val] = 1
                        # Flatten nested OrPatterns
                        elif isinstance(sub, _OP):
                            for v in _dup_literals_in_or(sub):
                                if v not in dups:
                                    dups.append(v)
                    return dups
                return []
            def _extract_literals(pat) -> tuple[set[Any], bool, bool]:
                # returns (literals, wildcard, analyzable)
                if isinstance(pat, _WP):
                    return set(), True, True
                if isinstance(pat, _LP):
                    return {pat.value}, False, True
                if isinstance(pat, _OP):
                    lits: set[Any] = set()
                    analyzable = True
                    wildcard = False
                    for sub in pat.options:
                        ls, wc, an = _extract_literals(sub)
                        if wc:
                            wildcard = True
                        if not an:
                            analyzable = False
                        lits |= ls
                    return lits, wildcard, analyzable
                # Other patterns too complex for simple coverage analysis
                return set(), False, False
            for case in stmt.cases:
                if case.guard:
                    walk_expr(case.guard, scope)
                guard_is_const, guard_truth = _guard_const_truth(case.guard)
                # Warn for duplicate literals inside a single OR-pattern
                dups = _dup_literals_in_or(case.pattern)
                if dups:
                    sample = dups[:3]
                    more = '' if len(dups) <= 3 else f", and {len(dups)-3} more"
                    msg_vals = ', '.join(repr(x) for x in sample)
                    diags.append(Diagnostic(filename, getattr(case, 'line', 0) or getattr(stmt, 'line', 0) or 0, 'L3006', 'warning', f"Duplicate literal(s) in OR-pattern: {msg_vals}{more}"))
                # If guard is constant-false, the case is unreachable
                if guard_is_const and guard_truth is False:
                    diags.append(Diagnostic(filename, getattr(case, 'line', 0) or getattr(stmt, 'line', 0) or 0, 'L3002', 'warning', 'Unreachable match case (guard is constant-false)'))
                # If we've already seen a wildcard case, any subsequent unguarded or guard-true cases are unreachable
                if covered_all and (case.guard is None or (guard_is_const and guard_truth is True)):
                    diags.append(Diagnostic(filename, getattr(stmt, 'line', 0) or 0, 'L3002', 'warning', 'Unreachable match case (previous wildcard case covers all)'))
                # Reachability check: analyze only when unguarded or guard is constant-true
                should_analyze = (case.guard is None) or (guard_is_const and guard_truth is True)
                if not covered_all and should_analyze:
                    lits, wc, analyzable = _extract_literals(case.pattern)
                    # Warn on partial overlaps across cases (duplicate literals already matched earlier)
                    if lits:
                        overlap = lits & seen_case_literals
                        if overlap:
                            # Keep message concise: list up to 3 duplicates
                            some = list(overlap)
                            sample = some[:3]
                            more = '' if len(overlap) <= 3 else f", and {len(overlap)-3} more"
                            # Build hint with first seen line when available
                            def _fmt_with_line(val: Any) -> str:
                                ln = first_seen_line.get(val)
                                if ln:
                                    return f"{repr(val)} (first seen at line {ln})"
                                return repr(val)
                            msg_vals = ', '.join(_fmt_with_line(x) for x in sample)
                            diags.append(Diagnostic(filename, getattr(case, 'line', 0) or getattr(stmt, 'line', 0) or 0, 'L3008', 'warning', f"Duplicate match literal(s): {msg_vals}{more}"))
                        # Record first-seen lines for new literals
                        for v in lits:
                            if v not in seen_case_literals:
                                # Default to 1 if no line info is available to ensure hint text appears
                                first_seen_line[v] = getattr(case, 'line', 0) or getattr(stmt, 'line', 0) or 1
                        seen_case_literals |= lits
                    if wc:
                        # This case covers everything => subsequent cases unreachable
                        # But if already covered_all, we'd have warned earlier
                        covered_all = True
                    elif analyzable and lits:
                        # If all literals already covered, unreachable
                        if lits.issubset(covered_literals):
                            diags.append(Diagnostic(filename, getattr(stmt, 'line', 0) or 0, 'L3002', 'warning', 'Unreachable match case (covered by previous case)'))
                        else:
                            covered_literals |= lits
                _inner_case = Scope('block', scope, filename)
                _inner_case.current_class = scope.current_class
                walk_block(case.body, _inner_case)
            return
        if isinstance(stmt, Return):
            if stmt.value is not None:
                walk_expr(stmt.value, scope)
            return
        if isinstance(stmt, ExprStmt):
            # Warn for useless literal-only expression statements (no side effects)
            try:
                if _is_pure_literal_expr(stmt.expr):
                    diags.append(Diagnostic(filename, getattr(stmt, 'line', 0) or 0, 'L3023', 'warning', 'Useless expression statement (literal value)'))
            except Exception:
                pass
            walk_expr(stmt.expr, scope)
            return

    def mark_read(name: str, node: Expr, scope: Scope, line_hint: int = 0):
        # Track reads and optionally produce undefined-name in function/class scopes (not at module scope)
        scope.reads.add(name)
        # Built-ins are always allowed
        if builtins and name in builtins:
            return
        # If name is not defined in any containing scope, flag as undefined (also for module scope)
        if not scope.lookup(name):
            line_no = getattr(node, 'line', 0) or line_hint or 0
            # Suggest a close match if available from visible names
            suggestion = None
            try:
                visible: set[str] = set()
                cur: Optional[Scope] = scope
                while cur is not None:
                    visible |= set(cur.defs)
                    visible |= set(cur.func_defs.keys())
                    visible |= set(cur.class_defs.keys())
                    # include method names if inside a class scope for convenience
                    if cur.current_class:
                        methods = cur.lookup_class_methods(cur.current_class) or {}
                        visible |= set(methods.keys())
                    cur = cur.parent
                # Include builtins when available
                from .interpreter import Interpreter as __Interp
                try:
                    _interp = __Interp()
                    visible |= set(_interp.globals.values.keys())
                except Exception:
                    pass
                close = difflib.get_close_matches(name, list(visible), n=1, cutoff=0.74)
                if close:
                    suggestion = close[0]
            except Exception:
                suggestion = None
            msg = f"Undefined name '{name}'"
            if suggestion and suggestion != name:
                msg += f" (did you mean '{suggestion}'?)"
            diags.append(Diagnostic(scope.filename, line_no, 'L1001', 'error', msg))
        else:
            # Attribute the read to the defining scope too (so module-level imports used in functions aren't flagged unused)
            cur: Optional[Scope] = scope
            while cur is not None and name not in cur.defs:
                cur = cur.parent
            if cur is not None:
                cur.reads.add(name)

    def walk_expr(expr: Expr, scope: Scope, cur_line: int = 0):
        from .ast_nodes import Binary as _Bin, Call as _Call, Index as _Idx, SliceExpr as _Slice, ListLiteral as _LL, DictLiteral as _DL, SetLiteral as _SL, TupleLiteral as _TL, InterpString as _IS, Unary as _Un, ListComprehension as _LC, DictComprehension as _DC, SetComprehension as _SC
        if isinstance(expr, Var):
            mark_read(expr.name, expr, scope, cur_line)
            return
        if isinstance(expr, _Bin):
            # attribute: left.attr (right side literal string)
            if expr.op == 'attr':
                # For attr chains, still walk left to gather reads; we don't need to walk right literal
                walk_expr(expr.left, scope, cur_line)
                return
            # Redundant boolean comparisons: x == true/false or x != true/false
            if expr.op in ('==', '!='):
                from .ast_nodes import Literal as __Lit
                # Normalize to (non-bool expr, bool literal)
                left_is_bool_lit = isinstance(expr.left, __Lit) and isinstance(getattr(expr.left, 'value', None), bool)
                right_is_bool_lit = isinstance(expr.right, __Lit) and isinstance(getattr(expr.right, 'value', None), bool)
                if left_is_bool_lit or right_is_bool_lit:
                    # Only warn when the other side is not a simple literal boolean (to avoid double-warn on constants)
                    other = expr.right if left_is_bool_lit else expr.left
                    if not (isinstance(other, __Lit) and isinstance(getattr(other, 'value', None), bool)):
                        diags.append(Diagnostic(scope.filename, cur_line or getattr(expr, 'line', 0) or 0, 'L3020', 'warning', 'Redundant boolean comparison'))
            walk_expr(expr.left, scope, cur_line)
            walk_expr(expr.right, scope, cur_line)
            return
        if isinstance(expr, _Call):
            # Prefer expression's own line if present
            ln = getattr(expr, 'line', 0) or cur_line
            walk_expr(expr.callee, scope, ln)
            for a in expr.args:
                walk_expr(a, scope, ln)
            # Duplicate keyword detection within a single call
            seen_kw: set[str] = set()
            for _k, v in expr.kw_args:
                if _k in seen_kw:
                    diags.append(Diagnostic(scope.filename, ln, 'L3010', 'error', f"Duplicate keyword argument '{_k}'"))
                else:
                    seen_kw.add(_k)
                walk_expr(v, scope, ln)
            for s in getattr(expr, 'star_args', []) or []:
                walk_expr(s, scope, ln)
            # Analyze **kwargs: if a mapping literal is provided, detect duplicates within it and conflicts with prior keywords
            prior_keys = set(seen_kw)
            for s in getattr(expr, 'kw_star_args', []) or []:
                # First, walk the expression
                walk_expr(s, scope, ln)
                from .ast_nodes import DictLiteral as __DL, Literal as __Lit
                if isinstance(s, __DL):
                    lit_keys: list[Any] = []
                    for (k, v) in s.entries:
                        # Only consider literal string keys; other key types are rare and harder to reason about statically
                        if isinstance(k, __Lit) and isinstance(k.value, str):
                            lit_keys.append(k.value)
                        # Still walk value for nested diagnostics
                        walk_expr(v, scope, ln)
                        # Walk key too to catch reads in expressions
                        walk_expr(k, scope, ln)
                    # Duplicates within the same mapping
                    seen_local: set[str] = set()
                    for k in lit_keys:
                        if k in seen_local:
                            diags.append(Diagnostic(scope.filename, ln, 'L3011', 'error', f"Duplicate keyword '{k}' inside ** mapping"))
                        else:
                            seen_local.add(k)
                    # Conflicts with earlier explicit keywords or earlier ** mappings
                    for k in seen_local:
                        if k in prior_keys:
                            diags.append(Diagnostic(scope.filename, ln, 'L3012', 'error', f"Conflicting keyword '{k}' from ** mapping duplicates an earlier argument"))
                    # Merge for subsequent mappings
                    prior_keys |= seen_local
            # Positional after keyword detection using preserved argument order
            try:
                seen_keyword_like = False
                for kind, _idx in getattr(expr, 'arg_order', []) or []:
                    if kind in ('kw', 'kwstar'):
                        seen_keyword_like = True
                    elif kind == 'pos' and seen_keyword_like:
                        diags.append(Diagnostic(scope.filename, ln, 'L3013', 'error', 'Positional argument follows keyword argument'))
                        break
            except Exception:
                pass
            # Basic call signature validation for known callees when no *args/**kwargs are present
            try:
                has_star = bool(getattr(expr, 'star_args', []) or [])
                has_kwstar = bool(getattr(expr, 'kw_star_args', []) or [])
                if not has_star and not has_kwstar:
                    # Resolve simple callee names or attribute calls on known classes/instances
                    from .ast_nodes import Var as __Var, Binary as __Bin, Literal as __Lit
                    callee_name: Optional[str] = None
                    method_name: Optional[str] = None
                    receiver_type: Optional[str] = None
                    # Helper to render a compact signature string from a FuncDef
                    def _fmt_sig(name: str, fn: FuncDef) -> str:
                        try:
                            parts: list[str] = []
                            for p in list(fn.params):
                                parts.append(p)
                            if getattr(fn, 'vararg', None):
                                parts.append('*' + getattr(fn, 'vararg'))
                            if getattr(fn, 'kwvar', None):
                                parts.append('**' + getattr(fn, 'kwvar'))
                            return f"{name}(" + ', '.join(parts) + ")"
                        except Exception:
                            return name + "(...)"
                    # case 1: direct function call by name
                    if isinstance(expr.callee, __Var):
                        callee_name = expr.callee.name
                    # case 2: attribute call X.m(...) where X is a class name or variable bound to a class
                    elif isinstance(expr.callee, __Bin) and expr.callee.op == 'attr' and isinstance(expr.callee.right, __Lit) and isinstance(expr.callee.right.value, str):
                        method_name = expr.callee.right.value
                        # Determine receiver type
                        left = expr.callee.left
                        if isinstance(left, __Var):
                            # If left is a class name
                            if scope.lookup_class_methods(left.name) is not None:
                                receiver_type = left.name
                            else:
                                # variable bound to a class instance?
                                vt = scope.lookup_vartype(left.name)
                                if vt is not None:
                                    receiver_type = vt
                                elif left.name == 'self' and scope.current_class:
                                    receiver_type = scope.current_class
                        elif isinstance(left, __Bin) and left.op == 'attr' and isinstance(left.left, __Var) and left.left.name == 'self' and isinstance(left.right, __Lit) and isinstance(left.right.value, str):
                            # self.attr.method(...): resolve attr type from nearest method scope
                            attr_name = left.right.value
                            # Walk up to the nearest method scope to read self_attr_types
                            cur_sc: Optional[Scope] = scope
                            while cur_sc is not None and not (cur_sc.kind == 'function' and cur_sc.current_class):
                                cur_sc = cur_sc.parent
                            if cur_sc is not None:
                                try:
                                    receiver_type = cur_sc.self_attr_types.get(attr_name)
                                except Exception:
                                    receiver_type = None
                        elif isinstance(left, _Call):
                            # super().method(...): resolve to immediate base of current class
                            try:
                                cal = left.callee
                                if isinstance(cal, __Var) and cal.name == 'super':
                                    has_any_arg = bool(left.args or left.kw_args or getattr(left, 'star_args', []) or getattr(left, 'kw_star_args', []))
                                    if not has_any_arg and scope.current_class:
                                        base = scope.lookup_class_base(scope.current_class)
                                        if base:
                                            receiver_type = base
                            except Exception:
                                pass
                        # else: cannot resolve
                    # Build known builtin signature table: (min_positional, max_positional, required_kw: set[str], optional_kw: set[str])
                    # For simplicity, functions that accept arbitrary keywords or varargs are not included.
                    # Builtin signatures are modeled as (min_pos, max_pos, required_kw, optional_kw) and render a short signature snippet for messages.
                    builtin_sigs: Dict[str, tuple[int, int, Set[str], Set[str]]] = {
                        # name: (min_pos, max_pos, required_kw, optional_kw)
                        'super': (0, 0, set(), set()),
                        'print': (0, 9999, set(), set()),
                        'len': (1, 1, set(), set()),
                        'range': (1, 3, set(), set()),
                        'int': (1, 1, set(), set()),
                        'float': (1, 1, set(), set()),
                        'str': (1, 1, set(), set()),
                        'input': (0, 1, set(), set()),
                        'sum': (1, 1, set(), set()),
                        'min': (1, 9999, set(), set()),
                        'max': (1, 9999, set(), set()),
                        'append': (2, 2, set(), set()),
                        'pop': (1, 2, set(), set()),
                        'join': (2, 2, set(), set()),
                        'split': (1, 2, set(), set()),
                        'replace': (3, 3, set(), set()),
                        'strip': (1, 1, set(), set()),
                        'lstrip': (1, 1, set(), set()),
                        'rstrip': (1, 1, set(), set()),
                        'find': (2, 2, set(), set()),
                        'count': (2, 2, set(), set()),
                        'upper': (1, 1, set(), set()),
                        'lower': (1, 1, set(), set()),
                        'title': (1, 1, set(), set()),
                        'splitlines': (1, 1, set(), set()),
                        'isdigit': (1, 1, set(), set()),
                        'isalpha': (1, 1, set(), set()),
                        'isspace': (1, 1, set(), set()),
                        'keys': (1, 1, set(), set()),
                        'values': (1, 1, set(), set()),
                        'items': (1, 1, set(), set()),
                        'get': (2, 3, set(), set()),
                        'union': (2, 2, set(), set()),
                        'intersection': (2, 2, set(), set()),
                        'difference': (2, 2, set(), set()),
                        'abs': (1, 1, set(), set()),
                        'enumerate': (1, 1, set(), set()),
                        'zip': (2, 2, set(), set()),
                        'type': (1, 1, set(), set()),
                        'set': (0, 1, set(), set()),
                        'bool': (1, 1, set(), set()),
                        'reversed': (1, 1, set(), set()),
                        'any': (1, 1, set(), set()),
                        'all': (1, 1, set(), set()),
                        # BuiltinFunction-based with keywords handled explicitly
                        'sorted': (1, 3, set(), {'key', 'reverse'}),  # allow positional for simplicity
                        'map': (2, 2, set(), set()),
                        'filter': (2, 2, set(), set()),
                        'reduce': (2, 3, set(), set()),
                        'startswith': (2, 2, set(), set()),
                        'endswith': (2, 2, set(), set()),
                        'read_text': (1, 2, set(), set()),
                        'write_text': (2, 3, set(), set()),
                        'json_loads': (1, 1, set(), set()),
                        'json_dumps': (1, 1, set(), set()),
                        'read_json': (1, 2, set(), set()),
                        'write_json': (2, 3, set(), set()),
                        'sleep': (1, 1, set(), set()),
                        'time_now': (0, 0, set(), set()),
                        'getenv': (1, 2, set(), set()),
                        'math_pi': (0, 0, set(), set()),
                    }
                    # Collect provided keywords
                    kw_names: List[str] = [k for (k, _v) in (expr.kw_args or [])]
                    pos_count = len(expr.args or [])
                    if callee_name:
                        # User-defined function in scope
                        target_fn = scope.lookup_funcdef(callee_name)
                        if target_fn is not None:
                            params = list(target_fn.params)
                            has_vararg = getattr(target_fn, 'vararg', None) is not None
                            has_kwvar = getattr(target_fn, 'kwvar', None) is not None
                            # Count required params (no defaults attached)
                            defaults_map = getattr(target_fn, '_default_exprs', {}) if hasattr(target_fn, '_default_exprs') else {}
                            required_params = [p for p in params if p not in defaults_map]
                            sig_str = _fmt_sig(callee_name, target_fn)
                            # Too many positionals: only when there is no vararg
                            if not has_vararg and pos_count > len(params):
                                diags.append(Diagnostic(scope.filename, ln, 'L3014', 'error', f"Too many positional arguments for '{sig_str}' (expected at most {len(params)}, got {pos_count})"))
                            # Unexpected keyword: only when there is no **kwvar
                            if not has_kwvar:
                                for kw in kw_names:
                                    if kw not in params:
                                        # Suggest closest parameter name when available and unambiguous
                                        suggestion = None
                                        try:
                                            if params:
                                                cands = list(params)
                                                best = difflib.get_close_matches(kw, cands, n=2, cutoff=0.74)
                                                if best:
                                                    top = best[0]
                                                    from difflib import SequenceMatcher as _SM
                                                    r_top = _SM(None, kw, top).ratio()
                                                    r_next = _SM(None, kw, best[1]).ratio() if len(best) > 1 else 0.0
                                                    if r_top - r_next >= 0.12:
                                                        suggestion = top
                                        except Exception:
                                            suggestion = None
                                        msg = f"Unexpected keyword '{kw}' for '{sig_str}'"
                                        if suggestion and suggestion != kw:
                                            msg += f" (did you mean '{suggestion}'?)"
                                        diags.append(Diagnostic(scope.filename, ln, 'L3016', 'error', msg))
                            # Multiple values for the same argument: positional covers a param that is also given as keyword
                            supplied_by_pos_ordered = params[:min(pos_count, len(params))]
                            for idx, pname in enumerate(supplied_by_pos_ordered):
                                if pname in kw_names:
                                    diags.append(Diagnostic(scope.filename, ln, 'L3017', 'error', f"Multiple values for argument '{pname}' for '{sig_str}'"))
                            # Missing required params when not supplied by kw
                            supplied_by_kw = set(kw_names)
                            supplied_by_pos = set(params[:min(pos_count, len(params))])
                            missing = [p for p in required_params if p not in supplied_by_pos and p not in supplied_by_kw]
                            if missing:
                                sample = ', '.join(f"'{m}'" for m in missing[:3])
                                more = '' if len(missing) <= 3 else f", and {len(missing)-3} more"
                                diags.append(Diagnostic(scope.filename, ln, 'L3015', 'error', f"Missing required argument(s) for '{sig_str}': {sample}{more}"))
                        else:
                            # Builtin
                            sig = builtin_sigs.get(callee_name)
                            if sig is not None:
                                min_pos, max_pos, req_kw, opt_kw = sig
                                def _fmt_builtin_sig(name: str) -> str:
                                    # Provide a compact human-readable signature for selected builtins
                                    match name:
                                        case 'sorted':
                                            return 'sorted(iterable, key=None, reverse=False)'
                                        case 'range':
                                            return 'range(start[, stop[, step]])'
                                        case 'len':
                                            return 'len(obj)'
                                        case 'super':
                                            return 'super()'
                                        case 'input':
                                            return 'input([prompt])'
                                        case 'int' | 'float' | 'str':
                                            return f'{name}(x)'
                                        case 'sum':
                                            return 'sum(iterable)'
                                        case 'min' | 'max':
                                            return f"{name}(a, [b, ...]) or {name}(iterable)"
                                        case 'map':
                                            return 'map(func, iterable)'
                                        case 'filter':
                                            return 'filter(func, iterable)'
                                        case 'reduce':
                                            return 'reduce(func, iterable[, initial])'
                                        case 'set':
                                            return 'set([iterable])'
                                        case 'bool':
                                            return 'bool(x)'
                                        case 'abs':
                                            return 'abs(x)'
                                        case 'enumerate':
                                            return 'enumerate(iterable)'
                                        case 'zip':
                                            return 'zip(a, b)'
                                        case 'type':
                                            return 'type(x)'
                                        case 'reversed':
                                            return 'reversed(seq)'
                                        case 'any' | 'all':
                                            return f'{name}(iterable)'
                                        case 'join':
                                            return 'join(sep, items)'
                                        case 'split':
                                            return 'split(s[, sep])'
                                        case 'replace':
                                            return 'replace(s, old, new)'
                                        case 'strip' | 'lstrip' | 'rstrip' | 'upper' | 'lower' | 'title' | 'splitlines' | 'isdigit' | 'isalpha' | 'isspace':
                                            return f'{name}(s)'
                                        case 'keys' | 'values' | 'items':
                                            return f'{name}(d)'
                                        case 'get':
                                            return 'get(d, key[, default])'
                                        case 'union' | 'intersection' | 'difference':
                                            return f'{name}(a, b)'
                                        case 'startswith':
                                            return 'startswith(s, prefix)'
                                        case 'endswith':
                                            return 'endswith(s, suffix)'
                                        case 'read_text':
                                            return 'read_text(path[, encoding])'
                                        case 'write_text':
                                            return 'write_text(path, data[, encoding])'
                                        case 'json_loads':
                                            return 'json_loads(s)'
                                        case 'json_dumps':
                                            return 'json_dumps(x)'
                                        case 'read_json':
                                            return 'read_json(path[, encoding])'
                                        case 'write_json':
                                            return 'write_json(path, data[, indent])'
                                        case 'sleep':
                                            return 'sleep(seconds)'
                                        case 'time_now':
                                            return 'time_now()'
                                        case 'getenv':
                                            return 'getenv(name[, default])'
                                        case 'math_pi':
                                            return 'math_pi'
                                    # fallback to name(...) if we don't have an explicit pretty form
                                    return name + '(...)'
                                if pos_count < min_pos:
                                    needed = min_pos
                                    sig_str = _fmt_builtin_sig(callee_name)
                                    diags.append(Diagnostic(scope.filename, ln, 'L3015', 'error', f"Missing required positional argument(s) for '{sig_str}' (expected at least {needed}, got {pos_count})"))
                                if pos_count > max_pos:
                                    sig_str = _fmt_builtin_sig(callee_name)
                                    diags.append(Diagnostic(scope.filename, ln, 'L3014', 'error', f"Too many positional arguments for '{sig_str}' (expected at most {max_pos}, got {pos_count})"))
                                # Validate keyword names for builtins we model
                                allowed_kw = set(req_kw) | set(opt_kw)
                                for kw in kw_names:
                                    if kw not in allowed_kw:
                                        sig_str = _fmt_builtin_sig(callee_name)
                                        # Suggest close match for modeled builtins with known keywords (unambiguous only)
                                        suggestion = None
                                        try:
                                            if allowed_kw:
                                                cands = list(allowed_kw)
                                                best = difflib.get_close_matches(kw, cands, n=2, cutoff=0.74)
                                                if best:
                                                    top = best[0]
                                                    from difflib import SequenceMatcher as _SM
                                                    r_top = _SM(None, kw, top).ratio()
                                                    r_next = _SM(None, kw, best[1]).ratio() if len(best) > 1 else 0.0
                                                    if r_top - r_next >= 0.12:
                                                        suggestion = top
                                        except Exception:
                                            suggestion = None
                                        msg = f"Unexpected keyword '{kw}' for '{sig_str}'"
                                        if suggestion and suggestion != kw:
                                            msg += f" (did you mean '{suggestion}'?)"
                                        diags.append(Diagnostic(scope.filename, ln, 'L3016', 'error', msg))
                                # Multiple values for builtin param if keyword overlaps with a provided positional slot within max_pos
                                # We'll approximate positional parameter names as p1, p2, ... for builtins unless we have explicit names.
                                # For modeled builtins with keyword choices (like sorted), overlapping positionals with same named kw is unlikely;
                                # we only warn when kw matches an allowed_kw and pos_count already provides that slot name 'reverse' or 'key'.
                                if callee_name == 'sorted':
                                    # sorted(iterable, key=None, reverse=False)
                                    # If key or reverse is provided by position and also as keyword, error
                                    # Position 2 -> key, position 3 -> reverse
                                    for kw in kw_names:
                                        if (kw == 'key' and pos_count >= 2) or (kw == 'reverse' and pos_count >= 3):
                                            sig_str = _fmt_builtin_sig(callee_name)
                                            diags.append(Diagnostic(scope.filename, ln, 'L3017', 'error', f"Multiple values for argument '{kw}' for '{sig_str}'"))
                                # Required keyword-only parameters if any
                                missing_kw = [k for k in req_kw if k not in kw_names]
                                if missing_kw:
                                    sample = ', '.join(f"'{m}'" for m in missing_kw[:3])
                                    more = '' if len(missing_kw) <= 3 else f", and {len(missing_kw)-3} more"
                                    sig_str = _fmt_builtin_sig(callee_name)
                                    diags.append(Diagnostic(scope.filename, ln, 'L3015', 'error', f"Missing required keyword(s) for '{sig_str}': {sample}{more}"))
                    # Method call validation on known receiver types
                    elif receiver_type and method_name:
                        # Resolve method in class map (consider base chaining)
                        def _find_method(cls_name: str, meth: str) -> Optional[FuncDef]:
                            # If we're inside the same class, walk up through enclosing scopes that belong to this class
                            if scope.current_class and scope.current_class == cls_name:
                                cur_sc: Optional[Scope] = scope
                                while cur_sc is not None and cur_sc.current_class == cls_name:
                                    if meth in cur_sc.func_defs:
                                        return cur_sc.func_defs[meth]
                                    cur_sc = cur_sc.parent
                            seen: set[str] = set()
                            cur_cls: Optional[str] = cls_name
                            while cur_cls and cur_cls not in seen:
                                seen.add(cur_cls)
                                methods = scope.lookup_class_methods(cur_cls) or {}
                                if meth in methods:
                                    return methods[meth]
                                cur_cls = scope.lookup_class_base(cur_cls) or None
                            return None
                        mdef = _find_method(receiver_type, method_name)
                        if mdef is None:
                            # Unknown method on known class/instance — add a cautious suggestion if a close match exists
                            candidates: set[str] = set()
                            # If inside the same class, include in-progress sibling method names
                            if scope.current_class and scope.current_class == receiver_type:
                                cur_sc: Optional[Scope] = scope
                                while cur_sc is not None and cur_sc.current_class == receiver_type:
                                    candidates |= set(cur_sc.func_defs.keys())
                                    cur_sc = cur_sc.parent
                            # Include declared methods from the class and its bases
                            seen_c: set[str] = set()
                            cur_c: Optional[str] = receiver_type
                            while cur_c and cur_c not in seen_c:
                                seen_c.add(cur_c)
                                methods_map = scope.lookup_class_methods(cur_c) or {}
                                candidates |= set(methods_map.keys())
                                cur_c = scope.lookup_class_base(cur_c) or None
                            suggestion = None
                            try:
                                if candidates:
                                    cand_list = list(candidates)
                                    best = difflib.get_close_matches(method_name, cand_list, n=2, cutoff=0.74)
                                    if best:
                                        top = best[0]
                                        from difflib import SequenceMatcher as _SM
                                        r_top = _SM(None, method_name, top).ratio()
                                        r_next = _SM(None, method_name, best[1]).ratio() if len(best) > 1 else 0.0
                                        if r_top - r_next >= 0.12:
                                            suggestion = top
                            except Exception:
                                suggestion = None
                            msg = f"Unknown method '{method_name}' for '{receiver_type}'"
                            if suggestion and suggestion != method_name:
                                msg += f" (did you mean '{suggestion}'?)"
                            diags.append(Diagnostic(scope.filename, ln, 'L3018', 'error', msg))
                        else:
                            params = list(mdef.params)
                            has_vararg = getattr(mdef, 'vararg', None) is not None
                            has_kwvar = getattr(mdef, 'kwvar', None) is not None
                            defaults_map = getattr(mdef, '_default_exprs', {}) if hasattr(mdef, '_default_exprs') else {}
                            required_params = [p for p in params if p not in defaults_map]
                            pos_count = len(expr.args or [])
                            kw_names: List[str] = [k for (k, _v) in (expr.kw_args or [])]
                            sig_str = _fmt_sig(method_name, mdef)
                            # Too many positionals only if no vararg
                            if not has_vararg and pos_count > len(params):
                                diags.append(Diagnostic(scope.filename, ln, 'L3014', 'error', f"Too many positional arguments for method '{sig_str}' (expected at most {len(params)}, got {pos_count})"))
                            # Unexpected keyword only if no **kwvar
                            if not has_kwvar:
                                for kw in kw_names:
                                    if kw not in params:
                                        # Suggest closest parameter name when available and unambiguous
                                        suggestion = None
                                        try:
                                            if params:
                                                cands = list(params)
                                                best = difflib.get_close_matches(kw, cands, n=2, cutoff=0.74)
                                                if best:
                                                    top = best[0]
                                                    from difflib import SequenceMatcher as _SM
                                                    r_top = _SM(None, kw, top).ratio()
                                                    r_next = _SM(None, kw, best[1]).ratio() if len(best) > 1 else 0.0
                                                    if r_top - r_next >= 0.12:
                                                        suggestion = top
                                        except Exception:
                                            suggestion = None
                                        msg = f"Unexpected keyword '{kw}' for method '{sig_str}'"
                                        if suggestion and suggestion != kw:
                                            msg += f" (did you mean '{suggestion}'?)"
                                        diags.append(Diagnostic(scope.filename, ln, 'L3016', 'error', msg))
                            supplied_by_pos_ordered = params[:min(pos_count, len(params))]
                            for idx, pname in enumerate(supplied_by_pos_ordered):
                                if pname in kw_names:
                                    diags.append(Diagnostic(scope.filename, ln, 'L3017', 'error', f"Multiple values for argument '{pname}' for method '{sig_str}'"))
                            supplied_by_kw = set(kw_names)
                            supplied_by_pos = set(params[:min(pos_count, len(params))])
                            missing = [p for p in required_params if p not in supplied_by_pos and p not in supplied_by_kw]
                            if missing:
                                sample = ', '.join(f"'{m}'" for m in missing[:3])
                                more = '' if len(missing) <= 3 else f", and {len(missing)-3} more"
                                diags.append(Diagnostic(scope.filename, ln, 'L3015', 'error', f"Missing required argument(s) for method '{sig_str}': {sample}{more}"))
            except Exception:
                pass
            return
        if isinstance(expr, _Idx):
            walk_expr(expr.sequence, scope, cur_line)
            walk_expr(expr.index, scope, cur_line)
            return
        if isinstance(expr, _Slice):
            walk_expr(expr.sequence, scope, cur_line)
            if expr.start: walk_expr(expr.start, scope, cur_line)
            if expr.end: walk_expr(expr.end, scope, cur_line)
            if expr.step:
                # Detect zero slice step which is a runtime error
                from .ast_nodes import Literal as _Lit
                if isinstance(expr.step, _Lit) and isinstance(expr.step.value, int) and expr.step.value == 0:
                    diags.append(Diagnostic(scope.filename, cur_line or getattr(expr.step, 'line', 0) or 0, 'L3009', 'error', 'Slice step is zero (invalid)'))
                walk_expr(expr.step, scope, cur_line)
            return
        if isinstance(expr, _LL):
            for e in expr.elements:
                walk_expr(e, scope, cur_line)
            return
        if isinstance(expr, _DL):
            # Duplicate dict key detection for literal keys
            seen: dict[Any, int] = {}
            for k, v in expr.entries:
                walk_expr(k, scope, cur_line)
                walk_expr(v, scope, cur_line)
                from .ast_nodes import Literal as _Lit
                if isinstance(k, _Lit) and isinstance(k.value, (str, int, float, bool)):
                    key = k.value
                    if key in seen:
                        diags.append(Diagnostic(scope.filename, getattr(k, 'line', 0) or 0, 'L3001', 'warning', f"Duplicate dict key: {repr(key)} (previous at index {seen[key]})"))
                    else:
                        seen[key] = len(seen)
            return
        if isinstance(expr, _SL):
            for e in expr.elements:
                walk_expr(e, scope, cur_line)
            return
        if isinstance(expr, _TL):
            for e in expr.elements:
                walk_expr(e, scope, cur_line)
            return
        if isinstance(expr, _IS):
            for p in expr.parts:
                walk_expr(p, scope, cur_line)
            return
        if isinstance(expr, _Un):
            walk_expr(expr.right, scope, cur_line)
            return
        # Comprehensions: analyze clause vars and mark unused ones
        if isinstance(expr, _LC):
            # Build a single comp scope to hold clause vars and reads
            comp_scope = Scope('block', scope, filename)
            # Helper to define a var in comp scope (with builtin shadow warning)
            def _define_comp_var(name: str):
                if name:
                    _warn_builtin_shadow(name, comp_scope, cur_line)
                    comp_scope.defs.add(name)
            # First clause
            walk_expr(expr.iterable, scope, cur_line)
            _define_comp_var(expr.var)
            if expr.condition:
                walk_expr(expr.condition, comp_scope, cur_line)
            # Extra clauses in order
            for c in getattr(expr, 'extra_clauses', []) or []:
                # Subsequent clause iterables can read earlier vars
                walk_expr(c.iterable, comp_scope, cur_line)
                _define_comp_var(c.var)
                if c.condition:
                    walk_expr(c.condition, comp_scope, cur_line)
            # Final expression can read any defined clause vars
            walk_expr(expr.expr, comp_scope, cur_line)
            # Report unused comprehension variables (ignore underscore-prefixed)
            for name in sorted(comp_scope.defs):
                if name.startswith('_'):
                    continue
                if name not in comp_scope.reads:
                    diags.append(Diagnostic(filename, cur_line or 0, 'L2010', 'warning', f"Unused comprehension variable '{name}'"))
            return
        if isinstance(expr, _DC):
            comp_scope = Scope('block', scope, filename)
            def _define_comp_var(name: str):
                if name:
                    _warn_builtin_shadow(name, comp_scope, cur_line)
                    comp_scope.defs.add(name)
            walk_expr(expr.iterable, scope, cur_line)
            _define_comp_var(expr.var)
            if expr.condition:
                walk_expr(expr.condition, comp_scope, cur_line)
            for c in getattr(expr, 'extra_clauses', []) or []:
                walk_expr(c.iterable, comp_scope, cur_line)
                _define_comp_var(c.var)
                if c.condition:
                    walk_expr(c.condition, comp_scope, cur_line)
            # key and value can read clause vars
            walk_expr(expr.key, comp_scope, cur_line)
            walk_expr(expr.value, comp_scope, cur_line)
            for name in sorted(comp_scope.defs):
                if name.startswith('_'):
                    continue
                if name not in comp_scope.reads:
                    diags.append(Diagnostic(filename, cur_line or 0, 'L2010', 'warning', f"Unused comprehension variable '{name}'"))
            return
        if isinstance(expr, _SC):
            comp_scope = Scope('block', scope, filename)
            def _define_comp_var(name: str):
                if name:
                    _warn_builtin_shadow(name, comp_scope, cur_line)
                    comp_scope.defs.add(name)
            walk_expr(expr.iterable, scope, cur_line)
            _define_comp_var(expr.var)
            if expr.condition:
                walk_expr(expr.condition, comp_scope, cur_line)
            for c in getattr(expr, 'extra_clauses', []) or []:
                walk_expr(c.iterable, comp_scope, cur_line)
                _define_comp_var(c.var)
                if c.condition:
                    walk_expr(c.condition, comp_scope, cur_line)
            walk_expr(expr.expr, comp_scope, cur_line)
            for name in sorted(comp_scope.defs):
                if name.startswith('_'):
                    continue
                if name not in comp_scope.reads:
                    diags.append(Diagnostic(filename, cur_line or 0, 'L2010', 'warning', f"Unused comprehension variable '{name}'"))
            return

    def walk_block(block: Block, scope: Scope):
        terminated = False
        # Precompute whether this block contains any non-Pass statement; used for redundant-pass detection
        has_non_pass_stmt = any(not isinstance(x, PassStmt) for x in block.statements)
        for s in block.statements:
            sline = getattr(s, 'line', 0) or 0
            # Flag redundant 'pass' when this block has any other statement besides pass
            if isinstance(s, PassStmt) and has_non_pass_stmt:
                diags.append(Diagnostic(scope.filename, sline, 'L3032', 'warning', 'Redundant pass statement'))
            if terminated:
                diags.append(Diagnostic(scope.filename, getattr(s, 'line', 0) or 0, 'L3004', 'warning', 'Unreachable code'))
                # Still walk to discover nested issues, but flag once per statement
                walk_stmt(s, scope)
                continue
            walk_stmt(s, scope)
            from .ast_nodes import Return as _R, RaiseStmt as _Ra, Break as _B, Continue as _C
            if isinstance(s, (_R, _Ra, _B, _C)):
                terminated = True

    walk_block(block, root)
    # After traversal, flag unused imports at module level
    for name in sorted(import_defs):
        if name not in root.reads:
            dline = import_lines.get(name, 0)
            diags.append(Diagnostic(filename, dline, 'L2006', 'warning', f"Unused import '{name}'"))
    # Unused module-level variables (simple assignments/destructures only)
    for name in sorted(module_assigned_vars):
        if name not in root.reads:
            if name.startswith('_') or (name.startswith('__') and name.endswith('__')):
                continue
            dline = module_assigned_lines.get(name, 0)
            diags.append(Diagnostic(filename, dline, 'L2009', 'warning', f"Unused module variable '{name}'"))
    return diags


def lint_source(src: str, filename: str = "<stdin>", *, rules: Optional[Dict[str, bool]] = None) -> List[Diagnostic]:
    from .lexer import Lexer
    from .parser import Parser
    # Normalize and parse once
    _clean = preprocess_source(src)
    suppressions = compute_suppressions(_clean)
    toks = Lexer(_clean).lex()
    prog = Parser(toks).parse()
    # Lint using the shared path
    return lint_ast(prog, filename, rules=rules, suppressions=suppressions)
