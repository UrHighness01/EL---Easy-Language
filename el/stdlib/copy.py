"""
EL Copy Standard Library Module

Shallow and deep copy operations. Implemented directly on raw EL values
(tagged _el_raw_args) rather than delegating to Python's own copy.copy -
the generic FFI boundary's python_to_el always rebuilds every nested
list/dict/set into a brand new object, so a "shallow" copy round-tripped
through it would silently lose reference identity on its nested
containers (mutating the copy's inner list would never affect the
original's, unlike real Python's copy.copy).
"""


def _is_el_instance(obj):
    return type(obj).__name__ == 'ELInstance'


def copy(interp, x):
    """Return a shallow copy of x: a new outer container, but still
    sharing the identity of any nested containers/objects."""
    if isinstance(x, list):
        return list(x)
    if isinstance(x, dict):
        return dict(x)
    if isinstance(x, set):
        return set(x)
    if isinstance(x, tuple):
        return tuple(x)
    if _is_el_instance(x):
        from el.interpreter import _MISSING as _DUNDER_MISSING
        r = interp._try_dunder(x, '__copy__', [])
        if r is not _DUNDER_MISSING:
            return r
        from el.interpreter import ELInstance
        state = interp._try_dunder(x, '__getstate__', [])
        if state is not _DUNDER_MISSING:
            inst = ELInstance(x.cls, {})
            if hasattr(x, '_interp'):
                inst._interp = x._interp
            r = interp._try_dunder(inst, '__setstate__', [state])
            if r is _DUNDER_MISSING and isinstance(state, dict):
                inst.fields.update(state)
            return inst
        new_fields = dict(x.fields) if x.fields is not None else None
        inst = ELInstance(x.cls, new_fields)
        if hasattr(x, '_interp'):
            inst._interp = x._interp
        return inst
    return x


copy._el_raw_args = True


def deepcopy(interp, x, memo=None):
    """Return a deep copy of x, recursively copying every nested
    container/object. memo tracks already-copied objects by id() so
    cycles and shared references are preserved rather than duplicated."""
    if memo is None:
        memo = {}
    oid = id(x)
    if oid in memo:
        return memo[oid]
    if isinstance(x, list):
        result: list = []
        memo[oid] = result
        for v in x:
            result.append(deepcopy(interp, v, memo))
        return result
    if isinstance(x, dict):
        result_d: dict = {}
        memo[oid] = result_d
        for k, v in x.items():
            result_d[deepcopy(interp, k, memo)] = deepcopy(interp, v, memo)
        return result_d
    if isinstance(x, set):
        result_s: set = set()
        memo[oid] = result_s
        for v in x:
            result_s.add(deepcopy(interp, v, memo))
        return result_s
    if isinstance(x, tuple):
        return tuple(deepcopy(interp, v, memo) for v in x)
    if _is_el_instance(x):
        from el.interpreter import _MISSING as _DUNDER_MISSING
        r = interp._try_dunder(x, '__deepcopy__', [memo])
        if r is not _DUNDER_MISSING:
            memo[oid] = r
            return r
        from el.interpreter import ELInstance
        state = interp._try_dunder(x, '__getstate__', [])
        if state is not _DUNDER_MISSING:
            inst = ELInstance(x.cls, {})
            memo[oid] = inst
            if hasattr(x, '_interp'):
                inst._interp = x._interp
            copied_state = deepcopy(interp, state, memo)
            r = interp._try_dunder(inst, '__setstate__', [copied_state])
            if r is _DUNDER_MISSING and isinstance(copied_state, dict):
                inst.fields.update(copied_state)
            return inst
        new_fields: dict = {}
        inst = ELInstance(x.cls, new_fields)
        memo[oid] = inst
        if x.fields:
            for k, v in x.fields.items():
                new_fields[k] = deepcopy(interp, v, memo)
        if hasattr(x, '_interp'):
            inst._interp = x._interp
        return inst
    return x


deepcopy._el_raw_args = True


import copy as _copy_module

Error = _copy_module.Error
error = _copy_module.error


__all__ = [
    'copy',
    'deepcopy',
    'Error',
    'error',
]
