from __future__ import annotations

from typing import Dict, List, Set

from .ast_nodes import (
    Block,
    Stmt,
    Expr,
    Return,
    Assign,
    ExprStmt,
    If,
    While,
    FuncDef,
    Call,
    Literal,
    Binary,
    Unary,
    Var,
    ListLiteral,
    ListComprehension,
    DictLiteral,
    DictComprehension,
    TupleLiteral,
    SetLiteral,
    SetComprehension,
    Index,
    SliceExpr,
    For,
    RaiseStmt,
    TryExcept,
    With,
)
from .ir import Chunk, Op, FunctionValue


class CompileError(RuntimeError):
    pass


class Compiler:
    def __init__(self, is_module: bool = True, parent_local_names: Set[str] | None = None) -> None:
        self.locals: Dict[str, int] = {}
        self.is_module = is_module
        # Names visible from the immediately enclosing function scope (for closures)
        self._parent_locals: Set[str] = parent_local_names or set()
        # Upvalue tracking for nested functions
        self._upvalue_names: List[str] = []
        self._upvalue_map: Dict[str, int] = {}
        self._upvalue_base: int = 0  # computed in for_function: nparams + var/kw slots
        # Positions of CAPTURE_UPVALUE instrs that reference this function's own upvalue slots
        # (as opposed to capturing a true local). We patch these on relocation.
        self._cap_up_fixups: List[int] = []
        # Each entry: { 'start': int, 'breaks': List[int] }
        self._loop_stack: List[dict] = []
        # internal counter for hidden temporaries (e.g., comprehension accumulators)
        self._tmp_counter: int = 0

    def _new_tmp(self, prefix: str = "__tmp") -> str:
        name = f"{prefix}_{self._tmp_counter}"
        self._tmp_counter += 1
        return name

    @classmethod
    def for_function(cls, params: list[str], body: Block, *, vararg: str | None = None, kwvar: str | None = None, defaults: dict[str, Expr] | None = None, parent_local_names: Set[str] | None = None) -> FunctionValue:
        """
    Build a FunctionValue for VM execution. If default expressions are provided for
    some parameters, prepend a tiny prologue that fills missing parameters (locals
    left as None by the caller) with those defaults at function entry.

    Note: This mirrors the interpreter's call-time evaluation model. Defaults are
    evaluated in the function's own environment.
        """
        comp = cls(is_module=False, parent_local_names=parent_local_names)
        # Seed locals for parameters in order 0..n-1
        for p in params:
            comp._local_index(p)
        if vararg is not None:
            comp._local_index(vararg)
        if kwvar is not None:
            comp._local_index(kwvar)
        # Upvalue base index accounts for params + vararg/kwvar slots
        comp._upvalue_base = len(params) + (1 if vararg is not None else 0) + (1 if kwvar is not None else 0)

    # If defaults were parsed on the FuncDef, synthesize a small prologue:
    #   if param is <sentinel>: param = <default_expr>
        from .ast_nodes import If as _If, Binary as _Bin, Literal as _Lit, Var as _Var, Assign as _Assign, Block as _Block
        prologue_stmts: List[Stmt] = []
        # Per-function sentinel to distinguish missing from explicit null
        sentinel_obj = object() if defaults else None
        if defaults:
            for pname, dexpr in defaults.items():
                if pname in params:
                    cond = _Bin(_Var(pname), '==', _Lit(sentinel_obj))
                    then_blk = _Block(statements=[_Assign(pname, dexpr)])
                    prologue_stmts.append(_If(cond, then_blk, elifs=[], else_branch=None))

        if prologue_stmts:
            combined = _Block(statements=prologue_stmts + list(body.statements))
            chunk = comp.compile_block(combined)
        else:
            chunk = comp.compile_block(body)

        # After compilation we now know the final count of locals.
        # Move upvalue slots to the end of the locals array to avoid collisions
        # with function locals introduced after parameters.
        initial_base = comp._upvalue_base
        final_base = len(comp.locals)
        if final_base != initial_base:
            delta = final_base - initial_base
            from .ir import Op as _Op
            for ins in chunk.code:
                if ins.arg is None:
                    continue
                # Relocate explicit upvalue accesses that target the original upvalue range
                if ins.op in (_Op.LOAD_UPVALUE, _Op.STORE_UPVALUE):
                    # Only shift those within the original upvalue window [base, base+nu)
                    if 0 <= int(ins.arg) - initial_base < len(comp._upvalue_names):
                        ins.arg = int(ins.arg) + delta
            # Patch only CAPTURE_UPVALUE instructions we know were aimed at our upvalue area
            for pos in comp._cap_up_fixups:
                ins = chunk.code[pos]
                if ins.arg is not None:
                    ins.arg = int(ins.arg) + delta
            comp._upvalue_base = final_base
        # Ensure chunk has space for the relocated upvalue area
        need_locals = comp._upvalue_base + len(comp._upvalue_names)
        if chunk.nlocals < need_locals:
            chunk.nlocals = need_locals

        fnv = FunctionValue(
            chunk=chunk,
            nparams=len(params),
            params=list(params),
            vararg=vararg,
            kwvar=kwvar,
            # Store the parameter names that have defaults for potential tooling;
            # actual evaluation happens in the chunk prologue emitted above.
            defaults={k: True for k in (defaults or {}).keys()} or None,
            upvalue_names=list(comp._upvalue_names) or None,
            upvalue_base=comp._upvalue_base,
        )
        # Install the same sentinel on the function value for VM to use at call time
        if defaults:
            fnv.default_sentinel = sentinel_obj
        return fnv

    def _local_index(self, name: str) -> int:
        if name in self.locals:
            return self.locals[name]
        idx = len(self.locals)
        self.locals[name] = idx
        return idx

    def compile_block(self, block: Block) -> Chunk:
        c = Chunk(constants=[], code=[], nlocals=0)

        # Track current source location for emitted IR (line, col). Column is 0 for now.
        cur_loc: tuple[int, int] | None = None

        def _set_loc_from(node: object) -> None:
            nonlocal cur_loc
            line = getattr(node, 'line', 0)
            if isinstance(line, int) and line > 0:
                cur_loc = (line, 0)
            else:
                cur_loc = None

        def E(op: Op, arg: int | None = None) -> None:
            c.emit(op, arg, loc=cur_loc)

        def emit_expr(node: Expr):
            # Prefer expression-level location when available
            _set_loc_from(node)
            if isinstance(node, Literal):
                E(Op.CONST, c.add_const(node.value))
                return
            # Attribute access lowered from Binary('attr', obj, Literal(name))
            if isinstance(node, Binary) and node.op == 'attr':
                emit_expr(node.left)
                from .ast_nodes import Literal as _Lit
                if not isinstance(node.right, _Lit) or not isinstance(node.right.value, str):
                    raise CompileError("Invalid attribute name")
                name_idx = c.add_const(node.right.value)
                E(Op.LOAD_ATTR, name_idx)
                return
            if isinstance(node, ListLiteral):
                for el in node.elements:
                    emit_expr(el)
                E(Op.MAKE_LIST, len(node.elements))
                return
            # List comprehension
            from .ast_nodes import ListComprehension as _LC, CompClause as _Clause
            if isinstance(node, _LC):
                # Strategy: use a hidden local accumulator list; build nested loops with GET_ITER/FOR_ITER
                acc_name = self._new_tmp("__lc_acc")
                acc_idx = self._local_index(acc_name)
                # acc = []
                E(Op.MAKE_LIST, 0)
                E(Op.STORE, acc_idx)
                # Build clauses list: primary + extras
                clauses: List[tuple[str, Expr, Expr | None]] = [(node.var, node.iterable, node.condition)]
                for cl in node.extra_clauses:
                    clauses.append((cl.var, cl.iterable, cl.condition))
                # Recursive/nested loop emission
                loop_stack: List[tuple[int, int]] = []  # (loop_start, jend_pos)
                for (vname, iterable, cond) in clauses:
                    emit_expr(iterable)
                    E(Op.GET_ITER)
                    loop_start = len(c.code)
                    jend_pos = len(c.code)
                    E(Op.FOR_ITER, 0)
                    # Bind var for this level
                    if self.is_module:
                        name_idx = c.add_const(vname)
                        E(Op.STORE_GLOBAL, name_idx)
                    else:
                        vidx = self._local_index(vname)
                        E(Op.STORE, vidx)
                    # Optional condition: if not cond -> continue
                    if cond is not None:
                        emit_expr(cond)
                        # if false, jump to end of this loop body (which is the jump to top below)
                        jskip = len(c.code)
                        E(Op.JUMP_IF_FALSE, 0)
                        # We'll patch jskip to the position just before jumping back to loop_start
                        loop_stack.append((loop_start, jend_pos))
                        loop_stack.append((jskip, -1))  # mark pending skip patch
                    else:
                        loop_stack.append((loop_start, jend_pos))

                # Innermost: evaluate expr and append to acc
                emit_expr(node.expr)
                E(Op.LOAD, acc_idx)
                E(Op.SWAP)        # [value, acc]
                E(Op.LIST_APPEND) # pushes acc
                E(Op.POP)         # discard acc to keep iterators at top
                # Unwind loops: jump back to start and patch FOR_ITER exits and cond skips
                for i in range(len(clauses)):
                    # jump back to start of current loop (last pushed)
                    loop_start, jend_pos = loop_stack.pop()
                    if jend_pos == -1:
                        # We popped a pending cond skip marker; fetch the real pair now
                        # Patch the conditional skip to jump to after the body jump emitted below
                        jskip_pos = loop_start  # temporarily store
                        # Actually, loop_start here is the recorded jskip position from above
                        jskip_pos = loop_start
                        # Emit the back-jump first
                        E(Op.JUMP, loop_stack[-1][0] if loop_stack else 0)
                        after_body = len(c.code)
                        c.code[jskip_pos].arg = after_body
                        # Now patch the FOR_ITER target for this level (retrieve its pair)
                        loop_start, jend_pos = loop_stack.pop()
                        c.code[jend_pos].arg = after_body
                    else:
                        # No cond at this level; emit back-jump and patch end
                        E(Op.JUMP, loop_start)
                        end = len(c.code)
                        c.code[jend_pos].arg = end
                # Finally, load accumulator as the result of the expression
                E(Op.LOAD, acc_idx)
                return
            if isinstance(node, TupleLiteral):
                for el in node.elements:
                    emit_expr(el)
                c.emit(Op.MAKE_TUPLE, len(node.elements))
                return
            if isinstance(node, DictLiteral):
                # push key, value pairs in order
                for k, v in node.entries:
                    emit_expr(k)
                    emit_expr(v)
                c.emit(Op.MAKE_DICT, len(node.entries))
                return
            # Dict comprehension
            from .ast_nodes import DictComprehension as _DC
            if isinstance(node, _DC):
                acc_name = self._new_tmp("__dc_acc")
                acc_idx = self._local_index(acc_name)
                c.emit(Op.MAKE_DICT, 0)
                c.emit(Op.STORE, acc_idx)
                clauses: List[tuple[str, Expr, Expr | None]] = [(node.var, node.iterable, node.condition)]
                for cl in node.extra_clauses:
                    clauses.append((cl.var, cl.iterable, cl.condition))
                loop_starts: List[int] = []
                jend_positions: List[int] = []
                jskip_positions: List[int] = []
                for (vname, iterable, cond) in clauses:
                    emit_expr(iterable)
                    c.emit(Op.GET_ITER)
                    loop_start = len(c.code)
                    jend = len(c.code)
                    c.emit(Op.FOR_ITER, 0)
                    if self.is_module:
                        name_idx = c.add_const(vname)
                        c.emit(Op.STORE_GLOBAL, name_idx)
                    else:
                        vidx = self._local_index(vname)
                        c.emit(Op.STORE, vidx)
                    if cond is not None:
                        emit_expr(cond)
                        jskip = len(c.code)
                        c.emit(Op.JUMP_IF_FALSE, 0)
                        jskip_positions.append(jskip)
                    else:
                        jskip_positions.append(-1)
                    loop_starts.append(loop_start)
                    jend_positions.append(jend)
                # innermost body: evaluate key and value then dict set
                emit_expr(node.key)
                emit_expr(node.value)
                c.emit(Op.LOAD, acc_idx)  # stack: [..., key, value, dict]
                # Reorder to [value, key, dict]: SWAP top2 -> [key, dict, value]
                c.emit(Op.SWAP)
                # ROT3 twice: [dict, value, key] then [value, key, dict]
                c.emit(Op.ROT3)
                c.emit(Op.ROT3)
                c.emit(Op.DICT_SET)
                c.emit(Op.POP)  # drop dict to keep iterators on top
                # close loops inner->outer
                for idx in range(len(clauses)-1, -1, -1):
                    c.emit(Op.JUMP, loop_starts[idx])
                    after = len(c.code)
                    c.code[jend_positions[idx]].arg = after
                    if jskip_positions[idx] != -1:
                        c.code[jskip_positions[idx]].arg = after
                # result
                c.emit(Op.LOAD, acc_idx)
                return
            from .ast_nodes import SetLiteral as _SetLit
            if isinstance(node, _SetLit):
                for el in node.elements:
                    emit_expr(el)
                c.emit(Op.MAKE_SET, len(node.elements))
                return
            # Set comprehension
            from .ast_nodes import SetComprehension as _SC
            if isinstance(node, _SC):
                acc_name = self._new_tmp("__sc_acc")
                acc_idx = self._local_index(acc_name)
                c.emit(Op.MAKE_SET, 0)
                c.emit(Op.STORE, acc_idx)
                clauses: List[tuple[str, Expr, Expr | None]] = [(node.var, node.iterable, node.condition)]
                for cl in node.extra_clauses:
                    clauses.append((cl.var, cl.iterable, cl.condition))
                loop_starts: List[int] = []
                jend_positions: List[int] = []
                jskip_positions: List[int] = []
                for (vname, iterable, cond) in clauses:
                    emit_expr(iterable)
                    c.emit(Op.GET_ITER)
                    loop_start = len(c.code)
                    jend = len(c.code)
                    c.emit(Op.FOR_ITER, 0)
                    if self.is_module:
                        name_idx = c.add_const(vname)
                        c.emit(Op.STORE_GLOBAL, name_idx)
                    else:
                        vidx = self._local_index(vname)
                        c.emit(Op.STORE, vidx)
                    if cond is not None:
                        emit_expr(cond)
                        jskip = len(c.code)
                        c.emit(Op.JUMP_IF_FALSE, 0)
                        jskip_positions.append(jskip)
                    else:
                        jskip_positions.append(-1)
                    loop_starts.append(loop_start)
                    jend_positions.append(jend)
                # innermost body: evaluate expr then add to set
                emit_expr(node.expr)
                c.emit(Op.LOAD, acc_idx)
                c.emit(Op.SWAP)
                c.emit(Op.SET_ADD)
                c.emit(Op.POP)
                # close loops
                for idx in range(len(clauses)-1, -1, -1):
                    c.emit(Op.JUMP, loop_starts[idx])
                    after = len(c.code)
                    c.code[jend_positions[idx]].arg = after
                    if jskip_positions[idx] != -1:
                        c.code[jskip_positions[idx]].arg = after
                c.emit(Op.LOAD, acc_idx)
                return
            if isinstance(node, Call):
                # Extended calling convention:
                # Stack shape to CALL_EX: [..., callee, pos_list, kw_dict]
                # Build pos_list honoring arg_order with support for *args
                emit_expr(node.callee)
                # Build positional list
                # Start with empty list
                c.emit(Op.MAKE_LIST, 0)
                for kind, idx in node.arg_order:
                    if kind == 'pos':
                        emit_expr(node.args[idx])
                        # append
                        c.emit(Op.LIST_APPEND)
                    elif kind == 'star':
                        # extend with iterable
                        emit_expr(node.star_args[idx])
                        c.emit(Op.LIST_EXTEND)
                    elif kind == 'kw':
                        # skip here; handled in kw dict assembly
                        continue
                    elif kind == 'kwstar':
                        # skip here; handled in kw dict assembly
                        continue
                # Build keyword dict
                c.emit(Op.MAKE_DICT, 0)
                # First explicit keyword args in order, then **kw mapping updates
                for kind, idx in node.arg_order:
                    if kind == 'kw':
                        key_name = node.kw_args[idx][0]
                        key_idx = c.add_const(key_name)
                        c.emit(Op.CONST, key_idx)
                        emit_expr(node.kw_args[idx][1])
                        c.emit(Op.DICT_SET)
                    elif kind == 'kwstar':
                        emit_expr(node.kw_star_args[idx])
                        c.emit(Op.DICT_UPDATE)
                # Now perform extended call
                c.emit(Op.CALL_EX, 0)
                return
            if isinstance(node, Binary) and node.op in ('+', '-', '*', '/', '%', '//', '**'):
                emit_expr(node.left)
                emit_expr(node.right)
                c.emit({
                    '+': Op.ADD,
                    '-': Op.SUB,
                    '*': Op.MUL,
                    '/': Op.DIV,
                    '%': Op.MOD,
                    '//': Op.FLOORDIV,
                    '**': Op.POW,
                }[node.op])
                return
            if isinstance(node, Binary) and node.op in ('<', '<=', '>', '>=', '==', '!='):
                emit_expr(node.left)
                emit_expr(node.right)
                cmp_map = {'<': 0, '<=': 1, '>': 2, '>=': 3, '==': 4, '!=': 5}
                c.emit(Op.CMP, cmp_map[node.op])
                return
            if isinstance(node, Binary) and node.op == 'in':
                emit_expr(node.left)
                emit_expr(node.right)
                c.emit(Op.IN)
                return
            # Short-circuit boolean ops
            if isinstance(node, Binary) and node.op == 'and':
                # Evaluate left; if falsy -> result is left; if truthy -> result is right
                emit_expr(node.left)
                c.emit(Op.DUP)
                jfalse = len(c.code)
                c.emit(Op.JUMP_IF_FALSE, 0)
                # truthy path: drop left and evaluate right
                c.emit(Op.POP)
                emit_expr(node.right)
                end = len(c.code)
                c.code[jfalse].arg = end
                return
            if isinstance(node, Binary) and node.op == 'or':
                # Evaluate left; if truthy -> result is left; if falsy -> result is right
                emit_expr(node.left)
                c.emit(Op.DUP)
                jfalse = len(c.code)
                c.emit(Op.JUMP_IF_FALSE, 0)
                # truthy path: keep left copy and jump to end
                jend = len(c.code)
                c.emit(Op.JUMP, 0)
                # falsy path: drop remaining left and compute right
                false_path = len(c.code)
                c.code[jfalse].arg = false_path
                c.emit(Op.POP)
                emit_expr(node.right)
                end = len(c.code)
                c.code[jend].arg = end
                return
            # Variable lookup
            if isinstance(node, Var):
                if self.is_module:
                    name_idx = c.add_const(node.name)
                    c.emit(Op.LOAD_GLOBAL, name_idx)
                else:
                    idx = self.locals.get(node.name)
                    if idx is not None:
                        c.emit(Op.LOAD, idx)
                    else:
                        # If it's a parent local, access via upvalue slot (base + up_index)
                        if node.name in self._parent_locals:
                            up_idx = self._upvalue_map.get(node.name)
                            if up_idx is None:
                                up_idx = len(self._upvalue_names)
                                self._upvalue_names.append(node.name)
                                self._upvalue_map[node.name] = up_idx
                            # Use explicit upvalue load (arg stores the effective slot index)
                            c.emit(Op.LOAD_UPVALUE, self._upvalue_base + up_idx)
                        else:
                            # Fallback to global
                            name_idx = c.add_const(node.name)
                            c.emit(Op.LOAD_GLOBAL, name_idx)
                return
            if isinstance(node, Index):
                emit_expr(node.sequence)
                emit_expr(node.index)
                c.emit(Op.INDEX)
                return
            if isinstance(node, SliceExpr):
                # Order: push sequence, then optional start, end, step as present, then emit op with mask
                mask = 0
                emit_expr(node.sequence)
                if node.start is not None:
                    emit_expr(node.start)
                    mask |= 1
                if node.end is not None:
                    emit_expr(node.end)
                    mask |= 2
                if node.step is not None:
                    emit_expr(node.step)
                    mask |= 4
                c.emit(Op.SLICE, mask)
                return
            if isinstance(node, Unary):
                if node.op == '-':
                    emit_expr(node.right)
                    c.emit(Op.NEG)
                    return
                if node.op == 'not':
                    emit_expr(node.right)
                    # If this is a 'not in' already represented as Unary('not', Binary('in'))
                    # emit NOT around its result as usual.
                    c.emit(Op.NOT)
                    return
                if node.op == '~':
                    emit_expr(node.right)
                    c.emit(Op.NOT_BITWISE)
                    return
                raise CompileError(f"Unsupported unary op: {node.op}")
            # Bitwise binary ops
            if isinstance(node, Binary) and node.op in ('&', '^', '|', '<<', '>>'):
                emit_expr(node.left)
                emit_expr(node.right)
                op_map = {'&': Op.AND, '|': Op.OR, '^': Op.XOR, '<<': Op.SHL, '>>': Op.SHR}
                c.emit(op_map[node.op])
                return
            raise CompileError(f"Unsupported expression node: {type(node).__name__}")

        def emit_stmt(stmt: Stmt):
            # Tag statements with their own source location before emitting
            _set_loc_from(stmt)
            if isinstance(stmt, Return):
                if stmt.value is not None:
                    emit_expr(stmt.value)
                # Ensure the RETURN itself carries the statement's location
                _set_loc_from(stmt)
                E(Op.RETURN)
                return
            if isinstance(stmt, Assign):
                emit_expr(stmt.value)
                if self.is_module:
                    name_idx = c.add_const(stmt.name)
                    # Statement-level location on the store
                    _set_loc_from(stmt)
                    E(Op.STORE_GLOBAL, name_idx)
                else:
                    # If assigning to a name from the parent scope, write to upvalue slot
                    if stmt.name in self._parent_locals and stmt.name not in self.locals:
                        # Ensure this name is tracked as an upvalue
                        up_idx = self._upvalue_map.get(stmt.name)
                        if up_idx is None:
                            up_idx = len(self._upvalue_names)
                            self._upvalue_names.append(stmt.name)
                            self._upvalue_map[stmt.name] = up_idx
                        # Write into the effective upvalue slot
                        _set_loc_from(stmt)
                        E(Op.STORE_UPVALUE, self._upvalue_base + up_idx)
                    else:
                        idx = self._local_index(stmt.name)
                        _set_loc_from(stmt)
                        E(Op.STORE, idx)
                return
            # Attribute assignment
            from .ast_nodes import AttrAssign as _AttrAssign
            if isinstance(stmt, _AttrAssign):
                # Evaluate object then value, then STORE_ATTR name
                emit_expr(stmt.obj)
                emit_expr(stmt.value)
                name_idx = c.add_const(stmt.attr)
                _set_loc_from(stmt)
                E(Op.STORE_ATTR, name_idx)
                return
            if isinstance(stmt, ExprStmt):
                emit_expr(stmt.expr)
                _set_loc_from(stmt)
                E(Op.POP)
                return
            if isinstance(stmt, RaiseStmt):
                if stmt.expr is not None:
                    emit_expr(stmt.expr)
                    _set_loc_from(stmt)
                    E(Op.RAISE)
                else:
                    # re-raise current
                    _set_loc_from(stmt)
                    E(Op.RERAISE)
                return
            if isinstance(stmt, FuncDef):
                # Attach signature metadata and build function chunk with closure context
                defaults: dict[str, Expr] | None = getattr(stmt, "_default_exprs", None)
                # Child compiler sees current function's locals as potential parent locals
                # Include our own locals and any upvalues we already capture (transitive capture)
                # Make nested function see our locals, any upvalues we already capture,
                # and also names visible from our own parent (to allow transitive capture
                # even if we don't reference the name ourselves).
                child_parent_names: Set[str] = set(self.locals.keys()) | set(self._upvalue_names) | set(self._parent_locals)
                fn_val = Compiler.for_function(stmt.params, stmt.body, vararg=stmt.vararg, kwvar=stmt.kwvar, defaults=defaults, parent_local_names=child_parent_names)
                # Preserve source name for observability (disasm/trace metadata)
                try:
                    fn_val.name = stmt.name  # type: ignore[attr-defined]
                except Exception:
                    pass
                const_idx = c.add_const(fn_val)
                c.emit(Op.CONST, const_idx)
                # If nested (not module), capture upvalues and wrap in closure
                if not self.is_module and fn_val.upvalue_names:
                    # For each upvalue name, capture a shared cell if local or parent-upvalue; else capture global value
                    for name in fn_val.upvalue_names:
                        lidx = self.locals.get(name)
                        if lidx is not None:
                            # Convert local to cell and push cell
                            c.emit(Op.CAPTURE_UPVALUE, lidx)
                        else:
                            upi = self._upvalue_map.get(name)
                            if upi is not None:
                                # Ensure our own upvalue slot is a cell and push it
                                c.emit(Op.CAPTURE_UPVALUE, self._upvalue_base + upi)
                                # Record for relocation since this targets our upvalue area
                                self._cap_up_fixups.append(len(c.code) - 1)
                            else:
                                # If this name is visible from our parent, promote it to our upvalues for transitive capture
                                if name in self._parent_locals:
                                    upi = len(self._upvalue_names)
                                    self._upvalue_names.append(name)
                                    self._upvalue_map[name] = upi
                                    c.emit(Op.CAPTURE_UPVALUE, self._upvalue_base + upi)
                                    # Record for relocation since this targets our upvalue area
                                    self._cap_up_fixups.append(len(c.code) - 1)
                                else:
                                    # Fallback to capturing the current global value by value
                                    nidx = c.add_const(name)
                                    c.emit(Op.LOAD_GLOBAL, nidx)
                    c.emit(Op.CLOSURE, len(fn_val.upvalue_names))
                if self.is_module:
                    name_idx = c.add_const(stmt.name)
                    _set_loc_from(stmt)
                    E(Op.STORE_GLOBAL, name_idx)
                else:
                    idx = self._local_index(stmt.name)
                    _set_loc_from(stmt)
                    E(Op.STORE, idx)
                return
            if isinstance(stmt, If):
                # Initial condition and then-branch
                emit_expr(stmt.cond)
                pending_if_false_positions: List[int] = []
                jump_to_end_positions: List[int] = []
                jpos = len(c.code)
                c.emit(Op.JUMP_IF_FALSE, 0)  # to first elif or else
                for s in stmt.then_branch.statements:
                    emit_stmt(s)
                # after then, jump to end
                jump_to_end_positions.append(len(c.code))
                c.emit(Op.JUMP, 0)
                # mark start of next test (elif or else)
                next_test_start = len(c.code)
                # patch the initial if-false to here for next test
                c.code[jpos].arg = next_test_start
                # compile elif chain
                for (ec, eb) in (stmt.elifs or []):
                    emit_expr(ec)
                    jpos_elif = len(c.code)
                    c.emit(Op.JUMP_IF_FALSE, 0)
                    for s in eb.statements:
                        emit_stmt(s)
                    jump_to_end_positions.append(len(c.code))
                    c.emit(Op.JUMP, 0)
                    # next test position after this elif block
                    nt = len(c.code)
                    c.code[jpos_elif].arg = nt
                    next_test_start = nt
                # else or fall-through
                else_start = next_test_start
                if stmt.else_branch:
                    for s in stmt.else_branch.statements:
                        emit_stmt(s)
                # patch all jumps-to-end to current end
                end_pos = len(c.code)
                for pos in jump_to_end_positions:
                    c.code[pos].arg = end_pos
                return
            if isinstance(stmt, While):
                loop_start = len(c.code)
                emit_expr(stmt.cond)
                jmp_out_pos = len(c.code)
                c.emit(Op.JUMP_IF_FALSE, 0)
                # push loop context for break/continue
                self._loop_stack.append({'start': loop_start, 'breaks': []})
                for s in stmt.body.statements:
                    emit_stmt(s)
                # continue jumps back to loop_start which holds the condition
                c.emit(Op.JUMP, loop_start)
                out_pos = len(c.code)
                c.code[jmp_out_pos].arg = out_pos
                # patch breaks to out_pos
                ctx = self._loop_stack.pop()
                for bpos in ctx['breaks']:
                    c.code[bpos].arg = out_pos
                return
            if isinstance(stmt, TryExcept):
                # try:
                #   body
                # except type as var:
                #   handler
                # else:
                #   else_block
                # finally:
                #   finally_block
                # Strategy: emit PUSH_TRY handler_jmp before try body
                # We generate a single generic handler entry that jumps into the first except match chain
                handler_start_placeholder = len(c.code)
                c.emit(Op.PUSH_TRY, 0)
                # try body
                for s in stmt.try_block.statements:
                    emit_stmt(s)
                # On normal completion, pop try and jump past handlers
                c.emit(Op.POP_TRY)
                after_try_jmp_pos = len(c.code)
                c.emit(Op.JUMP, 0)
                # Handlers start here
                handler_start = len(c.code)
                # Patch PUSH_TRY to this point
                c.code[handler_start_placeholder].arg = handler_start
                end_of_handlers_jumps: List[int] = []
                for (tname, vname, block) in (stmt.handlers or []):
                    jskip = None
                    # If a type name is provided, perform isinstance(current_exc, type)
                    if tname:
                        # Load type by global name
                        t_idx = c.add_const(tname)
                        c.emit(Op.LOAD_GLOBAL, t_idx)
                        # Load current exception object and check
                        c.emit(Op.LOAD_CURRENT_EXC)
                        c.emit(Op.ISINSTANCE)
                        jskip = len(c.code)
                        c.emit(Op.JUMP_IF_FALSE, 0)
                        # fallthrough executes handler
                    # Bind 'as var' if present: store current exception
                    if vname:
                        c.emit(Op.LOAD_CURRENT_EXC)
                        if self.is_module:
                            name_idx = c.add_const(vname)
                            c.emit(Op.STORE_GLOBAL, name_idx)
                        else:
                            vidx = self._local_index(vname)
                            c.emit(Op.STORE, vidx)
                    for s in block.statements:
                        emit_stmt(s)
                    end_of_handlers_jumps.append(len(c.code))
                    c.emit(Op.JUMP, 0)
                    if jskip is not None:
                        # patch skip to next handler start
                        c.code[jskip].arg = len(c.code)
                # Else block
                if stmt.else_block:
                    for s in stmt.else_block.statements:
                        emit_stmt(s)
                # Finally block
                finally_start = len(c.code)
                # Patch all jumps to finally start
                for pos in end_of_handlers_jumps:
                    c.code[pos].arg = finally_start
                # After try normal path also jumps to finally
                c.code[after_try_jmp_pos].arg = finally_start
                if stmt.finally_block:
                    for s in stmt.finally_block.statements:
                        emit_stmt(s)
                return
            if isinstance(stmt, With):
                # with expr as var: body
                # Protocol: mgr = expr; val = mgr.__enter__(); try: body except: if not mgr.__exit__(exc_type, exc, tb): raise; finally: mgr.__exit__(None, None, None)
                # Evaluate context expr (manager)
                emit_expr(stmt.expr)               # stack: [mgr]
                c.emit(Op.DUP)                     # stack: [mgr, mgr]
                # Call __enter__ on top mgr copy
                name_idx = c.add_const('__enter__')
                c.emit(Op.LOAD_ATTR, name_idx)     # stack: [mgr, enter]
                c.emit(Op.CALL, 0)                 # stack: [mgr, val]
                if stmt.var:
                    if self.is_module:
                        name_idx = c.add_const(stmt.var)
                        c.emit(Op.STORE_GLOBAL, name_idx)
                    else:
                        idx = self._local_index(stmt.var)
                        c.emit(Op.STORE, idx)
                else:
                    c.emit(Op.POP)
                # try body with finally that calls duplicated value as exit (best-effort placeholder)
                handler_start_placeholder = len(c.code)
                c.emit(Op.PUSH_TRY, 0)
                for s in stmt.body.statements:
                    emit_stmt(s)
                c.emit(Op.POP_TRY)
                after_try_j = len(c.code)
                c.emit(Op.JUMP, 0)                 # jump past handler to finally
                # Exception handler start
                handler_start = len(c.code)
                c.code[handler_start_placeholder].arg = handler_start
                # On exception, call mgr.__exit__(exc_type, exc, tb) and suppress if True, else re-raise
                # Stack currently has [mgr]; duplicate to call exit
                c.emit(Op.DUP)                     # [mgr, mgr]
                exit_idx = c.add_const('__exit__')
                c.emit(Op.LOAD_ATTR, exit_idx)     # [mgr, exit]
                # Push (exc_type, exc, tb) via current exception for middle; leave type/tb as None for now
                none_idx = c.add_const(None)
                c.emit(Op.CONST, none_idx)         # exc_type (placeholder)
                c.emit(Op.LOAD_CURRENT_EXC)        # exc object
                c.emit(Op.CONST, none_idx)         # tb (placeholder)
                c.emit(Op.CALL, 3)                 # returns bool
                # If False, re-raise; else continue
                j_if_false = len(c.code)
                c.emit(Op.JUMP_IF_FALSE, 0)
                # True path: fall through to finally
                j_reraise_target = len(c.code)
                c.code[j_if_false].arg = j_reraise_target
                # Reraise
                c.emit(Op.RERAISE)
                # Finally: always call mgr.__exit__(None, None, None) on normal path
                end_finally = len(c.code)
                c.code[after_try_j].arg = end_finally
                c.emit(Op.DUP)                     # [mgr, mgr]
                c.emit(Op.LOAD_ATTR, exit_idx)
                c.emit(Op.CONST, none_idx)
                c.emit(Op.CONST, none_idx)
                c.emit(Op.CONST, none_idx)
                c.emit(Op.CALL, 3)
                c.emit(Op.POP)
                return
            if isinstance(stmt, For):
                # for var in iterable: body
                # Compile: eval(iterable), GET_ITER, loop_start: FOR_ITER end, STORE var, body..., JUMP loop_start, end:
                emit_expr(stmt.iterable)
                E(Op.GET_ITER)
                loop_start = len(c.code)
                jend_pos = len(c.code)
                E(Op.FOR_ITER, 0)
                # On successful iteration, top of stack is next item
                if self.is_module:
                    name_idx = c.add_const(stmt.var)
                    _set_loc_from(stmt)
                    E(Op.STORE_GLOBAL, name_idx)
                else:
                    idx = self._local_index(stmt.var)
                    _set_loc_from(stmt)
                    E(Op.STORE, idx)
                for s in stmt.body.statements:
                    emit_stmt(s)
                E(Op.JUMP, loop_start)
                end = len(c.code)
                c.code[jend_pos].arg = end
                return
            # Short-circuit boolean ops in expression statements are handled in emit_expr via Binary nodes
            # Loop control
            from .ast_nodes import Break, Continue
            if isinstance(stmt, Break):
                if not self._loop_stack:
                    raise CompileError("'break' used outside of a loop")
                # placeholder JUMP to be patched to loop out
                pos = len(c.code)
                E(Op.JUMP, 0)
                self._loop_stack[-1]['breaks'].append(pos)
                return
            if isinstance(stmt, Continue):
                if not self._loop_stack:
                    raise CompileError("'continue' used outside of a loop")
                E(Op.JUMP, self._loop_stack[-1]['start'])
                return
            raise CompileError(f"Unsupported statement node: {type(stmt).__name__}")

        for s in block.statements:
            emit_stmt(s)
        # Ensure a terminal return if not present: return None
        # If the last instruction isn't RETURN, return top of stack if any else None
        if not c.code or c.code[-1].op is not Op.RETURN:
            c.emit(Op.RETURN)

        # Allocate locals including space for extended upvalue slots, if any
        needed_locals = len(self.locals)
        up_needed = self._upvalue_base + len(self._upvalue_names)
        if up_needed > needed_locals:
            needed_locals = up_needed
        c.nlocals = needed_locals
        return c


def compile_to_chunk(block: Block) -> Chunk:
    return Compiler(is_module=True).compile_block(block)
