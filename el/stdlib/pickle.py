"""
EL Pickle Standard Library Module

Thin FFI wrapper around Python's real pickle module. Serialization
format compatibility (not a pure-EL algorithmic concern) is exactly
why this stays an FFI wrapper rather than a pure_stdlib reimplementation.

dumps/loads/dump/load are tagged _el_raw_args so they receive real EL
values (ELInstance, etc.) rather than the generic FFI boundary's
el_to_python conversion, which reduces any ELInstance to a bare dict
of its fields and would otherwise silently lose the object's class
identity on every round-trip.
"""

import pickle as _pickle


def _is_el_instance(obj):
    return type(obj).__name__ == 'ELInstance'


def _to_pickleable(obj, interp=None, seen=None):
    """Recursively convert EL values to a plain, real-pickle-able
    structure, wrapping each ELInstance in an envelope that records its
    class name and field values so _from_pickled can reconstruct it.

    `seen` maps id(obj) -> (obj, converted) so repeated references reuse
    the same converted surrogate object. Real pickle's own memo then
    preserves shared references and terminates reference cycles (e.g. a
    self-referential class instance or list/dict) instead of recursing
    until RecursionError. Keeping the original object in the entry also
    stops its id from being recycled mid-conversion."""
    if seen is None:
        seen = {}
    obj_id = id(obj)
    cached = seen.get(obj_id)
    if cached is not None:
        return cached[1]
    if _is_el_instance(obj):
        from el.interpreter import _MISSING
        if interp is not None:
            reduced = interp._try_dunder(obj, '__reduce__', [])
            if reduced is not _MISSING and isinstance(reduced, tuple) and len(reduced) >= 2:
                callable_, ctor_args = reduced[0], reduced[1]
                from el.interpreter import ELClass
                if isinstance(callable_, ELClass):
                    # Convert args before memoizing the envelope: as with
                    # real pickle, a __reduce__ whose args refer back to
                    # the instance itself cannot be reconstructed.
                    converted_args = _to_pickleable(list(ctor_args), interp, seen)
                    env = {
                        '__el_pickle_reduce_class__': callable_.name,
                        '__el_pickle_reduce_args__': converted_args,
                    }
                    seen[obj_id] = (obj, env)
                    return env
        env = {'__el_pickle_class__': obj.cls.name}
        seen[obj_id] = (obj, env)
        if interp is not None:
            state = interp._try_dunder(obj, '__getstate__', [])
            if state is not _MISSING:
                env['__el_pickle_state__'] = _to_pickleable(state, interp, seen)
                return env
        fields = obj.fields or {}
        env['__el_pickle_fields__'] = {k: _to_pickleable(v, interp, seen) for k, v in fields.items()}
        return env
    if isinstance(obj, dict):
        out = {}
        seen[obj_id] = (obj, out)
        for k, v in obj.items():
            out[k] = _to_pickleable(v, interp, seen)
        return out
    if isinstance(obj, list):
        out = []
        seen[obj_id] = (obj, out)
        for v in obj:
            out.append(_to_pickleable(v, interp, seen))
        return out
    if isinstance(obj, tuple):
        out = tuple(_to_pickleable(v, interp, seen) for v in obj)
        seen[obj_id] = (obj, out)
        return out
    if isinstance(obj, set):
        out = set()
        seen[obj_id] = (obj, out)
        for v in obj:
            out.add(_to_pickleable(v, interp, seen))
        return out
    return obj


