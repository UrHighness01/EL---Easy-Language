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


class BoundArguments:
    # Mirrors CPython's BoundArguments: `.arguments` holds only the
    # arguments the caller actually supplied (never synthesized
    # defaults), and `.args`/`.kwargs` are derived views over it. The
    # previous implementation eagerly packed default values into `.args`
    #/`.kwargs` and even moved keyword-passed positional-or-keyword
    # arguments into `.args`, so e.g. sig.bind(5) on `def f(a, b=1)`
    # exposed args=(5, 1) instead of (5,), and sig.bind(b=5) on
    # `def f(a=1, b=2)` exposed args=(1, 5) instead of kwargs={'b': 5}.
    def __init__(self, signature, arguments):
        self._signature = signature
        self.arguments = dict(arguments)

    @property
    def args(self):
        args = []
        for param_name, param in self._signature.parameters.items():
            if param.kind in (Parameter.VAR_KEYWORD, Parameter.KEYWORD_ONLY):
                break
            try:
                arg = self.arguments[param_name]
            except KeyError:
                # Missing parameter: stop here; anything after it that was
                # supplied by keyword belongs in `.kwargs`.
                break
            else:
                if param.kind == Parameter.VAR_POSITIONAL:
                    args.extend(arg)
                else:
                    args.append(arg)
        return tuple(args)

    @property
    def kwargs(self):
        kwargs = {}
        kwargs_started = False
        for param_name, param in self._signature.parameters.items():
            if not kwargs_started:
                if param.kind in (Parameter.VAR_KEYWORD, Parameter.KEYWORD_ONLY):
                    kwargs_started = True
                else:
                    if param_name not in self.arguments:
                        kwargs_started = True
                        continue
            if not kwargs_started:
                continue
            try:
                arg = self.arguments[param_name]
            except KeyError:
                pass
            else:
                if param.kind == Parameter.VAR_KEYWORD:
                    kwargs.update(arg)
                else:
                    kwargs[param_name] = arg
        return kwargs

    def apply_defaults(self):
        """Fill in default values for missing arguments (and empty
        tuples/dicts for *args/**kwargs), matching CPython's
        BoundArguments.apply_defaults()."""
        new_arguments = {}
        for name, param in self._signature.parameters.items():
            if name in self.arguments:
                new_arguments[name] = self.arguments[name]
            elif param.default is not Parameter.empty:
                new_arguments[name] = param.default
            elif param.kind is Parameter.VAR_POSITIONAL:
                new_arguments[name] = ()
            elif param.kind is Parameter.VAR_KEYWORD:
                new_arguments[name] = {}
        self.arguments = new_arguments

    def __repr__(self):
        return f"<BoundArguments ({', '.join(str(a) for a in self.args)})>"


class Signature:
    def __init__(self, parameters):
        self.parameters = {p.name: p for p in parameters}

    def __str__(self):
        return "(" + ", ".join(str(p) for p in self.parameters.values()) + ")"

    def __repr__(self):
        return f"<Signature {str(self)}>"

    def _bind(self, args, kwargs, partial):
        args = list(args)
        kwargs = dict(kwargs)
        arguments = {}
        params = list(self.parameters.values())
        idx = 0
        # Positional phase: consume positional arguments against the
        # leading positional-or-keyword parameters (or *args).
        ai = 0
        while ai < len(args):
            if idx >= len(params):
                raise TypeError("too many positional arguments")
            p = params[idx]
            if p.kind in (Parameter.KEYWORD_ONLY, Parameter.VAR_KEYWORD):
                raise TypeError("too many positional arguments")
            if p.kind == Parameter.VAR_POSITIONAL:
                arguments[p.name] = tuple(args[ai:])
                ai = len(args)
                idx += 1
                break
            if p.name in kwargs:
                raise TypeError(f"multiple values for argument '{p.name}'")
            arguments[p.name] = args[ai]
            ai += 1
            idx += 1
        # Keyword phase: bind remaining parameters by name. Defaults are
        # deliberately not inserted here (matching CPython - only
        # apply_defaults() does that), and a missing required parameter
        # raises unless this is bind_partial().
        kwargs_param = None
        for p in params[idx:]:
            if p.kind == Parameter.VAR_KEYWORD:
                kwargs_param = p
                continue
            if p.kind == Parameter.VAR_POSITIONAL:
                continue
            if p.name in kwargs:
                arguments[p.name] = kwargs.pop(p.name)
            elif not partial and p.default is Parameter.empty:
                argtype = ' keyword-only' if p.kind == Parameter.KEYWORD_ONLY else ''
                raise TypeError(f"missing a required{argtype} argument: '{p.name}'")
        if kwargs:
            if kwargs_param is not None:
                arguments[kwargs_param.name] = kwargs
            else:
                unexpected = next(iter(kwargs))
                raise TypeError(f"got an unexpected keyword argument {unexpected!r}")
        return BoundArguments(self, arguments)

    def bind(self, *args, **kwargs):
        return self._bind(args, kwargs, False)

    def bind_partial(self, *args, **kwargs):
        return self._bind(args, kwargs, True)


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
    # A bound EL method (an instance method accessed via `instance.
    # method`, or a classmethod accessed either way) carries
    # _bound_self or _bound_class_only, set when the interpreter binds
    # it - real Python's own ismethod() has no concept of this EL-
    # specific bound-function representation, so without this check it
    # always returned False for one, unlike for a genuine bound
    # MethodType.
    if hasattr(obj, '_bound_self') or hasattr(obj, '_bound_class_only'):
        return True
    return _inspect_module.ismethod(obj)


def iscoroutinefunction(obj):
    if _is_el_function(obj):
        return type(obj).__name__ == 'AsyncFunction'
    return _inspect_module.iscoroutinefunction(obj)


