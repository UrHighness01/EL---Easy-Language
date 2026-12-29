from __future__ import annotations

from dataclasses import replace as _dc_replace
from typing import List, Tuple, Any, cast

from .ast_nodes import (
    Block,
    Stmt,
    Expr,
    ExprStmt,
    Assign,
    DestructureAssign,
    DestructureAssignNested,
    AttrAssign,
    If,
    While,
    For,
    FuncDef,
    ClassDef,
    Return,
    Break,
    Continue,
    PassStmt,
    AssertStmt,
    RaiseStmt,
    TryExcept,
    ImportStmt,
    FromImportStmt,
    With,
    Match,
    Case,
    Pattern,
    Literal,
    Var,
    Unary,
    Binary,
    Call,
    Index,
    SliceExpr,
    ListLiteral,
    DictLiteral,
    SetLiteral,
    TupleLiteral,
    InterpString,
    ListComprehension,
    DictComprehension,
    SetComprehension,
)

# Optimizer guardrail defaults (overridable via set_optimizer_limits)
_MAX_STR_CONCAT_LEN = 1024       # Maximum length of folded string concatenation result
_MAX_INTERP_JOIN_LEN = 4096      # Maximum length of folded interpolated string result
_MAX_MEMBERSHIP_RHS_LEN = 64     # Maximum size of RHS collection/string for folding `in`
_MAX_STRING_REPL_LEN = 4096      # Maximum length of folded string replication result
_MAX_SEQ_REPL_ELEMS = 4096       # Maximum total elements for folded list/tuple replication
_MAX_SEQ_CONCAT_ELEMS = 4096     # Maximum total elements for folded list/tuple concatenation
_MAX_REDUCE_ELEMS = 1024         # Maximum elements for folding reductions like sum()

# Per-fold-family toggles (default enabled)
_FOLD_SHORT_CIRCUIT = True
_FOLD_NOT_BOOL = True
_FOLD_LEN = True
_FOLD_STR_METHODS = True
_FOLD_CONCAT = True
_FOLD_MEMBERSHIP = True
_FOLD_INTERP = True
_FOLD_STR_REPL = True
_FOLD_SLICING = True
_FOLD_SEQ_REPL = True
_FOLD_SEQ_CONCAT = True
_FOLD_SUM = True
_FOLD_ANY_ALL = True
_FOLD_MIN_MAX = True
_FOLD_SORTED = True
_FOLD_DICT_GET = True
_FOLD_RANGE = True
_FOLD_BOOL = True
_FOLD_REVERSED = True
_FOLD_CASTS = True
_FOLD_SET = True
_FOLD_MATH = True
_FOLD_SET_OPS = True
_FOLD_CHAINED_CMP = True


def set_optimizer_limits(*, max_str_concat_len: int | None = None, max_interp_join_len: int | None = None, max_membership_rhs_len: int | None = None, max_string_repl_len: int | None = None, max_seq_repl_elems: int | None = None, max_seq_concat_elems: int | None = None, max_reduce_elems: int | None = None) -> None:
    """Override optimizer guardrails for this process.

    Pass None to leave a value unchanged.
    """
    global _MAX_STR_CONCAT_LEN, _MAX_INTERP_JOIN_LEN, _MAX_MEMBERSHIP_RHS_LEN, _MAX_STRING_REPL_LEN, _MAX_SEQ_REPL_ELEMS, _MAX_SEQ_CONCAT_ELEMS, _MAX_REDUCE_ELEMS
    if max_str_concat_len is not None:
        try:
            _MAX_STR_CONCAT_LEN = max(0, int(max_str_concat_len))
        except Exception:
            pass
    if max_interp_join_len is not None:
        try:
            _MAX_INTERP_JOIN_LEN = max(0, int(max_interp_join_len))
        except Exception:
            pass
    if max_membership_rhs_len is not None:
        try:
            _MAX_MEMBERSHIP_RHS_LEN = max(0, int(max_membership_rhs_len))
        except Exception:
            pass
    if max_string_repl_len is not None:
        try:
            _MAX_STRING_REPL_LEN = max(0, int(max_string_repl_len))
        except Exception:
            pass
    if max_seq_repl_elems is not None:
        try:
            _MAX_SEQ_REPL_ELEMS = max(0, int(max_seq_repl_elems))
        except Exception:
            pass
    if max_seq_concat_elems is not None:
        try:
            _MAX_SEQ_CONCAT_ELEMS = max(0, int(max_seq_concat_elems))
        except Exception:
            pass
    if max_reduce_elems is not None:
        try:
            _MAX_REDUCE_ELEMS = max(0, int(max_reduce_elems))
        except Exception:
            pass


def set_optimizer_options(*,
    fold_short_circuit: bool | None = None,
    fold_not_bool: bool | None = None,
    fold_len: bool | None = None,
    fold_str_methods: bool | None = None,
    fold_concat: bool | None = None,
    fold_membership: bool | None = None,
    fold_interp: bool | None = None,
    fold_string_repl: bool | None = None,
    fold_slicing: bool | None = None,
    fold_seq_repl: bool | None = None,
    fold_seq_concat: bool | None = None,
    fold_sum: bool | None = None,
    fold_any_all: bool | None = None,
    fold_min_max: bool | None = None,
    fold_sorted: bool | None = None,
    fold_dict_get: bool | None = None,
    fold_range: bool | None = None,
    fold_bool: bool | None = None,
    fold_reversed: bool | None = None,
    fold_casts: bool | None = None,
    fold_set: bool | None = None,
    fold_math: bool | None = None,
    fold_set_ops: bool | None = None,
    fold_chained_cmp: bool | None = None,
) -> None:
    """Enable/disable specific optimizer folds for this process."""
    global _FOLD_SHORT_CIRCUIT, _FOLD_NOT_BOOL, _FOLD_LEN, _FOLD_STR_METHODS, _FOLD_CONCAT, _FOLD_MEMBERSHIP, _FOLD_INTERP, _FOLD_STR_REPL, _FOLD_SLICING, _FOLD_SEQ_REPL, _FOLD_SEQ_CONCAT, _FOLD_SUM, _FOLD_ANY_ALL, _FOLD_MIN_MAX, _FOLD_SORTED, _FOLD_DICT_GET, _FOLD_RANGE, _FOLD_BOOL, _FOLD_REVERSED, _FOLD_CASTS, _FOLD_SET, _FOLD_MATH, _FOLD_SET_OPS, _FOLD_CHAINED_CMP
    if fold_short_circuit is not None:
        _FOLD_SHORT_CIRCUIT = bool(fold_short_circuit)
    if fold_not_bool is not None:
        _FOLD_NOT_BOOL = bool(fold_not_bool)
    if fold_len is not None:
        _FOLD_LEN = bool(fold_len)
    if fold_str_methods is not None:
        _FOLD_STR_METHODS = bool(fold_str_methods)
    if fold_concat is not None:
        _FOLD_CONCAT = bool(fold_concat)
    if fold_membership is not None:
        _FOLD_MEMBERSHIP = bool(fold_membership)
    if fold_interp is not None:
        _FOLD_INTERP = bool(fold_interp)
    if fold_string_repl is not None:
        _FOLD_STR_REPL = bool(fold_string_repl)
    if fold_slicing is not None:
        _FOLD_SLICING = bool(fold_slicing)
    if fold_seq_repl is not None:
        _FOLD_SEQ_REPL = bool(fold_seq_repl)
    if fold_seq_concat is not None:
        _FOLD_SEQ_CONCAT = bool(fold_seq_concat)
    if fold_sum is not None:
        _FOLD_SUM = bool(fold_sum)
    if fold_any_all is not None:
        _FOLD_ANY_ALL = bool(fold_any_all)
    if fold_min_max is not None:
        _FOLD_MIN_MAX = bool(fold_min_max)
    if fold_sorted is not None:
        _FOLD_SORTED = bool(fold_sorted)
    if fold_dict_get is not None:
        _FOLD_DICT_GET = bool(fold_dict_get)
    if fold_range is not None:
        _FOLD_RANGE = bool(fold_range)
    if fold_bool is not None:
        _FOLD_BOOL = bool(fold_bool)
    if fold_reversed is not None:
        _FOLD_REVERSED = bool(fold_reversed)
    if fold_casts is not None:
        _FOLD_CASTS = bool(fold_casts)
    if fold_set is not None:
        _FOLD_SET = bool(fold_set)
    if fold_math is not None:
        _FOLD_MATH = bool(fold_math)
    if fold_set_ops is not None:
        _FOLD_SET_OPS = bool(fold_set_ops)
    if fold_chained_cmp is not None:
        _FOLD_CHAINED_CMP = bool(fold_chained_cmp)