def _from_pickled(obj, interp, memo=None):
    """Reverse of _to_pickleable: reconstruct ELInstances from their
    envelopes, looking up the class by name in the interpreter's
    globals (falls back to a plain dict if the class no longer exists,
    rather than failing the whole load).

    `memo` maps id(raw) -> rebuilt object and is populated *before*
    recursing into children, so shared references and cycles (including
    self-referential EL instances and containers) restore as the same
    object instead of recursing forever."""
    if memo is None:
        memo = {}
    obj_id = id(obj)
    if obj_id in memo:
        return memo[obj_id]
    if isinstance(obj, dict) and '__el_pickle_reduce_class__' in obj and '__el_pickle_reduce_args__' in obj:
        ctor_args = _from_pickled(obj['__el_pickle_reduce_args__'], interp, memo)
        cls = None
        if interp is not None:
            try:
                cls = interp.globals.get(obj['__el_pickle_reduce_class__'])
            except Exception:
                cls = None
        from el.interpreter import ELClass
        if isinstance(cls, ELClass) and interp is not None:
            result = cls(interp, list(ctor_args))
        else:
            result = ctor_args
        memo[obj_id] = result
        return result
    if isinstance(obj, dict) and '__el_pickle_class__' in obj and '__el_pickle_state__' in obj:
        cls = None
        if interp is not None:
            try:
                cls = interp.globals.get(obj['__el_pickle_class__'])
            except Exception:
                cls = None
        from el.interpreter import ELClass, ELInstance, _MISSING
        if isinstance(cls, ELClass):
            instance = ELInstance(cls, {})
            instance._interp = interp
            memo[obj_id] = instance
            state = _from_pickled(obj['__el_pickle_state__'], interp, memo)
            r = interp._try_dunder(instance, '__setstate__', [state])
            if r is _MISSING and isinstance(state, dict):
                instance.fields.update(state)
            return instance
        state = _from_pickled(obj['__el_pickle_state__'], interp, memo)
        memo[obj_id] = state
        return state
    if isinstance(obj, dict) and '__el_pickle_class__' in obj and '__el_pickle_fields__' in obj:
        cls = None
        if interp is not None:
            try:
                cls = interp.globals.get(obj['__el_pickle_class__'])
            except Exception:
                cls = None
        from el.interpreter import ELClass, ELInstance
        if isinstance(cls, ELClass):
            instance = ELInstance(cls, {})
            instance._interp = interp
            memo[obj_id] = instance
            for k, v in obj['__el_pickle_fields__'].items():
                instance.fields[k] = _from_pickled(v, interp, memo)
            return instance
        fields = {}
        memo[obj_id] = fields
        for k, v in obj['__el_pickle_fields__'].items():
            fields[k] = _from_pickled(v, interp, memo)
        return fields
    if isinstance(obj, dict):
        out = {}
        memo[obj_id] = out
        for k, v in obj.items():
            out[k] = _from_pickled(v, interp, memo)
        return out
    if isinstance(obj, list):
        out = []
        memo[obj_id] = out
        for v in obj:
            out.append(_from_pickled(v, interp, memo))
        return out
    if isinstance(obj, tuple):
        out = tuple(_from_pickled(v, interp, memo) for v in obj)
        memo[obj_id] = out
        return out
    if isinstance(obj, set):
        out = set()
        memo[obj_id] = out
        for v in obj:
            out.add(_from_pickled(v, interp, memo))
        return out
    return obj


def dumps(interp, obj, protocol=None):
    return _pickle.dumps(_to_pickleable(obj, interp), protocol)


dumps._el_raw_args = True


def loads(interp, data):
    return _from_pickled(_pickle.loads(data), interp)


loads._el_raw_args = True


class _ELFileAdapter:
    """Lets real Python's pickle.dump()/pickle.load() call .write()/
    .read() on an EL-native file-like object (e.g. io.el's pure-EL
    BytesIO, what io.BytesIO() actually returns) the same way it would
    call them on a genuine Python file handle. Needed because such an
    object is an ELInstance, and passing it straight through would
    reach pickle only after the generic FFI boundary's el_to_python
    flattens it to a plain dict of fields, losing its .write()/.read()
    methods entirely - but this function is tagged _el_raw_args, so it
    sees the real ELInstance and can call its methods with EL's own
    (interp, args) calling convention instead."""

    def __init__(self, interp, el_obj):
        self._interp = interp
        self._el_obj = el_obj

    def write(self, data):
        write_fn = self._el_obj.get_attr('write')
        return write_fn(self._interp, [data])

    def read(self, size=-1):
        read_fn = self._el_obj.get_attr('read')
        return read_fn(self._interp, [size])

    def readline(self, size=-1):
        readline_fn = self._el_obj.get_attr('readline')
        return readline_fn(self._interp, [])


def _as_py_file(interp, file):
    if type(file).__name__ == 'ELInstance':
        return _ELFileAdapter(interp, file)
    return file


def dump(interp, obj, file, protocol=None):
    _pickle.dump(_to_pickleable(obj, interp), _as_py_file(interp, file), protocol)


dump._el_raw_args = True


def load(interp, file):
    return _from_pickled(_pickle.load(_as_py_file(interp, file)), interp)


load._el_raw_args = True


PickleError = _pickle.PickleError
PicklingError = _pickle.PicklingError
UnpicklingError = _pickle.UnpicklingError
HIGHEST_PROTOCOL = _pickle.HIGHEST_PROTOCOL
DEFAULT_PROTOCOL = _pickle.DEFAULT_PROTOCOL


__all__ = [
    'dumps', 'loads', 'dump', 'load',
    'PickleError', 'PicklingError', 'UnpicklingError',
    'HIGHEST_PROTOCOL', 'DEFAULT_PROTOCOL',
]
