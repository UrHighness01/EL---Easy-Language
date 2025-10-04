from __future__ import annotations

from typing import List, Any

from .ir import Chunk, Instr, Op


def peephole(chunk: Chunk) -> None:
    """In-place, conservative peephole optimizations on Chunk.code.

    - Thread unconditional JUMPs: if a JUMP targets another JUMP, rewrite to the final target.
    - Remove JUMPs that target the next instruction (no-op).
        - Constant fold small, adjacent CONST pairs for simple arithmetic and logical ops.
            Also fold unary NOT/NEG on a CONST when safe.
    """
    code: List[Instr] = chunk.code

    # Helper: resolve chain of unconditional JUMPs
    def resolve_target(ip: int) -> int:
        seen = set()
        while 0 <= ip < len(code) and ip not in seen:
            seen.add(ip)
            ins = code[ip]
            if ins.op is Op.JUMP and ins.arg is not None:
                ip = int(ins.arg)
                continue
            break
        return ip

    # First pass: thread unconditional jumps for all instructions that jump
    for i, ins in enumerate(code):
        if ins.op in (Op.JUMP, Op.JUMP_IF_FALSE, Op.FOR_ITER, Op.PUSH_TRY) and ins.arg is not None:
            target = int(ins.arg)
            new_t = resolve_target(target)
            if new_t != target:
                ins.arg = new_t

    # Second pass: remove any unconditional JUMP to the next instruction
    i = 0
    while i < len(code):
        ins = code[i]
        if ins.op is Op.JUMP and ins.arg is not None and int(ins.arg) == i + 1:
            # Remove no-op JUMP
            del code[i]
            continue
        # Transform conditional jump to next into a simple POP
        if ins.op is Op.JUMP_IF_FALSE and ins.arg is not None:
            tgt = int(ins.arg)
            # Case 1: jump target is exactly the next instruction => POP cond
            if tgt == i + 1:
                code[i] = Instr(Op.POP)
                i += 1
                continue
            # Case 2: jump target is the instruction after next and next is RETURN => POP cond
            # Pattern for: if cond: return ...  encoded as  JUMP_IF_FALSE end; RETURN; (end: ...)
            if tgt == i + 2 and (i + 1) < len(code) and code[i + 1].op is Op.RETURN:
                code[i] = Instr(Op.POP)
                i += 1
                continue
        i += 1

    # Fourth pass: generalized pure-push followed by POP pruning, repeated
    # This catches chains like LOAD a; LOAD b; POP; POP and collapses both pairs,
    # even when the first pair only becomes adjacent after removing the second.
    def _is_pure_push(instr: Instr) -> bool:
        return instr.op in (Op.CONST, Op.LOAD, Op.LOAD_UPVALUE)

    changed = True
    while changed:
        changed = False
        i = 0
        while i + 1 < len(code):
            if _is_pure_push(code[i]) and code[i + 1].op is Op.POP:
                del code[i:i + 2]
                changed = True
                if i > 0:
                    i -= 1
                continue
            i += 1

    # Third pass: conservative constant folding
    def _safe_fold_binary(a: Any, b: Any, op: Op) -> tuple[bool, Any]:
        try:
            # size guard for sequences/strings to avoid code bloat
            def _is_small(x: Any) -> bool:
                if isinstance(x, (str, list, tuple, dict, set)):
                    try:
                        return len(x) <= 64  # conservative cap
                    except Exception:
                        return False
                return True
            if not (_is_small(a) and _is_small(b)):
                return (False, None)
            if op is Op.ADD:
                return (True, a + b)
            if op is Op.SUB:
                return (True, a - b)
            if op is Op.MUL:
                return (True, a * b)
            if op is Op.DIV:
                # Avoid folding divisions that may raise or produce floats from ints
                res = a / b
                return (True, res)
            if op is Op.MOD:
                return (True, a % b)
            if op is Op.FLOORDIV:
                return (True, a // b)
            if op is Op.POW:
                return (True, a ** b)
            if op is Op.CMP and isinstance(b, int) and b in {0,1,2,3,4,5}:
                # Not folding comparisons here, too many semantics; skip
                return (False, None)
        except Exception:
            return (False, None)
        return (False, None)

    def _safe_fold_unary(a: Any, op: Op) -> tuple[bool, Any]:
        try:
            if op is Op.NOT:
                return (True, (not a))
            if op is Op.NEG:
                return (True, (-a))
        except Exception:
            return (False, None)
        return (False, None)

    i = 0
    while i < len(code):
        ins = code[i]
        # CONST<T/F>; JUMP_IF_FALSE tgt ->
        #   - remove both if True (push/pop no-op)
        #   - replace with JUMP tgt if False (and drop CONST)
        if ins.op is Op.CONST and i + 1 < len(code) and code[i + 1].op is Op.JUMP_IF_FALSE:
            cidx = int(ins.arg) if ins.arg is not None else None
            if cidx is not None and 0 <= cidx < len(chunk.constants):
                val = chunk.constants[cidx]
                tgt = int(code[i + 1].arg or 0)
                if bool(val):
                    del code[i:i + 2]
                    continue
                else:
                    code[i:i + 2] = [Instr(Op.JUMP, tgt)]
                    continue
        # CONST; POP -> eliminate both (CONST has no side effects)
        if ins.op is Op.CONST and i + 1 < len(code) and code[i + 1].op is Op.POP:
            del code[i:i + 2]
            continue
        # LOAD; POP and LOAD_UPVALUE; POP -> eliminate both (pure loads)
        if ins.op in (Op.LOAD, Op.LOAD_UPVALUE) and i + 1 < len(code) and code[i + 1].op is Op.POP:
            del code[i:i + 2]
            continue
        # Stack-shuffle cleanups
        # DUP; POP -> remove both
        if ins.op is Op.DUP and i + 1 < len(code) and code[i + 1].op is Op.POP:
            del code[i:i + 2]
            continue
        # SWAP; SWAP -> remove both
        if ins.op is Op.SWAP and i + 1 < len(code) and code[i + 1].op is Op.SWAP:
            del code[i:i + 2]
            continue
        # ROT3; ROT3; ROT3 -> identity, remove all three
        if ins.op is Op.ROT3 and i + 2 < len(code) and code[i + 1].op is Op.ROT3 and code[i + 2].op is Op.ROT3:
            del code[i:i + 3]
            continue
        # Unary fold: CONST x; NOT/NEG -> CONST y
        if ins.op is Op.CONST and i + 1 < len(code):
            nxt = code[i + 1]
            if nxt.op in (Op.NOT, Op.NEG):
                const_idx = int(ins.arg) if ins.arg is not None else None
                if const_idx is not None and 0 <= const_idx < len(chunk.constants):
                    val = chunk.constants[const_idx]
                    ok, res = _safe_fold_unary(val, nxt.op)
                    if ok:
                        # Materialize result as a constant; reuse existing if present
                        try:
                            idx = chunk.constants.index(res)
                        except ValueError:
                            chunk.constants.append(res)
                            idx = len(chunk.constants) - 1
                        code[i] = Instr(Op.CONST, idx)
                        del code[i + 1]
                        continue  # re-check at same i
        # Binary fold: CONST a; CONST b; ADD/SUB/MUL/.../CMP -> CONST res
        if ins.op is Op.CONST and i + 2 < len(code):
            c2 = code[i + 1]
            c3 = code[i + 2]
            if c2.op is Op.CONST and c3.op in (Op.ADD, Op.SUB, Op.MUL, Op.DIV, Op.MOD, Op.FLOORDIV, Op.POW):
                a_idx = int(ins.arg) if ins.arg is not None else None
                b_idx = int(c2.arg) if c2.arg is not None else None
                if a_idx is not None and b_idx is not None and 0 <= a_idx < len(chunk.constants) and 0 <= b_idx < len(chunk.constants):
                    a = chunk.constants[a_idx]; b = chunk.constants[b_idx]
                    ok, res = _safe_fold_binary(a, b, c3.op)
                    if ok:
                        # Install or reuse result const
                        try:
                            ridx = chunk.constants.index(res)
                        except ValueError:
                            chunk.constants.append(res)
                            ridx = len(chunk.constants) - 1
                        code[i] = Instr(Op.CONST, ridx)
                        # Remove the next two instructions
                        del code[i + 1]
                        del code[i + 1]
                        continue  # re-check at same i
            # Comparison folding: CONST a; CONST b; CMP<op> -> CONST bool
            if c2.op is Op.CONST and c3.op is Op.CMP:
                a_idx = int(ins.arg) if ins.arg is not None else None
                b_idx = int(c2.arg) if c2.arg is not None else None
                if a_idx is not None and b_idx is not None and 0 <= a_idx < len(chunk.constants) and 0 <= b_idx < len(chunk.constants):
                    a = chunk.constants[a_idx]; b = chunk.constants[b_idx]
                    op_code = c3.arg
                    try:
                        k = int(op_code) if op_code is not None else None
                    except Exception:
                        k = None
                    if k is not None:
                        try:
                            if k == 0:
                                res = (a < b)
                            elif k == 1:
                                res = (a <= b)
                            elif k == 2:
                                res = (a > b)
                            elif k == 3:
                                res = (a >= b)
                            elif k == 4:
                                res = (a == b)
                            elif k == 5:
                                res = (a != b)
                            else:
                                res = None
                        except Exception:
                            res = None
                        if res is not None:
                            try:
                                ridx = chunk.constants.index(res)
                            except ValueError:
                                chunk.constants.append(res)
                                ridx = len(chunk.constants) - 1
                            code[i] = Instr(Op.CONST, ridx)
                            del code[i + 1]
                            del code[i + 1]
                            continue
        # Identity folds around CONST 0/1 and simple LOAD then ADD/SUB/MUL with CONST
        # Pattern: <X>; CONST 0; ADD -> <X>
        #          <X>; CONST 0; SUB -> <X>  (only if order is X - 0)
        #          CONST 0; <X>; ADD -> <X>
        #          <X>; CONST 1; MUL -> <X>
        #          CONST 1; <X>; MUL -> <X>
        if i + 2 < len(code):
            a, b, opi = code[i], code[i + 1], code[i + 2]
            # Helper to check small const value
            def _is_const_val(ins_: Instr, val: Any) -> bool:
                if ins_.op is not Op.CONST or ins_.arg is None:
                    return False
                idx = int(ins_.arg)
                if not (0 <= idx < len(chunk.constants)):
                    return False
                return chunk.constants[idx] == val
            # Helper: is the instruction safe to drop (no side effects, pure push)
            def _safe_to_drop_push(ins_: Instr) -> bool:
                return ins_.op in (Op.LOAD, Op.CONST, Op.LOAD_UPVALUE)
            # X, CONST 0, ADD -> X
            if opi.op is Op.ADD and _is_const_val(b, 0) and a.op is not Op.CONST:
                del code[i + 1:i + 3]
                continue
            # CONST 0, X, ADD -> X
            if opi.op is Op.ADD and _is_const_val(a, 0):
                # Replace entire window with X
                code[i:i + 3] = [Instr(code[i + 1].op, code[i + 1].arg)]
                continue
            # X, CONST 0, SUB -> X
            if opi.op is Op.SUB and _is_const_val(b, 0) and a.op is not Op.CONST:
                del code[i + 1:i + 3]
                continue
            # X, CONST 1, MUL -> X
            if opi.op is Op.MUL and _is_const_val(b, 1) and a.op is not Op.CONST:
                del code[i + 1:i + 3]
                continue
            # CONST 1, X, MUL -> X
            if opi.op is Op.MUL and _is_const_val(a, 1):
                # Replace entire window with X
                code[i:i + 3] = [Instr(code[i + 1].op, code[i + 1].arg)]
                continue
            # X, CONST 1, DIV -> X (division by 1)
            if opi.op is Op.DIV and _is_const_val(b, 1) and a.op is not Op.CONST:
                del code[i + 1:i + 3]
                continue
            # X, CONST 1, FLOORDIV -> X (floor division by 1)
            if opi.op is Op.FLOORDIV and _is_const_val(b, 1) and a.op is not Op.CONST:
                del code[i + 1:i + 3]
                continue
            # CONST 0, X, SUB -> NEG X (only if X is safe to drop/duplicate)
            if opi.op is Op.SUB and _is_const_val(a, 0) and _safe_to_drop_push(b):
                x = Instr(code[i + 1].op, code[i + 1].arg)
                code[i:i + 3] = [x, Instr(Op.NEG)]
                continue
            # X, CONST 0, MUL -> CONST 0 (only if X is safe to drop)
            if opi.op is Op.MUL and _is_const_val(b, 0) and _safe_to_drop_push(a):
                zero_idx = chunk.add_const(0)
                code[i:i + 3] = [Instr(Op.CONST, zero_idx)]
                continue
            # CONST 0, X, MUL -> CONST 0 (only if X is safe to drop)
            if opi.op is Op.MUL and _is_const_val(a, 0) and _safe_to_drop_push(b):
                zero_idx = chunk.add_const(0)
                code[i:i + 3] = [Instr(Op.CONST, zero_idx)]
                continue
            # X, CONST 1, MOD -> CONST 0 (only if X is safe to drop)
            if opi.op is Op.MOD and _is_const_val(b, 1) and _safe_to_drop_push(a):
                zero_idx = chunk.add_const(0)
                code[i:i + 3] = [Instr(Op.CONST, zero_idx)]
                continue
        i += 1
