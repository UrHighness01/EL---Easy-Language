from __future__ import annotations

from typing import Any, List
import json

from .ir import Chunk, Op, Instr, FunctionValue


class VMError(RuntimeError):
    pass


class VM:
    def __init__(
        self,
        trace: bool = False,
        trace_verbose: bool = False,
        trace_locals: bool = False,
        trace_upvalues: bool = False,
        trace_upvalues_names: bool = False,
        trace_repr_limit: int | None = None,
        trace_every: int | None = None,
        trace_labels: bool = False,
        trace_src: bool = False,
        profile: bool = False,
        profile_json: bool = False,
        profile_topn: int | None = None,
        profile_out: str | None = None,
        profile_categories: bool = False,
    ) -> None:
        self.stack: List[Any] = []
        self.globals: dict[str, Any] = {}
        self.trace: bool = trace
        self.trace_verbose: bool = trace_verbose
        self.trace_locals: bool = trace_locals
        # Whether to include upvalues snapshot in verbose trace output
        self.trace_upvalues: bool = trace_upvalues
        # When printing upvalues, include names (name=value) when available
        self.trace_upvalues_names: bool = trace_upvalues_names
        # Max length of repr strings in trace (None disables truncation)
        self.trace_repr_limit: int | None = trace_repr_limit
        # Print every Nth instruction in trace (None means every instruction)
        self.trace_every: int | None = trace_every
        # Include current label (if instruction address is a jump target)
        self.trace_labels: bool = trace_labels
        # Include source location (line, col) from Instr.loc when available
        self.trace_src: bool = trace_src
        # Minimal opcode profiler (counts per opcode)
        self.profile: bool = profile
        self.profile_counts: dict[str, int] = {}
        self.profile_json: bool = profile_json
        self.profile_topn: int | None = profile_topn
        self.profile_out: str | None = profile_out
        self.profile_categories: bool = profile_categories
        # Minimal builtins registry
        self.builtins: dict[str, Any] = {
            'len': lambda x: len(x),
            'print': print,
            'range': range,
        }

    def run(self, chunk: Chunk) -> Any:
        stack = self.stack

        class Frame:
            __slots__ = ("chunk", "ip", "locals", "try_stack", "current_exc", "fn", "label_targets")
            chunk: Chunk
            ip: int
            locals: List[Any]
            try_stack: List[int]
            current_exc: Any
            fn: FunctionValue | None
            label_targets: set[int]
            def __init__(self, ch: Chunk):
                self.chunk = ch
                self.ip = 0
                # Explicitly type locals as List[Any] so Pylance accepts non-None values
                self.locals = [None] * ch.nlocals  # type: List[Any]
                self.try_stack = []
                self.current_exc = None
                self.fn = None
                # Precompute jump/handler targets for label awareness in traces
                t: set[int] = set()
                for ins in ch.code:
                    if ins.arg is None:
                        continue
                    if ins.op in (Op.JUMP, Op.JUMP_IF_FALSE, Op.FOR_ITER, Op.PUSH_TRY):
                        try:
                            t.add(int(ins.arg))
                        except Exception:
                            pass
                self.label_targets = t

        frames: List[Frame] = [Frame(chunk)]

        class Cell:
            """A heap cell to support writeable upvalues shared across frames."""
            __slots__ = ("value",)
            def __init__(self, value: Any):
                self.value = value

        class Closure:
            def __init__(self, fn: FunctionValue, upvalues: List[Any]):
                self.fn = fn
                self.upvalues = upvalues

        def pop() -> Any:
            if not stack:
                raise VMError("Stack underflow")
            return stack.pop()

        # Helper to compute the concrete base index for upvalues within a frame's locals
        # Ensures static type checkers see a definite int rather than Optional[int].
        def _upvalue_base(fn: FunctionValue) -> int:
            uvb = getattr(fn, 'upvalue_base', None)
            if isinstance(uvb, int):
                return uvb
            return fn.nparams + (1 if fn.vararg else 0) + (1 if fn.kwvar else 0)

        try:
            steps = 0  # total executed instruction count for trace sampling
            while frames:
                fr = frames[-1]
                code: List[Instr] = fr.chunk.code
                if fr.ip >= len(code):
                    # Implicit return None at end of chunk
                    ret = None if not stack else pop()
                    frames.pop()
                    if not frames:
                        return ret
                    stack.append(ret)
                    continue
                ins = code[fr.ip]
                fr.ip += 1
                op = ins.op
                arg = ins.arg

                # Profile opcode execution
                if self.profile:
                    k = op.name
                    self.profile_counts[k] = self.profile_counts.get(k, 0) + 1

                steps += 1

                do_trace = self.trace and (
                    (self.trace_every is None) or (self.trace_every <= 1) or (steps % int(self.trace_every) == 0)
                )

                if do_trace:
                    # Lightweight trace line: ip/op/arg and current stack size
                    ip_str = f"{fr.ip - 1:04d}"
                    arg_str = (str(int(arg)) if arg is not None else "")
                    if self.trace_verbose:
                        def _lim(txt: str) -> str:
                            lim = getattr(self, 'trace_repr_limit', None)
                            if lim is None:
                                return txt
                            try:
                                n = int(lim)
                            except Exception:
                                return txt
                            if n <= 0 or len(txt) <= n:
                                return txt
                            return txt[:n] + "..."
                        # Show a compact snapshot of the stack (repr) and try stack depth
                        snap = _lim(repr(stack))
                        try_depth = len(fr.try_stack)
                        msg = f"TRACE {ip_str}: {op.name} {arg_str} | stack_size={len(stack)} | stack={snap} | try_depth={try_depth}"
                        if getattr(self, 'trace_labels', False) and (fr.ip - 1) in fr.label_targets:
                            msg += f" | label=L{fr.ip - 1}"
                        if self.trace_locals:
                            # Print locals snapshot as well
                            msg += f" | locals={_lim(repr(fr.locals))}"
                        # Optional upvalues snapshot if we have function metadata
                        if getattr(self, 'trace_upvalues', False) and fr.fn is not None and fr.fn.upvalue_names:
                            def _uv_base(f: FunctionValue) -> int:
                                uvb = getattr(f, 'upvalue_base', None)
                                if isinstance(uvb, int):
                                    return uvb
                                return f.nparams + (1 if f.vararg else 0) + (1 if f.kwvar else 0)
                            base = _uv_base(fr.fn)
                            nup = len(fr.fn.upvalue_names or [])
                            ups_render: List[str] = []
                            for i in range(nup):
                                idx = base + i
                                if 0 <= idx < len(fr.locals):
                                    val = fr.locals[idx]
                                    if getattr(self, 'trace_upvalues_names', False):
                                        name = fr.fn.upvalue_names[i]
                                        ups_render.append(f"{name}={repr(val)}")
                                    else:
                                        ups_render.append(repr(val))
                            if getattr(self, 'trace_upvalues_names', False):
                                msg += f" | upvalues={{" + _lim(", ".join(ups_render)) + "}}"
                            else:
                                msg += f" | upvalues=[" + _lim(", ".join(ups_render)) + "]"
                        if getattr(self, 'trace_src', False):
                            loc = ins.loc if 'ins' in locals() else None
                            if loc is not None:
                                msg += f" | loc=@{loc}"
                        print(msg)
                    else:
                        base = f"TRACE {ip_str}: {op.name} {arg_str} | stack_size={len(stack)}"
                        if getattr(self, 'trace_labels', False) and (fr.ip - 1) in fr.label_targets:
                            base += f" | label=L{fr.ip - 1}"
                        if getattr(self, 'trace_src', False):
                            loc = ins.loc if 'ins' in locals() else None
                            if loc is not None:
                                base += f" | loc=@{loc}"
                        print(base)

                if op is Op.CONST:
                    stack.append(fr.chunk.constants[int(arg)])  # type: ignore[arg-type]
                elif op is Op.LOAD_GLOBAL:
                    name = fr.chunk.constants[int(arg)]  # type: ignore[arg-type]
                    if not isinstance(name, str):
                        raise VMError("LOAD_GLOBAL expects a string constant index")
                    if name in self.globals:
                        stack.append(self.globals[name])
                    elif name in self.builtins:
                        stack.append(self.builtins[name])
                    else:
                        raise VMError(f"Unknown global '{name}'")
                elif op is Op.STORE_GLOBAL:
                    name = fr.chunk.constants[int(arg)]  # type: ignore[arg-type]
                    if not isinstance(name, str):
                        raise VMError("STORE_GLOBAL expects a string constant index")
                    val = pop()
                    self.globals[name] = val
                elif op is Op.LOAD:
                    slot = fr.locals[int(arg)]  # type: ignore[arg-type]
                    # Transparent cell unboxing for locals
                    if isinstance(slot, Cell):
                        stack.append(slot.value)
                    else:
                        stack.append(slot)
                elif op is Op.STORE:
                    val = pop()
                    idx = int(arg)  # type: ignore[arg-type]
                    cur = fr.locals[idx]
                    if isinstance(cur, Cell):
                        cur.value = val
                    else:
                        fr.locals[idx] = val
                elif op is Op.ADD:
                    b = pop(); a = pop()
                    stack.append(a + b)
                elif op is Op.SUB:
                    b = pop(); a = pop()
                    stack.append(a - b)
                elif op is Op.MUL:
                    b = pop(); a = pop()
                    stack.append(a * b)
                elif op is Op.DIV:
                    b = pop(); a = pop()
                    stack.append(a / b)
                elif op is Op.MOD:
                    b = pop(); a = pop()
                    stack.append(a % b)
                elif op is Op.FLOORDIV:
                    b = pop(); a = pop()
                    stack.append(a // b)
                elif op is Op.POW:
                    b = pop(); a = pop()
                    stack.append(a ** b)
                elif op is Op.DUP:
                    a = pop(); stack.append(a); stack.append(a)
                elif op is Op.NEG:
                    a = pop(); stack.append(-a)
                elif op is Op.NOT:
                    a = pop(); stack.append(not a)
                elif op is Op.MAKE_LIST:
                    n = int(arg or 0)
                    vals = [pop() for _ in range(n)][::-1]
                    stack.append(list(vals))
                elif op is Op.MAKE_TUPLE:
                    n = int(arg or 0)
                    vals = [pop() for _ in range(n)][::-1]
                    stack.append(tuple(vals))
                elif op is Op.MAKE_DICT:
                    n = int(arg or 0)
                    # Expect 2*n items on stack: ... key value ... in evaluation order
                    items = [pop() for _ in range(2*n)][::-1]
                    d: dict[Any, Any] = {}
                    for i in range(0, len(items), 2):
                        k = items[i]; v = items[i+1]
                        d[k] = v
                    stack.append(d)
                elif op is Op.MAKE_SET:
                    n = int(arg or 0)
                    vals = [pop() for _ in range(n)][::-1]
                    stack.append(set(vals))
                elif op is Op.INDEX:
                    idx = pop(); seq = pop(); stack.append(seq[idx])
                elif op is Op.SLICE:
                    mask = int(arg or 0)
                    step = end = start = None
                    if mask & 4:
                        step = pop()
                    if mask & 2:
                        end = pop()
                    if mask & 1:
                        start = pop()
                    seq = pop()
                    stack.append(seq[slice(start, end, step)])
                elif op is Op.LIST_APPEND:
                    val = pop(); lst = pop(); lst.append(val); stack.append(lst)
                elif op is Op.LIST_EXTEND:
                    it = pop(); lst = pop(); lst.extend(it); stack.append(lst)
                elif op is Op.SET_ADD:
                    val = pop(); st = pop(); st.add(val); stack.append(st)
                elif op is Op.DICT_SET:
                    val = pop(); key = pop(); d = pop(); d[key] = val; stack.append(d)
                elif op is Op.DICT_UPDATE:
                    mapping = pop(); d = pop(); d.update(mapping); stack.append(d)
                elif op is Op.IN:
                    container = pop(); item = pop(); stack.append(item in container)
                elif op is Op.LEN:
                    a = pop(); stack.append(len(a))
                elif op is Op.GET_ITER:
                    it = iter(pop())
                    stack.append(it)
                elif op is Op.FOR_ITER:
                    it = stack[-1]
                    try:
                        nxt = next(it)
                        stack.append(nxt)
                    except StopIteration:
                        pop()  # remove iterator
                        fr.ip = int(arg)  # type: ignore[arg-type]  # jump out
                elif op is Op.POP:
                    pop()
                elif op is Op.SWAP:
                    a = pop(); b = pop(); stack.append(a); stack.append(b)
                elif op is Op.ROT3:
                    a = pop(); b = pop(); ctop = pop(); stack.append(b); stack.append(a); stack.append(ctop)
                elif op is Op.JUMP:
                    fr.ip = int(arg)  # type: ignore[arg-type]
                elif op is Op.JUMP_IF_FALSE:
                    cond = pop()
                    if not cond:
                        fr.ip = int(arg)  # type: ignore[arg-type]
                elif op is Op.CMP:
                    # arg codes: 0:'<', 1:'<=', 2:'>', 3:'>=', 4:'==', 5:'!='
                    b = pop(); a = pop()
                    if arg == 0:
                        stack.append(a < b)
                    elif arg == 1:
                        stack.append(a <= b)
                    elif arg == 2:
                        stack.append(a > b)
                    elif arg == 3:
                        stack.append(a >= b)
                    elif arg == 4:
                        stack.append(a == b)
                    elif arg == 5:
                        stack.append(a != b)
                    else:  # pragma: no cover
                        raise VMError(f"Invalid CMP arg: {arg}")
                elif op is Op.ISINSTANCE:
                    typ = pop(); obj = pop();
                    try:
                        stack.append(isinstance(obj, typ))
                    except Exception as e:
                        raise VMError(f"Invalid isinstance check: {e}") from e
                elif op is Op.LOAD_CURRENT_EXC:
                    # Push the current exception object for this frame
                    stack.append(fr.current_exc)
                elif op is Op.CALL:
                    argc = int(arg or 0)
                    args = [pop() for _ in range(argc)][::-1]
                    callee = pop()
                    if isinstance(callee, FunctionValue):
                        # Create new frame
                        new_fr = Frame(callee.chunk)
                        # Mark the function metadata for tracing (no behavioral impact)
                        new_fr.fn = callee
                        # Bind positional params
                        for i in range(min(callee.nparams, len(args))):
                            new_fr.locals[i] = args[i]
                        # Seed defaults sentinel if needed
                        if getattr(callee, 'default_sentinel', None) is not None:
                            for i in range(len(args), callee.nparams):
                                new_fr.locals[i] = callee.default_sentinel  # type: ignore[attr-defined]
                        frames.append(new_fr)
                    elif isinstance(callee, Closure):
                        fn = callee.fn
                        new_fr = Frame(fn.chunk)
                        new_fr.fn = fn
                        # Make a mapping of upvalue names -> indices
                        if fn.upvalue_names:
                            # Extend locals to accommodate any upvalue slots at the end
                            # We'll append captured values after parameter locals
                            base = _upvalue_base(fn)
                            need = base + len(fn.upvalue_names)
                            if len(new_fr.locals) < need:
                                new_fr.locals.extend([None] * (need - len(new_fr.locals)))
                            for i, name in enumerate(fn.upvalue_names):
                                # Store captured value in extended locals area
                                new_fr.locals[base + i] = callee.upvalues[i]
                        # Bind args
                        for i in range(min(fn.nparams, len(args))):
                            new_fr.locals[i] = args[i]
                        if getattr(fn, 'default_sentinel', None) is not None:
                            for i in range(len(args), fn.nparams):
                                new_fr.locals[i] = fn.default_sentinel  # type: ignore[attr-defined]
                        frames.append(new_fr)
                    elif callable(callee):
                        try:
                            res = callee(*args)
                        except Exception as e:
                            raise VMError(f"Callable raised: {e}") from e
                        stack.append(res)
                    else:
                        raise VMError("Attempted to call a non-function value")
                elif op is Op.PUSH_TRY:
                    # arg is jump target for handler
                    fr.try_stack.append(int(arg or 0))
                elif op is Op.POP_TRY:
                    if fr.try_stack:
                        fr.try_stack.pop()
                elif op is Op.RAISE:
                    exc = pop() if stack else None
                    fr.current_exc = exc
                    # Unwind to nearest handler in this frame
                    while True:
                        if fr.try_stack:
                            handler_ip = fr.try_stack.pop()
                            fr.ip = handler_ip
                            break
                        # No handler in this frame; unwind stack/frame
                        frames.pop()
                        if not frames:
                            # Uncaught; raise VMError
                            raise VMError(f"Uncaught exception: {exc}")
                        fr = frames[-1]
                    # handler will read fr.current_exc as needed
                elif op is Op.RERAISE:
                    exc = fr.current_exc
                    # Clear current frame marker and cascade like RAISE
                    while True:
                        if fr.try_stack:
                            handler_ip = fr.try_stack.pop()
                            fr.ip = handler_ip
                            break
                        frames.pop()
                        if not frames:
                            raise VMError(f"Uncaught exception: {exc}")
                        fr = frames[-1]
                elif op is Op.LOAD_ATTR:
                    # arg is index of attribute name constant
                    name = fr.chunk.constants[int(arg)]  # type: ignore[arg-type]
                    obj = pop()
                    # First, support Python objects directly
                    try:
                        val = getattr(obj, name)
                    except Exception:
                        # Fallback to mapping style
                        try:
                            val = obj[name]
                        except Exception as e:  # pragma: no cover
                            raise VMError(f"Attribute '{name}' not found") from e
                    stack.append(val)
                elif op is Op.STORE_ATTR:
                    name = fr.chunk.constants[int(arg)]  # type: ignore[arg-type]
                    val = pop(); obj = pop()
                    try:
                        setattr(obj, name, val)
                    except Exception:
                        try:
                            obj[name] = val
                        except Exception as e:  # pragma: no cover
                            raise VMError(f"Cannot set attribute '{name}'") from e
                elif op is Op.CALL_EX:
                    # Stack: ..., callee, pos_list, kw_dict
                    kw = pop(); pos = pop(); callee = pop()
                    if not isinstance(pos, list) or not isinstance(kw, dict):
                        raise VMError("CALL_EX expects (pos_list, kw_dict)")
                    if isinstance(callee, FunctionValue):
                        # Create frame
                        new_fr = Frame(callee.chunk)
                        new_fr.fn = callee
                        # Basic positional binding to defined params; extra go to vararg if present
                        params = callee.params or [f"p{i}" for i in range(callee.nparams)]
                        vararg_name = callee.vararg
                        kwvar_name = callee.kwvar
                        # Bind positional up to nparams
                        nbind = min(len(params), len(pos))
                        for i in range(nbind):
                            new_fr.locals[i] = pos[i]
                        # Seed remaining param locals with a sentinel when defaults exist
                        if getattr(callee, 'default_sentinel', None) is not None:
                            for i in range(nbind, len(params)):
                                new_fr.locals[i] = callee.default_sentinel  # type: ignore[attr-defined]
                        # Remaining positional -> vararg tuple if available
                        if len(pos) > nbind:
                            if vararg_name is not None:
                                vararg_index = len(params)
                                if vararg_index >= len(new_fr.locals):
                                    new_fr.locals.extend([None] * (vararg_index - len(new_fr.locals) + 1))  # type: ignore[list-item]
                                new_fr.locals[vararg_index] = tuple(pos[nbind:])
                        # Keyword binding by name
                        if kw:
                            for i, pname in enumerate(params):
                                cur = new_fr.locals[i]
                                sentinel = getattr(callee, 'default_sentinel', None)
                                if sentinel is not None:
                                    is_missing = (cur is sentinel)  # type: ignore[comparison-overlap]
                                else:
                                    is_missing = (cur is None)
                                if is_missing and pname in kw:
                                    new_fr.locals[i] = kw.pop(pname)
                            if kw and kwvar_name is not None:
                                kw_index = len(params) + (1 if vararg_name is not None else 0)
                                if kw_index >= len(new_fr.locals):
                                    new_fr.locals.extend([None] * (kw_index - len(new_fr.locals) + 1))  # type: ignore[list-item]
                                new_fr.locals[kw_index] = dict(kw)
                        frames.append(new_fr)
                    elif isinstance(callee, Closure):
                        fn = callee.fn
                        new_fr = Frame(fn.chunk)
                        new_fr.fn = fn
                        params = fn.params or [f"p{i}" for i in range(fn.nparams)]
                        vararg_name = fn.vararg
                        kwvar_name = fn.kwvar
                        # Bind positional up to nparams
                        nbind = min(len(params), len(pos))
                        for i in range(nbind):
                            new_fr.locals[i] = pos[i]
                        # Seed remaining param locals with a sentinel when defaults exist
                        if getattr(fn, 'default_sentinel', None) is not None:
                            for i in range(nbind, len(params)):
                                new_fr.locals[i] = fn.default_sentinel  # type: ignore[attr-defined]
                        # Remaining positional -> vararg tuple if available
                        if len(pos) > nbind:
                            if vararg_name is not None:
                                vararg_index = len(params)
                                if vararg_index >= len(new_fr.locals):
                                    new_fr.locals.extend([None] * (vararg_index - len(new_fr.locals) + 1))  # type: ignore[list-item]
                                new_fr.locals[vararg_index] = tuple(pos[nbind:])
                        # Keyword binding by name
                        if kw:
                            for i, pname in enumerate(params):
                                cur = new_fr.locals[i]
                                sentinel = getattr(fn, 'default_sentinel', None)
                                if sentinel is not None:
                                    is_missing = (cur is sentinel)  # type: ignore[comparison-overlap]
                                else:
                                    is_missing = (cur is None)
                                if is_missing and pname in kw:
                                    new_fr.locals[i] = kw.pop(pname)
                            if kw and kwvar_name is not None:
                                kw_index = len(params) + (1 if vararg_name is not None else 0)
                                if kw_index >= len(new_fr.locals):
                                    new_fr.locals.extend([None] * (kw_index - len(new_fr.locals) + 1))  # type: ignore[list-item]
                                new_fr.locals[kw_index] = dict(kw)
                        # Attach upvalues after parameter locals
                        if fn.upvalue_names:
                            base = _upvalue_base(fn)
                            need = base + len(fn.upvalue_names)
                            if len(new_fr.locals) < need:
                                new_fr.locals.extend([None] * (need - len(new_fr.locals)))
                            for i, _ in enumerate(fn.upvalue_names):
                                new_fr.locals[base + i] = callee.upvalues[i]
                        frames.append(new_fr)
                    elif callable(callee):
                        try:
                            res = callee(*pos, **kw)
                        except Exception as e:
                            raise VMError(f"Callable raised: {e}") from e
                        stack.append(res)
                    else:
                        raise VMError("Attempted to call a non-function value")
                elif op is Op.CLOSURE:
                    nup = int(arg or 0)
                    # Pop upvalues in reverse eval order, then the function
                    ups = [pop() for _ in range(nup)][::-1]
                    fn = pop()
                    if not isinstance(fn, FunctionValue):
                        raise VMError("CLOSURE expects a FunctionValue on stack")
                    stack.append(Closure(fn, ups))
                elif op is Op.LOAD_UPVALUE:
                    # Compiler provides effective local slot index where upvalue lives
                    idx = int(arg or 0)
                    slot = fr.locals[idx]
                    if isinstance(slot, Cell):
                        stack.append(slot.value)
                    else:
                        stack.append(slot)
                elif op is Op.STORE_UPVALUE:
                    # Store into an upvalue slot (effective local index)
                    val = pop()
                    idx = int(arg or 0)
                    slot = fr.locals[idx]
                    if isinstance(slot, Cell):
                        slot.value = val
                    else:
                        # If not a cell, upgrade the slot to a cell to allow sharing
                        fr.locals[idx] = Cell(val)
                elif op is Op.CAPTURE_UPVALUE:
                    # Ensure the given local slot is a Cell; push the Cell reference
                    idx = int(arg or 0)
                    cur = fr.locals[idx]
                    if isinstance(cur, Cell):
                        cell = cur
                    else:
                        cell = Cell(cur)
                        fr.locals[idx] = cell
                    stack.append(cell)
                elif op is Op.RETURN:
                    ret = pop() if stack else None
                    frames.pop()
                    if not frames:
                        return ret
                    stack.append(ret)
                else:  # pragma: no cover - defensive
                    raise VMError(f"Unknown opcode: {op}")
        finally:
            if self.profile and self.profile_counts:
                total = sum(self.profile_counts.values())
                sorted_items = sorted(self.profile_counts.items(), key=lambda x: (-x[1], x[0]))
                if isinstance(self.profile_topn, int) and self.profile_topn > 0:
                    sorted_items = sorted_items[: self.profile_topn]
                # Build outputs
                # Optionally compute category groupings
                cat_data = None
                if getattr(self, 'profile_categories', False):
                    def _cat(opname: str) -> str:
                        # grouping by common semantics
                        arith = {"ADD","SUB","MUL","DIV","MOD","FLOORDIV","POW","NEG","NOT","CMP","IN","LEN","ISINSTANCE"}
                        control = {"JUMP","JUMP_IF_FALSE","RETURN","PUSH_TRY","POP_TRY","RAISE","RERAISE"}
                        calls = {"CALL","CALL_EX","CLOSURE"}
                        stackops = {"POP","DUP","SWAP","ROT3"}
                        collections = {"MAKE_LIST","MAKE_TUPLE","MAKE_DICT","MAKE_SET","LIST_APPEND","LIST_EXTEND","SET_ADD","DICT_SET","DICT_UPDATE","INDEX","SLICE","GET_ITER","FOR_ITER"}
                        data = {"CONST","LOAD","STORE","LOAD_GLOBAL","STORE_GLOBAL","LOAD_ATTR","STORE_ATTR","LOAD_UPVALUE","STORE_UPVALUE","CAPTURE_UPVALUE","LOAD_CURRENT_EXC"}
                        if opname in arith:
                            return "arith/logic"
                        if opname in control:
                            return "control"
                        if opname in calls:
                            return "call"
                        if opname in stackops:
                            return "stack"
                        if opname in collections:
                            return "collections"
                        if opname in data:
                            return "data"
                        return "other"
                    cats: dict[str, int] = {}
                    for name, cnt in self.profile_counts.items():
                        c = _cat(name)
                        cats[c] = cats.get(c, 0) + cnt
                    cat_data = sorted(cats.items(), key=lambda x: (-x[1], x[0]))

                if getattr(self, 'profile_json', False):
                    items = [
                        {
                            "op": name,
                            "count": cnt,
                            "pct": (100.0 * cnt / total) if total else 0.0,
                        }
                        for name, cnt in sorted_items
                    ]
                    payload = {"total": total, "ops": items}
                    if cat_data is not None:
                        payload["categories"] = [
                            {"category": k, "count": v, "pct": (100.0 * v / total) if total else 0.0}
                            for k, v in cat_data
                        ]
                    out_text = json.dumps(payload, ensure_ascii=False)
                else:
                    # Text summary
                    lines = [f"; VM profile: instruction counts (total={total})"]
                    for name, cnt in sorted_items:
                        pct = (100.0 * cnt / total) if total else 0.0
                        lines.append(f";  {name:12s} {cnt:8d}  {pct:5.1f}%")
                    if cat_data is not None:
                        lines.append("; by category:")
                        for k, v in cat_data:
                            pct = (100.0 * v / total) if total else 0.0
                            lines.append(f";  {k:12s} {v:8d}  {pct:5.1f}%")
                    out_text = "\n".join(lines)
                # Emit to stdout or file
                if self.profile_out:
                    try:
                        with open(self.profile_out, 'w', encoding='utf-8') as f:
                            f.write(out_text)
                            if not out_text.endswith("\n"):
                                f.write("\n")
                    except Exception:
                        # Fallback to stdout on any file I/O error
                        print(out_text)
                else:
                    print(out_text)

        return None