def isgeneratorfunction(obj):
    if _is_el_function(obj):
        return type(obj).__name__ == 'GeneratorFunction'
    return _inspect_module.isgeneratorfunction(obj)


def isasyncgenfunction(obj):
    if _is_el_function(obj):
        return type(obj).__name__ == 'AsyncGeneratorFunction'
    return _inspect_module.isasyncgenfunction(obj)


def isclass(obj):
    if hasattr(obj, 'attrs') and hasattr(obj, 'name') and hasattr(obj, 'base'):
        return True
    return _inspect_module.isclass(obj)


def ismodule(obj):
    # An EL module is a plain dict carrying '__name__'/'__file__' (see
    # the interpreter's module loader) - not a types.ModuleType, so
    # real inspect.ismodule() always returned False for it.
    if isinstance(obj, dict) and '__name__' in obj and '__file__' in obj:
        return True
    return _inspect_module.ismodule(obj)


def isgenerator(obj):
    # EL's own generator objects (def ... yield / generator expressions)
    # are custom classes, not real Python generator types, so real
    # inspect.isgenerator() always returned False for them.
    if type(obj).__name__ in ('Generator', 'GenExprGenerator'):
        return True
    return _inspect_module.isgenerator(obj)


def isawaitable(obj):
    return _inspect_module.isawaitable(obj)


def isbuiltin(obj):
    if type(obj).__name__ == 'BuiltinFunction':
        return True
    return _inspect_module.isbuiltin(obj)


def getdoc(interp, obj):
    # EL's own objects aren't real Python objects, so Python's
    # inspect.getdoc() reads unrelated dataclass-generated __doc__
    # strings off the EL wrapper classes themselves (e.g. "ELClass(name:
    # 'str', ...)" for a class, or "ELInstance(cls: ...)" for an
    # instance) instead of the user's docstring, which lives in
    # ELClass.attrs / the Function's own instance __dict__. Tagged
    # _el_raw_args so an ELInstance reaches this function as itself
    # rather than being flattened to a plain dict of its fields by the
    # generic FFI boundary (which made getdoc() return dict's docstring).
    type_name = type(obj).__name__
    if type_name in ('PythonFunction', 'PythonMethod'):
        target = getattr(obj, 'py_func', None) or getattr(obj, 'py_method', None)
        return _inspect_module.getdoc(target) if target is not None else None
    if type_name == 'BuiltinFunction':
        python_type = getattr(obj, '_python_type', None)
        return _inspect_module.getdoc(python_type) if python_type is not None else None
    if _is_el_function(obj):
        doc = getattr(obj, '__dict__', {}).get('__doc__')
        return _inspect_module.cleandoc(doc) if isinstance(doc, str) else None
    if _is_el_class(obj):
        from el.interpreter import _c3_mro
        for cur in _c3_mro(obj):
            if '__doc__' in cur.attrs:
                doc = cur.attrs['__doc__']
                if doc is not None:
                    return _inspect_module.cleandoc(doc) if isinstance(doc, str) else None
        return None
    from el.interpreter import ELInstance, _c3_mro
    if isinstance(obj, ELInstance):
        if obj.fields and '__doc__' in obj.fields:
            doc = obj.fields['__doc__']
            return _inspect_module.cleandoc(doc) if isinstance(doc, str) else None
        for cur in _c3_mro(obj.cls):
            if '__doc__' in cur.attrs:
                doc = cur.attrs['__doc__']
                if doc is not None:
                    return _inspect_module.cleandoc(doc) if isinstance(doc, str) else None
        return None
    return _inspect_module.getdoc(obj)


getdoc._el_raw_args = True


def cleandoc(doc):
    return _inspect_module.cleandoc(doc)


def _is_el_class(obj):
    return hasattr(obj, 'attrs') and hasattr(obj, 'name') and hasattr(obj, 'base')


# _interp_ref is injected by the EL module loader when available (see
# functools.py for the same pattern) - needed to call a predicate using
# EL's (interp, args) calling convention, since e.g. the inspect module's
# own isfunction/isclass are exposed to EL code as BuiltinFunction/
# PythonFunction wrappers, not plain Python callables.
_interp_ref = None


def _is_el_callable(f):
    return type(f).__name__ in ('Function', 'AsyncFunction', 'GeneratorFunction',
                                 'BuiltinFunction', 'PythonFunction', 'PythonMethod')


def _call_predicate(predicate, value):
    if _is_el_callable(predicate) and _interp_ref is not None:
        return predicate(_interp_ref, [value])
    return predicate(value)


def getmembers(obj, predicate=None):
    if _is_el_class(obj):
        # An ELClass isn't a real Python object - it's own members are
        # a plain dict (walked via the MRO, matching how Python's own
        # getmembers() also only shows each name once, from its most-
        # derived definition), not inspectable via Python's real
        # getattr()-based inspect.getmembers().
        from el.interpreter import _c3_mro
        names = {}
        for cls in reversed(_c3_mro(obj)):
            for name, value in cls.attrs.items():
                names[name] = value
        items = sorted(names.items())
        if predicate is None:
            return items
        return [(name, value) for name, value in items if _call_predicate(predicate, value)]
    if predicate is None:
        return _inspect_module.getmembers(obj)
    return _inspect_module.getmembers(obj, lambda v: _call_predicate(predicate, v))


__all__ = [
    'Parameter', 'Signature', 'signature', 'getfullargspec',
    'isfunction', 'ismethod', 'isclass', 'getmembers',
    'iscoroutinefunction', 'isgeneratorfunction', 'isasyncgenfunction',
    'ismodule', 'isgenerator', 'isawaitable', 'isbuiltin',
    'getdoc', 'cleandoc',
]
