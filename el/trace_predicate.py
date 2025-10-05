from __future__ import annotations

import shlex
import re
from typing import Callable, Any


def compile_trace_predicate(expr: str | None) -> Callable[[dict[str, Any]], bool] | None:
    """Compile a simple, safe predicate over JSON trace dicts.

    Supports:
    - Comparisons: key==val, !=, >, >=, <, <= on numbers/strings
    - Regex: key~/pattern/flags (supports flag 'i')
    - Logical: and, or, not; parentheses
    - Existence: has(field)
    - String helpers: contains/startswith/endswith + i-variants
    - Numeric helpers: int(field), float(field), between(field, lo, hi)
    - Length: len(field)/length(field)
    - Case transforms and coalesce: lower(field), upper(field), coalesce(field, default)
    """
    if not isinstance(expr, str) or not expr.strip():
        return None

    def _compile(src: str):
        try:
            toks = shlex.split(src)
        except Exception:
            toks = src.split()
        it = iter(toks)

        def parse_value(tok: str):
            try:
                if tok.startswith('0') and tok != '0' and not tok.startswith('0.'):
                    raise ValueError
                return int(tok)
            except Exception:
                try:
                    return float(tok)
                except Exception:
                    if tok.lower() in ('true', 'false'):
                        return tok.lower() == 'true'
                    if tok.lower() in ('null', 'none'):
                        return None
                    return tok

        def parse_primary(tokens):
            tok = next(tokens, None)
            if tok is None:
                return lambda rec: True
            if tok == '(':
                fn = parse_or(tokens)
                _ = next(tokens, None)
                return fn
            if tok.lower() == 'not':
                fn_inner = parse_primary(tokens)
                return lambda rec: not fn_inner(rec)

            def _collect_until_close(first_tok: str, tokens_iter):
                s = first_tok
                if first_tok.endswith(')'):
                    return s
                while True:
                    nxt = next(tokens_iter, None)
                    if nxt is None:
                        break
                    s += ' ' + nxt
                    if nxt.endswith(')'):
                        break
                return s

            # between(field, lo, hi)
            if tok.startswith('between('):
                tok = _collect_until_close(tok, tokens)
            if tok.startswith('between(') and tok.endswith(')'):
                inner = tok[len('between('):-1]
                parts = [p.strip() for p in inner.split(',')]
                if len(parts) == 3:
                    key_raw, lo_s, hi_s = parts
                    key = key_raw
                    cast_type: str | None = None
                    if key.startswith('int(') and key.endswith(')'):
                        cast_type = 'int'
                        key = key[4:-1]
                    elif key.startswith('float(') and key.endswith(')'):
                        cast_type = 'float'
                        key = key[6:-1]
                    lo_v = parse_value(lo_s)
                    hi_v = parse_value(hi_s)

                    def _to_number(v, ct: str | None):
                        if isinstance(v, (int, float)):
                            return v
                        if ct == 'int':
                            try:
                                return int(v)
                            except Exception:
                                return None
                        if ct == 'float':
                            try:
                                return float(v)
                            except Exception:
                                return None
                        try:
                            return int(v)
                        except Exception:
                            try:
                                return float(v)
                            except Exception:
                                return None

                    def _between_numeric(val, lo, hi) -> bool:
                        return (val is not None and lo is not None and hi is not None and val >= lo and val <= hi)

                    lo_n = _to_number(lo_v, cast_type)
                    hi_n = _to_number(hi_v, cast_type)
                    return lambda rec, k=key, lo=lo_n, hi=hi_n, ct=cast_type: _between_numeric(_to_number(rec.get(k), ct), lo, hi)
                return lambda rec: False
            # has(field)
            if tok.startswith('has('):
                tok = _collect_until_close(tok, tokens)
            if tok.startswith('has(') and tok.endswith(')'):
                field = tok[4:-1]
                return lambda rec: field in rec
            # contains(field, "sub") / icontains
            if tok.startswith('contains('):
                tok = _collect_until_close(tok, tokens)
            if tok.startswith('contains(') and tok.endswith(')'):
                inner = tok[len('contains('):-1]
                if ',' in inner:
                    fld, sub = inner.split(',', 1)
                    fld = fld.strip(); sub = sub.strip().strip('"').strip("'")
                    return lambda rec, f=fld, s=sub: (s in str(rec.get(f, '')))
                return lambda rec: False
            if tok.startswith('icontains('):
                tok = _collect_until_close(tok, tokens)
            if tok.startswith('icontains(') and tok.endswith(')'):
                inner = tok[len('icontains('):-1]
                if ',' in inner:
                    fld, sub = inner.split(',', 1)
                    fld = fld.strip(); sub = sub.strip().strip('"').strip("'")
                    return lambda rec, f=fld, s=sub: (s.lower() in str(rec.get(f, '')).lower())
                return lambda rec: False
            # startswith/istartswith
            if tok.startswith('startswith('):
                tok = _collect_until_close(tok, tokens)
            if tok.startswith('startswith(') and tok.endswith(')'):
                inner = tok[len('startswith('):-1]
                if ',' in inner:
                    fld, pre = inner.split(',', 1)
                    fld = fld.strip(); pre = pre.strip().strip('"').strip("'")
                    return lambda rec, f=fld, p=pre: str(rec.get(f, '')).startswith(p)
                return lambda rec: False
            if tok.startswith('istartswith('):
                tok = _collect_until_close(tok, tokens)
            if tok.startswith('istartswith(') and tok.endswith(')'):
                inner = tok[len('istartswith('):-1]
                if ',' in inner:
                    fld, pre = inner.split(',', 1)
                    fld = fld.strip(); pre = pre.strip().strip('"').strip("'")
                    return lambda rec, f=fld, p=pre: str(rec.get(f, '')).lower().startswith(p.lower())
                return lambda rec: False
            # endswith/iendswith
            if tok.startswith('endswith('):
                tok = _collect_until_close(tok, tokens)
            if tok.startswith('endswith(') and tok.endswith(')'):
                inner = tok[len('endswith('):-1]
                if ',' in inner:
                    fld, suf = inner.split(',', 1)
                    fld = fld.strip(); suf = suf.strip().strip('"').strip("'")
                    return lambda rec, f=fld, s=suf: str(rec.get(f, '')).endswith(s)
                return lambda rec: False
            if tok.startswith('iendswith('):
                tok = _collect_until_close(tok, tokens)
            if tok.startswith('iendswith(') and tok.endswith(')'):
                inner = tok[len('iendswith('):-1]
                if ',' in inner:
                    fld, suf = inner.split(',', 1)
                    fld = fld.strip(); suf = suf.strip().strip('"').strip("'")
                    return lambda rec, f=fld, s=suf: str(rec.get(f, '')).lower().endswith(s.lower())
                return lambda rec: False

            # Comparisons or regex
            ops = ['==','!=','>=','<=','>','<']
            for op_str in ops:
                if op_str in tok:
                    k, v = tok.split(op_str, 1)
                    key = k
                    val = parse_value(v)
                    cast_type: str | None = None
                    str_case: str | None = None
                    coalesce_default: Any | None = None

                    def _peel_wrappers(s: str):
                        nonlocal cast_type, str_case, coalesce_default
                        while True:
                            if s.startswith('coalesce(') and s.endswith(')'):
                                inner = s[len('coalesce('):-1]
                                if ',' in inner:
                                    fld, dv = inner.split(',', 1)
                                    s = fld.strip()
                                    try:
                                        coalesce_default = parse_value(dv.strip())
                                    except Exception:
                                        coalesce_default = dv.strip()
                                else:
                                    s = inner.strip()
                                continue
                            if s.startswith('int(') and s.endswith(')'):
                                cast_type = 'int'; s = s[4:-1]; continue
                            if s.startswith('float(') and s.endswith(')'):
                                cast_type = 'float'; s = s[6:-1]; continue
                            if (s.startswith('len(') and s.endswith(')')) or (s.startswith('length(') and s.endswith(')')):
                                cast_type = 'len'; s = s[s.find('(')+1:-1]; continue
                            if s.startswith('lower(') and s.endswith(')'):
                                str_case = 'lower'; s = s[6:-1]; continue
                            if s.startswith('upper(') and s.endswith(')'):
                                str_case = 'upper'; s = s[6:-1]; continue
                            break
                        return s

                    key = _peel_wrappers(key)

                    def mk(op_s):
                        if op_s == '==':
                            return lambda a, b: a == b
                        if op_s == '!=':
                            return lambda a, b: a != b
                        if op_s == '>=':
                            return lambda a, b: (a is not None and b is not None and a >= b)
                        if op_s == '<=':
                            return lambda a, b: (a is not None and b is not None and a <= b)
                        if op_s == '>':
                            return lambda a, b: (a is not None and b is not None and a > b)
                        if op_s == '<':
                            return lambda a, b: (a is not None and b is not None and a < b)
                        return lambda a, b: False

                    cmp = mk(op_str)

                    def _coerce(val_in, ct, sc=None, co_def=None):
                        v = val_in
                        if v is None and co_def is not None:
                            v = co_def
                        if ct == 'int':
                            try:
                                return int(v)
                            except Exception:
                                return None
                        if ct == 'float':
                            try:
                                return float(v)
                            except Exception:
                                return None
                        if ct == 'len':
                            try:
                                return len(v)  # type: ignore[arg-type]
                            except Exception:
                                try:
                                    return len(str(v))
                                except Exception:
                                    return None
                        if sc == 'lower':
                            try:
                                return str(v).lower()
                            except Exception:
                                return v
                        if sc == 'upper':
                            try:
                                return str(v).upper()
                            except Exception:
                                return v
                        return v

                    return lambda rec, key=key, val=val, cmp=cmp, ct=cast_type, sc=str_case, cd=coalesce_default: cmp(_coerce(rec.get(key), ct, sc, cd), val)

            if '~/' in tok:
                k, rest = tok.split('~/', 1)
                if '/' in rest:
                    pat, flags = rest.rsplit('/', 1)
                else:
                    pat, flags = rest, ''
                fl = 0
                if 'i' in flags:
                    fl |= re.IGNORECASE
                try:
                    rgx = re.compile(pat, fl)
                except Exception:
                    rgx = re.compile('')
                return lambda rec, key=k, rgx=rgx: bool(rgx.search(str(rec.get(key, ''))))

            lit = parse_value(tok)
            return lambda rec, lit=lit: bool(lit)

        def parse_and(tokens):
            left = parse_primary(tokens)
            while True:
                tok = next(tokens, None)
                if tok is None or tok.lower() != 'and':
                    if tok is not None:
                        rest = [tok] + list(tokens)
                        tokens = iter(rest)
                    return left
                right = parse_primary(tokens)
                prev_left = left
                left = (lambda rec, a=prev_left, b=right: (a(rec) and b(rec)))

        def parse_or(tokens):
            left = parse_and(tokens)
            while True:
                tok = next(tokens, None)
                if tok is None or tok.lower() != 'or':
                    if tok is not None:
                        rest = [tok] + list(tokens)
                        tokens = iter(rest)
                    return left
                right = parse_and(tokens)
                prev_left = left
                left = (lambda rec, a=prev_left, b=right: (a(rec) or b(rec)))

        tokens = iter(toks)
        pred = parse_or(tokens)
        return pred

    try:
        return _compile(expr)
    except Exception:
        return None