def _is_literal(e: Expr) -> bool:
    return isinstance(e, Literal)


def _fold_unary(e: Unary) -> Expr:
    r = optimize_expr(e.right)
    if isinstance(r, Literal):
        if e.op == '-':
            try:
                v = cast(Any, r.value)
                return Literal(-v)
            except Exception:
                return Unary(e.op, r)
        if e.op == 'not':
            if _FOLD_NOT_BOOL:
                try:
                    # Only fold when underlying is a simple truthy/falsy literal or boolean
                    return Literal(not bool(r.value))
                except Exception:
                    return Unary(e.op, r)
    return Unary(e.op, r)


def _fold_binary(e: Binary) -> Expr:
    # Special-case attribute access: don't touch
    if e.op == 'attr':
        left = optimize_expr(e.left)
        right = optimize_expr(e.right)
        return Binary(left, e.op, right)
    # Fold chained comparisons like 1 < 2 < 3 when all operands are literals
    if _FOLD_CHAINED_CMP and e.op in ('<', '<=', '>', '>='):
        # Reconstruct the chain from the original AST shape: (((a op1 b) op2 c) op3 d)
        ops_rev: list[str] = []
        operands_rev: list[Expr] = []
        cur: Expr = e  # type: ignore[assignment]
        from .ast_nodes import Binary as _Bin
        while isinstance(cur, _Bin) and cur.op in ('<', '<=', '>', '>='):
            ops_rev.append(cur.op)
            operands_rev.append(cur.right)
            cur = cur.left
        # Only a chain if we encountered at least two comparison operators
        if len(ops_rev) >= 2:
            operands = list(reversed(operands_rev))
            operands.insert(0, cur)  # leftmost
            # Try to fold operands to literals individually
            try:
                vals: list[Any] = []
                for ex in operands:
                    ox = optimize_expr(ex)
                    if not isinstance(ox, Literal):
                        vals = []
                        break
                    vals.append(cast(Any, ox.value))
                if vals:
                    ops = list(reversed(ops_rev))
                    res = True
                    for i, op in enumerate(ops):
                        a = vals[i]
                        b = vals[i + 1]
                        ok = (
                            (a < b) if op == '<' else
                            (a <= b) if op == '<=' else
                            (a > b) if op == '>' else
                            (a >= b)
                        )
                        if not ok:
                            res = False
                            break
                    return Literal(bool(res))
            except Exception:
                # Fall through to normal binary folding if anything goes wrong
                pass
    # Fold chained boolean 'and'/'or' when all operands are literals
    if _FOLD_SHORT_CIRCUIT and e.op in ('and', 'or'):
        from .ast_nodes import Binary as _Bin
        ops_rev: list[str] = []
        operands_rev: list[Expr] = []
        cur: Expr = e
        while isinstance(cur, _Bin) and cur.op == e.op:
            ops_rev.append(cur.op)
            operands_rev.append(cur.right)
            cur = cur.left
        if len(ops_rev) >= 1:  # at least binary op present
            operands = list(reversed(operands_rev))
            operands.insert(0, cur)
            # Try to fold when every operand becomes a literal
            try:
                lits: list[Literal] = []
                for ex in operands:
                    ox = optimize_expr(ex)
                    if not isinstance(ox, Literal):
                        lits = []
                        break
                    lits.append(ox)
                if lits:
                    # Python's and/or return an OPERAND, not a bool: `2 and 3`
                    # is 3, `0 and 5` is 0, `"a" or "b"` is "a", `0 or ""` is
                    # "". Returning Literal(True/False) here changed the value
                    # (e.g. 2 and 3 became True, 0 and 5 became False).
                    if e.op == 'and':
                        for lit in lits:
                            try:
                                if not bool(cast(Any, lit.value)):
                                    return lit
                            except Exception:
                                return Binary(lit, e.op, lits[-1])  # fallback
                        return lits[-1]
                    else:  # 'or'
                        for lit in lits:
                            try:
                                if bool(cast(Any, lit.value)):
                                    return lit
                            except Exception:
                                return Binary(lit, e.op, lits[-1])
                        return lits[-1]
            except Exception:
                pass
    l = optimize_expr(e.left)
    r = optimize_expr(e.right)
    # Short-circuit boolean operators when left is a literal
    if _FOLD_SHORT_CIRCUIT and isinstance(l, Literal) and e.op in ('and', 'or'):
        if e.op == 'and':
            # Falsy and X => the falsy lhs value (`0 and x` is 0, not False);
            # truthy and X => X
            if bool(l.value) is False:
                return l
            else:
                return r
        else:  # 'or'
            # Truthy or X => the truthy lhs value (`2 or x` is 2, not True);
            # falsy or X => X
            if bool(l.value) is True:
                return l
            else:
                return r
    if isinstance(l, Literal) and isinstance(r, Literal):
        try:
            if e.op == '+':
                lv, rv = cast(Any, l.value), cast(Any, r.value)
                # Apply a size guardrail for string concatenation to avoid giant constants
                if isinstance(lv, str) and isinstance(rv, str):
                    if not _FOLD_CONCAT:
                        return Binary(l, e.op, r)
                    if len(lv) + len(rv) > _MAX_STR_CONCAT_LEN:
                        return Binary(l, e.op, r)
                return Literal(lv + rv)
            if e.op == '-':
                lv, rv = cast(Any, l.value), cast(Any, r.value)
                return Literal(lv - rv)
            if e.op == '*':
                lv, rv = cast(Any, l.value), cast(Any, r.value)
                # Only safely fold string replication with small integer
                if isinstance(lv, str) and isinstance(rv, int):
                    if not _FOLD_STR_REPL:
                        return Binary(l, e.op, r)
                    if len(lv) * rv <= _MAX_STRING_REPL_LEN:
                        return Literal(lv * rv)
                    return Binary(l, e.op, r)
                if isinstance(lv, int) and isinstance(rv, str):
                    if not _FOLD_STR_REPL:
                        return Binary(l, e.op, r)
                    if len(rv) * lv <= _MAX_STRING_REPL_LEN:
                        return Literal(rv * lv)
                    return Binary(l, e.op, r)
                # Other types (e.g., list*int) are left untouched unless runtime supports it
                return Binary(l, e.op, r)
            if e.op == '/':
                lv, rv = cast(Any, l.value), cast(Any, r.value)
                return Literal(lv / rv)
            if e.op == '//':
                lv, rv = cast(Any, l.value), cast(Any, r.value)
                return Literal(lv // rv)
            if e.op == '%':
                lv, rv = cast(Any, l.value), cast(Any, r.value)
                return Literal(lv % rv)
            if e.op == '**':
                lv, rv = cast(Any, l.value), cast(Any, r.value)
                return Literal(lv ** rv)
            if e.op == '==':
                return Literal(l.value == r.value)
            if e.op == '!=':
                return Literal(l.value != r.value)
            if e.op == '<':
                lv, rv = cast(Any, l.value), cast(Any, r.value)
                return Literal(lv < rv)
            if e.op == '<=':
                lv, rv = cast(Any, l.value), cast(Any, r.value)
                return Literal(lv <= rv)
            if e.op == '>':
                lv, rv = cast(Any, l.value), cast(Any, r.value)
                return Literal(lv > rv)
            if e.op == '>=':
                lv, rv = cast(Any, l.value), cast(Any, r.value)
                return Literal(lv >= rv)
            if e.op == 'in':
                lv, rv = cast(Any, l.value), cast(Any, r.value)
                # Size guardrails: only fold when the right-hand collection is small
                def _ok_size(x: Any) -> bool:
                    try:
                        if isinstance(x, (list, tuple, set, dict)):
                            return len(x) <= _MAX_MEMBERSHIP_RHS_LEN
                        if isinstance(x, str):
                            return len(x) <= _MAX_MEMBERSHIP_RHS_LEN
                    except Exception:
                        return False
                    return False
                if _FOLD_MEMBERSHIP and _ok_size(rv):
                    return Literal(lv in rv)
                else:
                    return Binary(l, e.op, r)
        except Exception:
            return Binary(l, e.op, r)
    # Handle sequence replication when one side is a literal int and the other is a literal list/tuple AST
    if e.op == '*' and _FOLD_SEQ_REPL:
        from .ast_nodes import ListLiteral as _LL, TupleLiteral as _TL, Literal as _Lit
        # list/tuple * int
        if isinstance(l, (_LL, _TL)) and isinstance(r, Literal) and isinstance(r.value, int):
            # Safe only if all elements are literal values
            elems = l.elements if isinstance(l, _LL) else l.elements
            if all(isinstance(el, _Lit) for el in elems):
                count = max(0, int(r.value))
                total = len(elems) * count
                if total <= _MAX_SEQ_REPL_ELEMS:
                    new_elems = list(elems) * count
                    return _LL(new_elems) if isinstance(l, _LL) else _TL(new_elems)
        # int * list/tuple
        if isinstance(l, Literal) and isinstance(l.value, int) and isinstance(r, (_LL, _TL)):
            elems = r.elements
            if all(isinstance(el, _Lit) for el in elems):
                count = max(0, int(l.value))
                total = len(elems) * count
                if total <= _MAX_SEQ_REPL_ELEMS:
                    new_elems = list(elems) * count
                    return _LL(new_elems) if isinstance(r, _LL) else _TL(new_elems)
    # Handle list/tuple concatenation when both sides are literal AST nodes of same kind
    if e.op == '+' and _FOLD_SEQ_CONCAT:
        from .ast_nodes import ListLiteral as _LL, TupleLiteral as _TL, Literal as _Lit
        if isinstance(l, _LL) and isinstance(r, _LL):
            elems = l.elements + r.elements
            if len(elems) <= _MAX_SEQ_CONCAT_ELEMS:
                return _LL(elems)
        if isinstance(l, _TL) and isinstance(r, _TL):
            elems = l.elements + r.elements
            if len(elems) <= _MAX_SEQ_CONCAT_ELEMS:
                return _TL(elems)
    # Handle membership when LHS is a literal and RHS is a literal-collection AST node
    if isinstance(l, Literal) and e.op == 'in':
        from .ast_nodes import ListLiteral as _LL, TupleLiteral as _TL, SetLiteral as _SL, DictLiteral as _DL, Literal as _Lit
        rv_obj: Any | None = None
        if isinstance(r, _LL):
            if all(isinstance(el, _Lit) for el in r.elements):
                rv_obj = [cast(_Lit, el).value for el in r.elements]
        elif isinstance(r, _TL):
            if all(isinstance(el, _Lit) for el in r.elements):
                rv_obj = tuple(cast(_Lit, el).value for el in r.elements)
        elif isinstance(r, _SL):
            if all(isinstance(el, _Lit) for el in r.elements):
                rv_obj = {cast(_Lit, el).value for el in r.elements}
        elif isinstance(r, _DL):
            if all(isinstance(k, _Lit) for (k, _v) in r.entries):
                rv_obj = {cast(_Lit, k).value for (k, _v) in r.entries}
        if rv_obj is not None and _FOLD_MEMBERSHIP:
            try:
                size_ok = False
                try:
                    size_ok = len(rv_obj) <= _MAX_MEMBERSHIP_RHS_LEN
                except Exception:
                    size_ok = False
                if size_ok:
                    return Literal(cast(Any, l.value) in rv_obj)
            except Exception:
                pass
        return Binary(l, e.op, r)
    return Binary(l, e.op, r)

    # Note: additional folds below are handled earlier return paths


def _fold_interp_string(e: InterpString) -> Expr:
    parts: List[Expr] = [optimize_expr(p) for p in e.parts]
    # If all parts boil down to Literal strings, join them
    if _FOLD_INTERP and all(isinstance(p, Literal) and isinstance(p.value, str) for p in parts):
        # Cast is safe due to the guard above
        s = ''.join(cast(Any, p).value for p in parts)
        # Size guardrail: avoid folding to a very large string constant
        if len(s) > _MAX_INTERP_JOIN_LEN:
            return InterpString(parts)
        return Literal(s)
    return InterpString(parts)


def optimize_expr(e: Expr) -> Expr:
    if isinstance(e, Literal):
        return e
    if isinstance(e, Var):
        return e
    if isinstance(e, Unary):
        return _fold_unary(e)
    if isinstance(e, Binary):
        return _fold_binary(e)
    from .ast_nodes import ChainedComparison as _ChainedCmp
    if isinstance(e, _ChainedCmp):
        operands = [optimize_expr(o) for o in e.operands]
        negate = list(getattr(e, 'negate', None) or [False] * len(e.ops))
        # Only fold the purely-relational, non-negated case (<,<=,>,>=):
        # '==' needs the same dunder-dispatch-aware equality the
        # interpreter uses (not Python's own `==`), and 'in'/'is' can
        # invoke __contains__/arbitrary identity even for seemingly
        # literal operands, so this intentionally leaves those (and any
        # `not in`/`is not` link) unfolded rather than risk folding to
        # the wrong value.
        if _FOLD_CHAINED_CMP and not any(negate) and all(op in ('<', '<=', '>', '>=') for op in e.ops):
            try:
                if all(isinstance(o, Literal) for o in operands):
                    vals = [cast(Any, cast(Literal, o).value) for o in operands]
                    res = True
                    for i, op in enumerate(e.ops):
                        a, b = vals[i], vals[i + 1]
                        ok = (
                            (a < b) if op == '<' else
                            (a <= b) if op == '<=' else
                            (a > b) if op == '>' else
                            (a >= b)
                        )
                        if not ok:
                            res = False
                            break
                    return Literal(bool(res))
            except Exception:
                pass
        return _ChainedCmp(operands, list(e.ops), negate)
    if isinstance(e, Call):
        cal = optimize_expr(e.callee)
        args = [optimize_expr(a) for a in e.args]
        kwargs = [(k, optimize_expr(v)) for k, v in e.kw_args]
        star_args = [optimize_expr(s) for s in getattr(e, 'star_args', []) or []]
        kw_star_args = [optimize_expr(s) for s in getattr(e, 'kw_star_args', []) or []]
        # Fold len on literals (strings, lists, tuples, sets, dicts) when safe
        if (
            isinstance(cal, Var) and cal.name == 'len' and
            not kwargs and not star_args and not kw_star_args and len(args) == 1
        ):
            from .ast_nodes import Spread as _Spread
            arg0 = args[0]
            if isinstance(arg0, Literal) and isinstance(arg0.value, str):
                return Literal(len(cast(Any, arg0.value)))
            if isinstance(arg0, ListLiteral):
                # `[*xs, 1]` contributes the spread's runtime length, not 1.
                if not any(isinstance(el, _Spread) for el in arg0.elements):
                    return Literal(len(arg0.elements))
            if isinstance(arg0, TupleLiteral):
                if not any(isinstance(el, _Spread) for el in arg0.elements):
                    return Literal(len(arg0.elements))
            if isinstance(arg0, SetLiteral):
                # Set literals dedup identical values: len({1, 1, 2}) == 2,
                # not the 3 elements written. Only fold all-literal,
                # spread-free displays.
                if (not any(isinstance(el, _Spread) for el in arg0.elements)
                        and all(isinstance(el, Literal) for el in arg0.elements)):
                    try:
                        return Literal(len({cast(Any, el).value for el in arg0.elements}))
                    except Exception:
                        pass
            if isinstance(arg0, DictLiteral):
                # Duplicate literal keys collapse (last wins), and a
                # `**spread` entry (key None) has a runtime-dependent size.
                if all(k is not None and isinstance(k, Literal) for (k, _v) in arg0.entries):
                    try:
                        return Literal(len({cast(Any, k).value for (k, _v) in arg0.entries}))
                    except Exception:
                        pass
        # Safe folding of simple literal method calls, like " ".strip()
        try:
            from .ast_nodes import Binary as _Bin
            if (
                isinstance(cal, _Bin) and cal.op == 'attr' and
                isinstance(cal.left, Literal) and isinstance(cal.right, Literal) and isinstance(cal.right.value, str) and
                not kwargs and not star_args and not kw_star_args
            ):
                recv = cal.left.value
                attr = cal.right.value
                if isinstance(recv, str):
                    # Zero-arg string methods
                    if attr in {'strip', 'lstrip', 'rstrip', 'lower', 'upper', 'title', 'splitlines', 'isdigit', 'isalpha', 'isspace'} and not args:
                        folded = getattr(recv, attr)()
                        return Literal(folded)
                    # One-arg predicates startswith/endswith
                    if attr in {'startswith', 'endswith'} and len(args) == 1 and isinstance(args[0], Literal):
                        prefix = args[0].value
                        try:
                            # Only fold real str prefixes: CPython raises
                            # TypeError for non-str args, and str(prefix)
                            # coercion would turn that into False.
                            if isinstance(prefix, str):
                                if attr == 'startswith':
                                    return Literal(recv.startswith(prefix))
                                else:
                                    return Literal(recv.endswith(prefix))
                        except Exception:
                            pass
                    # One-arg search/counter methods find/count
                    if attr in {'find', 'count'} and len(args) == 1 and isinstance(args[0], Literal):
                        sub = args[0].value
                        try:
                            if isinstance(sub, str):
                                if attr == 'find':
                                    return Literal(recv.find(sub))
                                else:
                                    return Literal(recv.count(sub))
                        except Exception:
                            pass
                    # Two-arg string method replace(old, new)
                    if attr == 'replace' and len(args) == 2 and isinstance(args[0], Literal) and isinstance(args[1], Literal):
                        old = args[0].value
                        new = args[1].value
                        try:
                            if isinstance(old, str) and isinstance(new, str):
                                res = recv.replace(old, new)
                                # Guard result size to avoid large constants
                                if len(res) <= _MAX_INTERP_JOIN_LEN:
                                    return Literal(res)
                        except Exception:
                            pass
        except Exception:
            # If anything goes wrong, fall back to non-folded call
            pass
        # Safe folding of built-in predicate functions startswith/endswith when args are literals
        if (
            isinstance(cal, Var) and cal.name in ('startswith', 'endswith') and
            not kwargs and not star_args and not kw_star_args and len(args) == 2 and
            isinstance(args[0], Literal) and isinstance(args[1], Literal)
        ):
            try:
                s0 = str(args[0].value)
                p1 = str(args[1].value)
                if cal.name == 'startswith':
                    return Literal(s0.startswith(p1))
                else:
                    return Literal(s0.endswith(p1))
            except Exception:
                pass
        # Safe folding of common single-arg string builtins when arg is literal
        if (
            isinstance(cal, Var) and cal.name in ('upper', 'lower', 'strip', 'lstrip', 'rstrip', 'title', 'splitlines', 'isdigit', 'isalpha', 'isspace') and
            not kwargs and not star_args and not kw_star_args and len(args) == 1 and isinstance(args[0], Literal)
        ):
            try:
                s0 = str(args[0].value)
                name = cal.name
                if name in ('upper','lower','strip','lstrip','rstrip','title'):
                    return Literal(getattr(s0, name)())
                if name == 'splitlines':
                    return Literal(s0.splitlines())
                if name == 'isdigit':
                    return Literal(s0.isdigit())
                if name == 'isalpha':
                    return Literal(s0.isalpha())
                if name == 'isspace':
                    return Literal(s0.isspace())
            except Exception:
                pass
        # Safe folding of built-in title when arg is literal
        if (
            isinstance(cal, Var) and cal.name == 'title' and
            not kwargs and not star_args and not kw_star_args and len(args) == 1 and
            isinstance(args[0], Literal)
        ):
            try:
                s0 = str(args[0].value)
                return Literal(s0.title())
            except Exception:
                pass
        # Safe folding of built-in string helpers find/count when args are literals
        if (
            isinstance(cal, Var) and cal.name in ('find', 'count') and
            not kwargs and not star_args and not kw_star_args and len(args) == 2 and
            isinstance(args[0], Literal) and isinstance(args[1], Literal)
        ):
            try:
                s0 = str(args[0].value)
                p1 = str(args[1].value)
                if cal.name == 'find':
                    return Literal(s0.find(p1))
                else:
                    return Literal(s0.count(p1))
            except Exception:
                pass
        # Fold get(d, key[, default]) for literal dicts with literal keys (and values for default semantics)
        if (
            isinstance(cal, Var) and cal.name == 'get' and _FOLD_DICT_GET and
            not kwargs and not star_args and not kw_star_args and (2 <= len(args) <= 3)
        ):
            from .ast_nodes import DictLiteral as _DL
            d_arg, k_arg = args[0], args[1]
            default_val: Any | None = None
            has_default = len(args) == 3 and isinstance(args[2], Literal)
            if has_default:
                default_val = cast(Literal, args[2]).value
            if isinstance(d_arg, _DL) and isinstance(k_arg, Literal):
                ents = d_arg.entries
                if len(ents) <= _MAX_REDUCE_ELEMS and all(isinstance(k, Literal) for (k, _v) in ents):
                    try:
                        # Duplicate literal keys collapse with last-value-wins
                        # (dict literal construction order), so scan all
                        # matching entries and take the final one.
                        match = None
                        found = False
                        for (k, v) in ents:
                            if k.value == k_arg.value:
                                found = True
                                match = v
                        if found:
                            # If the surviving value is a literal, fold to it;
                            # if it's an arbitrary expression, leave the whole
                            # call unfolded (returning the default here was
                            # wrong: the key exists).
                            if isinstance(match, Literal):
                                return match
                        elif has_default:
                            return Literal(default_val)
                    except Exception:
                        pass
        # Safe folding of built-in replace(s, old, new) when args are literals
        if (
            isinstance(cal, Var) and cal.name == 'replace' and
            not kwargs and not star_args and not kw_star_args and len(args) == 3 and
            all(isinstance(a, Literal) for a in args)
        ):
            try:
                s0 = str(cast(Literal, args[0]).value)
                old = str(cast(Literal, args[1]).value)
                new = str(cast(Literal, args[2]).value)
                res = s0.replace(old, new)
                if len(res) <= _MAX_INTERP_JOIN_LEN:
                    return Literal(res)
            except Exception:
                pass
        # Fold join(sep, items) when sep is literal and items is a literal list/tuple of literals
        if (
            isinstance(cal, Var) and cal.name == 'join' and
            not kwargs and not star_args and not kw_star_args and len(args) == 2 and
            isinstance(args[0], Literal)
        ):
            from .ast_nodes import ListLiteral as _LL, TupleLiteral as _TL
            sep_val = str(cast(Literal, args[0]).value)
            items = args[1]
            vals: list[Any] | None = None
            if isinstance(items, _LL) and all(isinstance(el, Literal) for el in items.elements):
                vals = [cast(Literal, el).value for el in items.elements]
            elif isinstance(items, _TL) and all(isinstance(el, Literal) for el in items.elements):
                vals = [cast(Literal, el).value for el in items.elements]
            if vals is not None:
                try:
                    s = sep_val.join(str(v) for v in vals)
                    if len(s) <= _MAX_INTERP_JOIN_LEN:
                        return Literal(s)
                except Exception:
                    pass
        # Fold dict(list_of_literal_pairs) or dict(tuple_of_literal_pairs)
        if (
            isinstance(cal, Var) and cal.name == 'dict' and _FOLD_CASTS and
            not kwargs and not star_args and not kw_star_args and len(args) == 1
        ):
            from .ast_nodes import ListLiteral as _LL, TupleLiteral as _TL, Literal as _Lit, DictLiteral as _DL
            src = args[0]
            items: list[tuple[_Lit, Expr]] | None = None
            if isinstance(src, _LL) and all(isinstance(e, _TL) and len(e.elements) == 2 and all(isinstance(x, _Lit) for x in e.elements) for e in src.elements):
                items = [(e.elements[0], e.elements[1]) for e in src.elements]  # type: ignore[assignment]
            if isinstance(src, _TL) and all(isinstance(e, _TL) and len(e.elements) == 2 and all(isinstance(x, _Lit) for x in e.elements) for e in src.elements):
                items = [(e.elements[0], e.elements[1]) for e in src.elements]  # type: ignore[assignment]
            if items is not None and len(items) <= _MAX_REDUCE_ELEMS:
                try:
                    return _DL([(k, v) for (k, v) in items])
                except Exception:
                    pass
        # Fold split(s[, sep]) when args are literals
        if (
            isinstance(cal, Var) and cal.name == 'split' and
            not kwargs and not star_args and not kw_star_args and (1 <= len(args) <= 2) and
            isinstance(args[0], Literal) and (len(args) == 1 or isinstance(args[1], Literal))
        ):
            try:
                s0 = str(cast(Literal, args[0]).value)
                if len(args) == 1:
                    return Literal(s0.split())
                else:
                    sep_lit = cast(Literal, args[1]).value
                    sep = None if sep_lit is None else str(sep_lit)
                    return Literal(s0.split(sep))
            except Exception:
                pass
        # Fold range(...) to a small literal list
        if (
            isinstance(cal, Var) and cal.name == 'range' and _FOLD_RANGE and
            not kwargs and not star_args and not kw_star_args and (1 <= len(args) <= 3) and
            all(isinstance(a, Literal) for a in args)
        ):
            from .ast_nodes import ListLiteral as _LL
            try:
                rvals = [cast(Any, cast(Literal, a).value) for a in args]
                # range() only accepts integers: int() coercion here turned
                # invalid args (range(2.5), range("5")) into a folded range
                # instead of leaving the runtime TypeError intact. Also use
                # len() before materializing so range(10**9) isn't built.
                if all(isinstance(v, int) for v in rvals):
                    rg = range(*rvals)
                    if len(rg) <= _MAX_REDUCE_ELEMS:
                        return _LL([Literal(v) for v in rg])
            except Exception:
                pass
        # Fold sum over small literal sequences
        if (
            isinstance(cal, Var) and cal.name == 'sum' and not kwargs and not star_args and not kw_star_args and 1 <= len(args) <= 2 and
            # A non-literal `start` argument must not be dropped (previously
            # start_val silently stayed 0 and `sum([..], s)` folded to the
            # plain sum, ignoring s).
            (len(args) == 1 or isinstance(args[1], Literal))
        ):
            seq = args[0]
            start_val = 0
            if len(args) == 2 and isinstance(args[1], Literal):
                try:
                    start_val = args[1].value
                except Exception:
                    start_val = 0
            from .ast_nodes import ListLiteral as _LL, TupleLiteral as _TL
            elems: list[Any] | None = None
            if isinstance(seq, _LL) and all(isinstance(el, Literal) for el in seq.elements):
                elems = [el.value for el in seq.elements]  # type: ignore[attr-defined]
            elif isinstance(seq, _TL) and all(isinstance(el, Literal) for el in seq.elements):
                elems = [el.value for el in seq.elements]  # type: ignore[attr-defined]
            if elems is not None and len(elems) <= _MAX_REDUCE_ELEMS and _FOLD_SUM:
                try:
                    return Literal(sum(elems, cast(Any, start_val)))  # type: ignore[arg-type]
                except Exception:
                    pass
        # Fold bool(x) on literals and literal-collection ASTs
        if (
            isinstance(cal, Var) and cal.name == 'bool' and _FOLD_BOOL and
            not kwargs and not star_args and not kw_star_args and len(args) == 1
        ):
            x = args[0]
            from .ast_nodes import ListLiteral as _LL, TupleLiteral as _TL, SetLiteral as _SL, DictLiteral as _DL, Spread as _Spread
            if isinstance(x, Literal):
                try:
                    return Literal(bool(cast(Any, x.value)))
                except Exception:
                    pass
            if isinstance(x, (_LL, _TL, _SL)):
                # `*spread` elements expand at runtime: bool([*[]]) is False
                # even though the display has one element.
                if not any(isinstance(el, _Spread) for el in x.elements):
                    return Literal(bool(len(x.elements)))
            if isinstance(x, _DL):
                # `**spread` entries have key None and an empty spread makes
                # the dict empty: only fold literal-key displays.
                if all(k is not None for (k, _v) in x.entries):
                    return Literal(bool(len(x.entries)))
        # Fold reversed(seq) for literal list/tuple of literals
        if (
            isinstance(cal, Var) and cal.name == 'reversed' and _FOLD_REVERSED and
            not kwargs and not star_args and not kw_star_args and len(args) == 1
        ):
            from .ast_nodes import ListLiteral as _LL, TupleLiteral as _TL
            seq = args[0]
            if isinstance(seq, _LL) and all(isinstance(el, Literal) for el in seq.elements):
                if len(seq.elements) <= _MAX_REDUCE_ELEMS:
                    rev = list(reversed(seq.elements))
                    return _LL([Literal(cast(Literal, el).value) for el in rev])
            elif isinstance(seq, _TL) and all(isinstance(el, Literal) for el in seq.elements):
                if len(seq.elements) <= _MAX_REDUCE_ELEMS:
                    rev = list(reversed(seq.elements))
                    return _LL([Literal(cast(Literal, el).value) for el in rev])
        # Fold simple casts int/float/str on literals only
        if (
            isinstance(cal, Var) and cal.name in ('int','float','str') and _FOLD_CASTS and
            not kwargs and not star_args and not kw_star_args and len(args) == 1 and isinstance(args[0], Literal)
        ):
            try:
                v = cast(Any, cast(Literal, args[0]).value)
                if cal.name == 'int':
                    return Literal(int(v))
                if cal.name == 'float':
                    return Literal(float(v))
                if cal.name == 'str':
                    s = str(v)
                    if len(s) <= _MAX_INTERP_JOIN_LEN:
                        return Literal(s)
            except Exception:
                pass
        # No-op or safe sequence casts on literal sequences
        if (
            isinstance(cal, Var) and cal.name in ('list','tuple','dict') and _FOLD_CASTS and
            not kwargs and not star_args and not kw_star_args and len(args) == 1
        ):
            from .ast_nodes import ListLiteral as _LL, TupleLiteral as _TL, DictLiteral as _DL, Literal as _Lit
            seq = args[0]
            # No-op: already the same concrete AST literal
            if isinstance(seq, _LL) and cal.name == 'list':
                return seq
            if isinstance(seq, _TL) and cal.name == 'tuple':
                return seq
            if isinstance(seq, _DL) and cal.name == 'dict':
                return seq
            # Safe materialization: list/tuple over literal list/tuple of literals
            if cal.name == 'list' and isinstance(seq, _TL) and all(isinstance(el, _Lit) for el in seq.elements):
                return _LL([Literal(cast(_Lit, el).value) for el in seq.elements])
            if cal.name == 'tuple' and isinstance(seq, _LL) and all(isinstance(el, _Lit) for el in seq.elements):
                return _TL([Literal(cast(_Lit, el).value) for el in seq.elements])
        # Fold simple math functions on literal numbers
        if (
            isinstance(cal, Var) and cal.name in ('sqrt','sin','cos') and _FOLD_MATH and
            not kwargs and not star_args and not kw_star_args and len(args) == 1 and isinstance(args[0], Literal)
        ):
            try:
                v = cast(Any, cast(Literal, args[0]).value)
                if cal.name == 'sqrt':
                    return Literal((cast(Any, (__import__('math').sqrt)))(v))
                if cal.name == 'sin':
                    return Literal((cast(Any, (__import__('math').sin)))(v))
                if cal.name == 'cos':
                    return Literal((cast(Any, (__import__('math').cos)))(v))
            except Exception:
                pass
        # Fold set operations on literal collections
        if (
            isinstance(cal, Var) and cal.name in ('union','intersection','difference') and _FOLD_SET_OPS and
            not kwargs and not star_args and not kw_star_args and len(args) == 2
        ):
            from .ast_nodes import ListLiteral as _LL, TupleLiteral as _TL, SetLiteral as _SL
            def _to_list_values(x: Expr) -> list[Any] | None:
                if isinstance(x, _LL) and all(isinstance(e, Literal) for e in x.elements):
                    return [cast(Literal, e).value for e in x.elements]
                if isinstance(x, _TL) and all(isinstance(e, Literal) for e in x.elements):
                    return [cast(Literal, e).value for e in x.elements]
                if isinstance(x, _SL) and all(isinstance(e, Literal) for e in x.elements):
                    return [cast(Literal, e).value for e in x.elements]
                return None
            a_vals = _to_list_values(args[0])
            b_vals = _to_list_values(args[1])
            if a_vals is not None and b_vals is not None:
                try:
                    if len(a_vals) + len(b_vals) <= _MAX_REDUCE_ELEMS:
                        if cal.name == 'union':
                            res = set(a_vals) | set(b_vals)
                        elif cal.name == 'intersection':
                            res = set(a_vals) & set(b_vals)
                        else:
                            res = set(a_vals) - set(b_vals)
                        # Stable order for SetLiteral: use insertion order via dict.fromkeys
                        ordered = list(dict.fromkeys(res).keys())
                        return SetLiteral([Literal(v) for v in ordered])
                except Exception:
                    pass
        # Fold set(list/tuple) for small literal collections
        if (
            isinstance(cal, Var) and cal.name == 'set' and _FOLD_SET and
            not kwargs and not star_args and not kw_star_args and (len(args) <= 1)
        ):
            from .ast_nodes import ListLiteral as _LL, TupleLiteral as _TL
            if len(args) == 0:
                return SetLiteral([])
            seq = args[0]
            elems: list[Any] | None = None
            if isinstance(seq, _LL) and all(isinstance(el, Literal) for el in seq.elements):
                elems = [cast(Literal, el).value for el in seq.elements]
            elif isinstance(seq, _TL) and all(isinstance(el, Literal) for el in seq.elements):
                elems = [cast(Literal, el).value for el in seq.elements]
            else:
                # Accept set(SetLiteral([...])) as a no-op (dedup to be safe)
                from .ast_nodes import SetLiteral as _SL
                if isinstance(seq, _SL) and all(isinstance(el, Literal) for el in seq.elements):
                    elems = [cast(Literal, el).value for el in seq.elements]
            if elems is not None and len(elems) <= _MAX_REDUCE_ELEMS:
                try:
                    uniq = list(dict.fromkeys(elems).keys())
                    return SetLiteral([Literal(v) for v in uniq])
                except Exception:
                    pass
        # Fold any/all over small literal sequences
        if (
            isinstance(cal, Var) and cal.name in ('any', 'all') and not kwargs and not star_args and not kw_star_args and len(args) == 1 and _FOLD_ANY_ALL
        ):
            seq = args[0]
            from .ast_nodes import ListLiteral as _LL, TupleLiteral as _TL
            elems: list[Any] | None = None
            if isinstance(seq, _LL) and all(isinstance(el, Literal) for el in seq.elements):
                elems = [el.value for el in seq.elements]  # type: ignore[attr-defined]
            elif isinstance(seq, _TL) and all(isinstance(el, Literal) for el in seq.elements):
                elems = [el.value for el in seq.elements]  # type: ignore[attr-defined]
            if elems is not None and len(elems) <= _MAX_REDUCE_ELEMS:
                try:
                    if cal.name == 'any':
                        return Literal(any(elems))
                    else:
                        return Literal(all(elems))
                except Exception:
                    pass
        # Fold keys/values/items on literal dicts under a size cap
        if (
            isinstance(cal, Var) and cal.name in ('keys', 'values', 'items') and
            not kwargs and not star_args and not kw_star_args and len(args) == 1
        ):
            seq = args[0]
            from .ast_nodes import DictLiteral as _DL
            if isinstance(seq, _DL):
                ents = seq.entries
                if len(ents) <= _MAX_REDUCE_ELEMS and all(isinstance(k, Literal) and isinstance(v, Expr) for (k, v) in ents):
                    try:
                        # Duplicate literal keys collapse (last value wins),
                        # and the key order is first-insertion order - build
                        # that from the written entries instead of trusting
                        # the raw entry list ({"a":1,"a":2}.keys() is one key).
                        final_vals: dict = {}
                        key_order: list = []
                        for (_k, _v) in ents:
                            kv = cast(Any, _k).value
                            if kv not in final_vals:
                                key_order.append(kv)
                            final_vals[kv] = _v
                        if cal.name == 'keys':
                            return ListLiteral([Literal(kv) for kv in key_order])
                        if cal.name == 'values':
                            # Only fold when all (surviving) values are literals
                            if all(isinstance(final_vals[kv], Literal) for kv in key_order):
                                return ListLiteral([final_vals[kv] for kv in key_order])
                        if cal.name == 'items':
                            # Only fold when all surviving keys and values are literals
                            if all(isinstance(final_vals[kv], Literal) for kv in key_order):
                                return ListLiteral([TupleLiteral([Literal(kv), final_vals[kv]]) for kv in key_order])
                    except Exception:
                        pass
                # Fold abs on literal numbers
                if (
                    isinstance(cal, Var) and cal.name == 'abs' and
                    not kwargs and not star_args and not kw_star_args and len(args) == 1 and
                    isinstance(args[0], Literal)
                ):
                    try:
                        v = cast(Any, cast(Literal, args[0]).value)
                        # Only fold numeric-like
                        if isinstance(v, (int, float)):
                            return Literal(abs(v))
                    except Exception:
                        pass
                # Fold sorted for small literal lists/tuples without key (optional reverse via keyword only)
                if (
                    isinstance(cal, Var) and cal.name == 'sorted' and _FOLD_SORTED and
                    not star_args and not kw_star_args and len(args) == 1
                ):
                    from .ast_nodes import ListLiteral as _LL, TupleLiteral as _TL
                    seq = args[0]
                    # Only allow reverse provided as a keyword literal bool if present; no 'key' allowed
                    reverse_val = False
                    if kwargs:
                        if len(kwargs) > 1:
                            return Call(cal, args, kwargs, line=getattr(e, 'line', 0), star_args=star_args, kw_star_args=kw_star_args)
                        name, val = kwargs[0]
                        if name != 'reverse' or not isinstance(val, Literal) or not isinstance(val.value, bool):
                            return Call(cal, args, kwargs, line=getattr(e, 'line', 0), star_args=star_args, kw_star_args=kw_star_args)
                        reverse_val = bool(val.value)
                    # Only fold lists/tuples of literals
                    elems: list[Any] | None = None
                    if isinstance(seq, _LL) and all(isinstance(el, Literal) for el in seq.elements):
                        elems = [cast(Literal, el).value for el in seq.elements]
                    elif isinstance(seq, _TL) and all(isinstance(el, Literal) for el in seq.elements):
                        elems = [cast(Literal, el).value for el in seq.elements]
                    if elems is not None and len(elems) <= _MAX_REDUCE_ELEMS:
                        try:
                            res = sorted(elems, reverse=reverse_val)
                            return ListLiteral([Literal(x) for x in res])
                        except Exception:
                            pass
                # Fold enumerate on small literal sequences (list/tuple of literals)
                if (
                    isinstance(cal, Var) and cal.name == 'enumerate' and
                    not kwargs and not star_args and not kw_star_args and len(args) == 1
                ):
                    from .ast_nodes import ListLiteral as _LL, TupleLiteral as _TL
                    seq = args[0]
                    if isinstance(seq, _LL) and all(isinstance(el, Literal) for el in seq.elements):
                        if len(seq.elements) <= _MAX_REDUCE_ELEMS:
                            return ListLiteral([TupleLiteral([Literal(i), el]) for i, el in enumerate(seq.elements)])
                    if isinstance(seq, _TL) and all(isinstance(el, Literal) for el in seq.elements):
                        if len(seq.elements) <= _MAX_REDUCE_ELEMS:
                            return ListLiteral([TupleLiteral([Literal(i), el]) for i, el in enumerate(seq.elements)])
                # Fold zip on small literal sequences (list/tuple of literals)
                if (
                    isinstance(cal, Var) and cal.name == 'zip' and
                    not kwargs and not star_args and not kw_star_args and len(args) == 2
                ):
                    from .ast_nodes import ListLiteral as _LL, TupleLiteral as _TL
                    a, b = args[0], args[1]
                    a_elems = b_elems = None
                    if isinstance(a, _LL) and all(isinstance(el, Literal) for el in a.elements):
                        a_elems = a.elements
                    elif isinstance(a, _TL) and all(isinstance(el, Literal) for el in a.elements):
                        a_elems = a.elements
                    if isinstance(b, _LL) and all(isinstance(el, Literal) for el in b.elements):
                        b_elems = b.elements
                    elif isinstance(b, _TL) and all(isinstance(el, Literal) for el in b.elements):
                        b_elems = b.elements
                    if a_elems is not None and b_elems is not None:
                        n = min(len(a_elems), len(b_elems))
                        if n <= _MAX_REDUCE_ELEMS:
                            return ListLiteral([TupleLiteral([a_elems[i], b_elems[i]]) for i in range(n)])
                # Fold type(x) when x is a literal or literal collection
                if (
                    isinstance(cal, Var) and cal.name == 'type' and
                    not kwargs and not star_args and not kw_star_args and len(args) == 1
                ):
                    x = args[0]
                    from .ast_nodes import ListLiteral as _LL, TupleLiteral as _TL, SetLiteral as _SL, DictLiteral as _DL
                    try:
                        if isinstance(x, Literal):
                            return Literal(type(x.value).__name__)
                        if isinstance(x, _LL):
                            return Literal('list')
                        if isinstance(x, _TL):
                            return Literal('tuple')
                        if isinstance(x, _SL):
                            return Literal('set')
                        if isinstance(x, _DL):
                            return Literal('dict')
                    except Exception:
                        pass
        # Fold min/max for literal args or small literal sequences
        if (
            isinstance(cal, Var) and cal.name in ('min', 'max') and not kwargs and not star_args and not kw_star_args and _FOLD_MIN_MAX
        ):
            from .ast_nodes import ListLiteral as _LL, TupleLiteral as _TL
            values: list[Any] | None = None
            # Case 1: single sequence argument (list/tuple of literals)
            if len(args) == 1 and isinstance(args[0], (_LL, _TL)):
                seq = args[0]
                if isinstance(seq, _LL) and all(isinstance(el, Literal) for el in seq.elements):
                    values = [el.value for el in seq.elements]  # type: ignore[attr-defined]
                elif isinstance(seq, _TL) and all(isinstance(el, Literal) for el in seq.elements):
                    values = [el.value for el in seq.elements]  # type: ignore[attr-defined]
            # Case 2: multiple literal positional args
            elif len(args) >= 1 and all(isinstance(a, Literal) for a in args):
                values = [cast(Literal, a).value for a in args]
            if values is not None and len(values) <= _MAX_REDUCE_ELEMS:
                try:
                    if cal.name == 'min':
                        return Literal(min(values))
                    else:
                        return Literal(max(values))
                except Exception:
                    pass
        return Call(cal, args, kwargs, line=getattr(e, 'line', 0), star_args=star_args, kw_star_args=kw_star_args)
    if isinstance(e, Index):
        return Index(optimize_expr(e.sequence), optimize_expr(e.index))
    if isinstance(e, SliceExpr):
        seq = optimize_expr(e.sequence)
        start = optimize_expr(e.start) if e.start else None
        end = optimize_expr(e.end) if e.end else None
        step = optimize_expr(e.step) if e.step else None
        # Try folding when sequence and indices are literals
        if _FOLD_SLICING:
            try:
                from .ast_nodes import ListLiteral as _LL, TupleLiteral as _TL, Spread as _Spread
                def _bound_ok_val(b):
                    # A bound must be statically known: omitted, a literal
                    # None, or a literal int. Previously a non-literal bound
                    # like `"abcdef"[i:]` or a bad-typed literal silently
                    # became None and the fold produced the unsliced value.
                    if b is None:
                        return True, None
                    if isinstance(b, Literal) and (b.value is None or isinstance(b.value, int)):
                        return True, b.value
                    return False, None
                ok_s, si = _bound_ok_val(start)
                ok_e, ei = _bound_ok_val(end)
                ok_t, st = _bound_ok_val(step)
                if ok_s and ok_e and ok_t:
                    if isinstance(seq, Literal) and isinstance(seq.value, str):
                        return Literal(seq.value[slice(si, ei, st)])
                    # A list/tuple display with `*spread` expands at runtime
                    # (e.g. [*[1,2], 3][1:] == [2,3], not [3]), so only
                    # fold spread-free displays.
                    if isinstance(seq, (_LL, _TL)) and not any(isinstance(el, _Spread) for el in seq.elements):
                        elems = seq.elements[slice(si, ei, st)]
                        return _LL(elems) if isinstance(seq, _LL) else _TL(elems)
            except Exception:
                pass
        return SliceExpr(seq, start if start else None, end if end else None, step if step else None)
    if isinstance(e, ListLiteral):
        return ListLiteral([optimize_expr(x) for x in e.elements])
    if isinstance(e, DictLiteral):
        return DictLiteral([(optimize_expr(k), optimize_expr(v)) for k, v in e.entries])
    if isinstance(e, SetLiteral):
        return SetLiteral([optimize_expr(x) for x in e.elements])
    if isinstance(e, TupleLiteral):
        return TupleLiteral([optimize_expr(x) for x in e.elements])
    if isinstance(e, InterpString):
        return _fold_interp_string(e)
    if isinstance(e, ListComprehension):
        # fold inside expr and iterable/conditions only
        e.expr = optimize_expr(e.expr)
        e.iterable = optimize_expr(e.iterable)
        e.condition = optimize_expr(e.condition) if e.condition else None
        for c in getattr(e, 'extra_clauses', []) or []:
            c.iterable = optimize_expr(c.iterable)
            if c.condition:
                c.condition = optimize_expr(c.condition)
        return e
    if isinstance(e, DictComprehension):
        e.key = optimize_expr(e.key)
        e.value = optimize_expr(e.value)
        e.iterable = optimize_expr(e.iterable)
        e.condition = optimize_expr(e.condition) if e.condition else None
        for c in getattr(e, 'extra_clauses', []) or []:
            c.iterable = optimize_expr(c.iterable)
            if c.condition:
                c.condition = optimize_expr(c.condition)
        return e
    if isinstance(e, SetComprehension):
        e.expr = optimize_expr(e.expr)
        e.iterable = optimize_expr(e.iterable)
        e.condition = optimize_expr(e.condition) if e.condition else None
        for c in getattr(e, 'extra_clauses', []) or []:
            c.iterable = optimize_expr(c.iterable)
            if c.condition:
                c.condition = optimize_expr(c.condition)
        return e
    return e


def optimize_block(block: Block) -> Block:
    out_stmts: List[Stmt] = []
    for s in block.statements:
        if isinstance(s, ExprStmt):
            out_stmts.append(ExprStmt(optimize_expr(s.expr), line=getattr(s, 'line', 0)))
        elif isinstance(s, Assign):
            out_stmts.append(Assign(s.name, optimize_expr(s.value), line=getattr(s, 'line', 0)))
        elif isinstance(s, AttrAssign):
            out_stmts.append(AttrAssign(optimize_expr(s.obj), s.attr, optimize_expr(s.value), line=getattr(s, 'line', 0)))
        elif isinstance(s, DestructureAssign):
            out_stmts.append(DestructureAssign(s.names, optimize_expr(s.value), line=getattr(s, 'line', 0)))
        elif isinstance(s, DestructureAssignNested):
            out_stmts.append(DestructureAssignNested(s.pattern, optimize_expr(s.value), line=getattr(s, 'line', 0)))
        elif isinstance(s, If):
            cond_opt = optimize_expr(s.cond)
            then_b = optimize_block(s.then_branch)
            elifs = [(optimize_expr(e), optimize_block(b)) for e, b in s.elifs]
            else_b = optimize_block(s.else_branch) if s.else_branch else None
            # Conservative constant-fold: only when no elifs and condition is a boolean literal
            if not elifs and isinstance(cond_opt, Literal) and isinstance(cond_opt.value, bool):
                if cond_opt.value is True:
                    # Replace the if with its then block contents
                    out_stmts.extend(then_b.statements)
                else:
                    # False: replace with else block contents if present; otherwise a Pass
                    if else_b is not None:
                        out_stmts.extend(else_b.statements)
                    else:
                        out_stmts.append(PassStmt(line=getattr(s, 'line', 0)))
            else:
                out_stmts.append(_dc_replace(s, cond=cond_opt, then_branch=then_b, elifs=elifs, else_branch=else_b))
        elif isinstance(s, While):
            cond_opt = optimize_expr(s.cond)
            body_opt = optimize_block(s.body)
            else_opt = optimize_block(s.else_body) if s.else_body else None
            # If condition is literally False, the loop never runs; replace with Pass
            if isinstance(cond_opt, Literal) and isinstance(cond_opt.value, bool) and cond_opt.value is False:
                out_stmts.append(PassStmt(line=getattr(s, 'line', 0)))
            else:
                out_stmts.append(_dc_replace(s, cond=cond_opt, body=body_opt, else_body=else_opt))
        elif isinstance(s, For):
            # _dc_replace preserves is_async / else_body (the old hand-built
            # For(...) dropped both: async-for became sync-for and `else:`
            # was lost).
            out_stmts.append(_dc_replace(
                s,
                iterable=optimize_expr(s.iterable),
                body=optimize_block(s.body),
                else_body=optimize_block(s.else_body) if s.else_body else None,
            ))
        elif isinstance(s, FuncDef):
            new_fd = _dc_replace(s, body=optimize_block(s.body))
            if s.decorators:
                new_fd = _dc_replace(new_fd, decorators=[optimize_expr(d) for d in s.decorators])
            # Preserve parser-attached dynamic attributes (kwonly_count,
            # type_params, _annotation_exprs, _default_exprs) - the old
            # hand-built FuncDef(...) dropped is_async/decorators/
            # posonly_count and every dynamic attr except defaults.
            for _attr in ('kwonly_count', 'type_params', '_annotation_exprs'):
                if hasattr(s, _attr):
                    setattr(new_fd, _attr, getattr(s, _attr))
            if hasattr(s, '_default_exprs'):
                defaults = {k: optimize_expr(v) for k, v in getattr(s, '_default_exprs').items()}
                setattr(new_fd, '_default_exprs', defaults)
            out_stmts.append(new_fd)
        elif isinstance(s, ClassDef):
            new_cd = _dc_replace(s, body=optimize_block(s.body))
            if s.decorators:
                new_cd = _dc_replace(new_cd, decorators=[optimize_expr(d) for d in s.decorators])
            if s.class_kwargs:
                new_cd = _dc_replace(new_cd, class_kwargs={k: optimize_expr(v) for k, v in s.class_kwargs.items()})
            out_stmts.append(new_cd)
        elif isinstance(s, Return):
            out_stmts.append(_dc_replace(s, value=optimize_expr(s.value) if s.value else None))
        elif isinstance(s, Break):
            out_stmts.append(s)
        elif isinstance(s, Continue):
            out_stmts.append(s)
        elif isinstance(s, PassStmt):
            out_stmts.append(s)
        elif isinstance(s, AssertStmt):
            out_stmts.append(_dc_replace(s, expr=optimize_expr(s.expr), message=optimize_expr(s.message) if s.message else None))
        elif isinstance(s, RaiseStmt):
            out_stmts.append(_dc_replace(
                s,
                expr=optimize_expr(s.expr) if s.expr else None,
                cause=optimize_expr(s.cause) if s.cause else None,
            ))
        elif isinstance(s, TryExcept):
            try_b = optimize_block(s.try_block)
            handlers = []
            for (tname, vname, blk) in s.handlers:
                handlers.append((tname, vname, optimize_block(blk)))
            else_b = optimize_block(s.else_block) if s.else_block else None
            finally_b = optimize_block(s.finally_block) if s.finally_block else None
            # Preserve except* handlers (the old hand-built TryExcept(...)
            # dropped them, so optimizing a file with `except*` lost the
            # handlers entirely).
            star_handlers = None
            if getattr(s, 'except_star_handlers', None):
                star_handlers = [(tname, vname, optimize_block(blk))
                                 for (tname, vname, blk) in s.except_star_handlers]
            out_stmts.append(_dc_replace(
                s,
                try_block=try_b,
                handlers=handlers,
                else_block=else_b,
                finally_block=finally_b,
                except_star_handlers=star_handlers,
            ))
        elif isinstance(s, ImportStmt) or isinstance(s, FromImportStmt):
            out_stmts.append(s)
        elif isinstance(s, With):
            # _dc_replace preserves is_async (the old hand-built With(...)
            # turned `async with` into a sync `with`).
            out_stmts.append(_dc_replace(s, expr=optimize_expr(s.expr), body=optimize_block(s.body)))
        elif isinstance(s, Match):
            new_cases: List[Case] = []
            for c in s.cases:
                new_cases.append(Case(c.pattern, optimize_expr(c.guard) if c.guard else None, optimize_block(c.body)))
            out_stmts.append(_dc_replace(s, expr=optimize_expr(s.expr), cases=new_cases))
        else:
            out_stmts.append(s)
    return Block(out_stmts)
