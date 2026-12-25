"""
EL inspect Standard Library Module

A pragmatic subset of Python's real inspect module: signature()/
getfullargspec() work for both real Python callables (delegating to
the real inspect module) and EL's own Function/AsyncFunction/
GeneratorFunction objects (introspected directly, since they're not
real Python functions and so aren't inspectable by the real module).
Positional-only/keyword-only markers and default values aren't
reconstructed for EL functions (EL stores default *expressions* to be
evaluated at call time, not plain values, so they can't be shown
without an interpreter) - parameter names/order/vararg/kwvar are.
"""

import inspect as _inspect_module


class Parameter:
    POSITIONAL_OR_KEYWORD = _inspect_module.Parameter.POSITIONAL_OR_KEYWORD
    VAR_POSITIONAL = _inspect_module.Parameter.VAR_POSITIONAL
    VAR_KEYWORD = _inspect_module.Parameter.VAR_KEYWORD
    KEYWORD_ONLY = _inspect_module.Parameter.KEYWORD_ONLY
    empty = _inspect_module.Parameter.empty

    def __init__(self, name, kind, default=_inspect_module.Parameter.empty):
        self.name = name
        self.kind = kind
        self.default = default

    def __repr__(self):
        return f"<Parameter \"{self.name}\">"

    def __str__(self):
        if self.kind == Parameter.VAR_POSITIONAL:
            return "*" + self.name
        if self.kind == Parameter.VAR_KEYWORD:
            return "**" + self.name
        if self.default is not Parameter.empty:
            return f"{self.name}={self.default!r}"
        return self.name


class Signature:
    def __init__(self, parameters):
        self.parameters = {p.name: p for p in parameters}

    def __str__(self):
        return "(" + ", ".join(str(p) for p in self.parameters.values()) + ")"

    def __repr__(self):
        return f"<Signature {str(self)}>"


def _is_el_function(obj):
    return hasattr(obj, 'params') and hasattr(obj, 'body') and hasattr(obj, 'closure')


def _el_function_parameters(fn):
    # fn.params holds positional-or-keyword params first, then
    # keyword-only ones (the last kwonly_count of them) - matching
    # Python's own display order: positional-or-keyword, *vararg,
    # keyword-only, **kwvar. Default values (already evaluated at def
    # time, not raw expressions) live in fn._default_exprs.
    defaults = getattr(fn, '_default_exprs', None) or {}
    kwonly_count = getattr(fn, 'kwonly_count', 0) or 0
    names = list(fn.params)
    split = len(names) - kwonly_count if kwonly_count else len(names)
    positional_names, kwonly_names = names[:split], names[split:]
    params = []
    for name in positional_names:
        params.append(Parameter(name, Parameter.POSITIONAL_OR_KEYWORD, defaults.get(name, Parameter.empty)))
    vararg = getattr(fn, 'vararg', None)
    if vararg:
        params.append(Parameter(vararg, Parameter.VAR_POSITIONAL))
    for name in kwonly_names:
        params.append(Parameter(name, Parameter.KEYWORD_ONLY, defaults.get(name, Parameter.empty)))
    kwvar = getattr(fn, 'kwvar', None)
    if kwvar:
        params.append(Parameter(kwvar, Parameter.VAR_KEYWORD))
    return params


def signature(obj):
    if _is_el_function(obj):
        return Signature(_el_function_parameters(obj))
    return _inspect_module.signature(obj)


def getfullargspec(obj):
    if _is_el_function(obj):
        all_defaults = getattr(obj, '_default_exprs', None) or {}
        kwonly_count = getattr(obj, 'kwonly_count', 0) or 0
        names = list(obj.params)
        split = len(names) - kwonly_count if kwonly_count else len(names)
        positional_names, kwonly_names = names[:split], names[split:]
        pos_defaults = tuple(all_defaults[n] for n in positional_names if n in all_defaults)
        kwonly_defaults = {n: all_defaults[n] for n in kwonly_names if n in all_defaults}
        return _inspect_module.FullArgSpec(
            args=positional_names,
            varargs=getattr(obj, 'vararg', None),
            varkw=getattr(obj, 'kwvar', None),
            defaults=pos_defaults or None,
            kwonlyargs=kwonly_names,
            kwonlydefaults=kwonly_defaults or None,
            annotations={},
        )
    return _inspect_module.getfullargspec(obj)


def isfunction(obj):
    if _is_el_function(obj):
        return True
    return _inspect_module.isfunction(obj)


def ismethod(obj):
    return _inspect_module.ismethod(obj)


def isclass(obj):
    if hasattr(obj, 'attrs') and hasattr(obj, 'name') and hasattr(obj, 'base'):
        return True
    return _inspect_module.isclass(obj)


__all__ = [
    'Parameter', 'Signature', 'signature', 'getfullargspec',
    'isfunction', 'ismethod', 'isclass',
]
