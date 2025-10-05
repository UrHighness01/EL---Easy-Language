from __future__ import annotations

from typing import List, Optional

from .ir import Chunk, Instr, Op, FunctionValue

# Optional disassembly tweaks controlled by callers (e.g., CLI)
# When True, append a label legend listing jump targets at the end of the output.
SHOW_LEGEND: bool = False
# When set to an int, truncate repr() of constants/decoded args to at most this many
# characters and append "...". None disables truncation.
REPR_LIMIT: Optional[int] = None
# When False, suppress printing source locations ("@(...)") in the disassembly
SHOW_LOC: bool = True
# When True, align opcode and argument columns for easier scanning
COLUMNS_MODE: bool = False
# When True, group instructions into labeled blocks (Lxxxx:) and indent contents
BLOCKS_VIEW: bool = False


def _maybe_trunc(s: str) -> str:
    if REPR_LIMIT is None:
        return s
    try:
        lim = int(REPR_LIMIT)
    except Exception:
        return s
    if lim <= 0 or len(s) <= lim:
        return s
    return s[:lim] + "..."


def _disassemble_core(chunk: Chunk, color: bool = False) -> str:
    lines: List[str] = []
    consts = chunk.constants
    code = chunk.code
    # ANSI colors
    C_RESET = "\x1b[0m"
    C_OP = "\x1b[36;1m"      # bright cyan
    C_ARG = "\x1b[33m"        # yellow
    C_LABEL = "\x1b[35m"      # magenta
    C_COMMENT = "\x1b[90m"    # dim
    # Precompute jump targets for light labeling and blocks
    targets = set()
    for j, ins_t in enumerate(code):
        if ins_t.arg is None:
            continue
        if ins_t.op in (Op.JUMP, Op.JUMP_IF_FALSE, Op.FOR_ITER, Op.PUSH_TRY):
            try:
                targets.add(int(ins_t.arg))
            except Exception:
                pass
    # Optionally compute column widths
    op_w = 0
    arg_w = 0
    if COLUMNS_MODE:
        try:
            op_w = max(len(ins.op.name) for ins in code) if code else 0
        except Exception:
            op_w = 0
        try:
            arg_w = max(len(str(int(ins.arg))) for ins in code if ins.arg is not None) if code else 0
        except Exception:
            arg_w = 0

    # If blocks view requested, compute block starts
    block_starts = set([0]) if BLOCKS_VIEW else set()
    if BLOCKS_VIEW:
        block_starts |= set(t for t in targets if isinstance(t, int))

    def _emit_ins(i: int, ins: Instr) -> str:
        op = ins.op
        arg = ins.arg
        extra = ""
        # Add helpful decoding for common arg types
        if op is Op.CONST and arg is not None:
            s = f" ; const={_maybe_trunc(repr(consts[int(arg)]))}"
            extra = (C_COMMENT + s + C_RESET) if color else s
        elif op in (Op.LOAD_GLOBAL, Op.STORE_GLOBAL, Op.LOAD_ATTR, Op.STORE_ATTR) and arg is not None:
            val = consts[int(arg)]
            s = f" ; name={_maybe_trunc(repr(val))}"
            extra = (C_COMMENT + s + C_RESET) if color else s
        elif op in (Op.JUMP, Op.JUMP_IF_FALSE, Op.FOR_ITER, Op.PUSH_TRY) and arg is not None:
            s = f" ; -> L{int(arg)}"
            extra = (C_COMMENT + s + C_RESET) if color else s
        elif op in (Op.MAKE_LIST, Op.MAKE_TUPLE, Op.MAKE_DICT, Op.MAKE_SET) and arg is not None:
            s = f" ; n={int(arg)}"
            extra = (C_COMMENT + s + C_RESET) if color else s
        elif op is Op.CALL and arg is not None:
            s = f" ; args={int(arg)}"
            extra = (C_COMMENT + s + C_RESET) if color else s
        elif op is Op.CALL_EX:
            s = " ; *args **kw"
            extra = (C_COMMENT + s + C_RESET) if color else s
        elif op is Op.CLOSURE and arg is not None:
            s = f" ; nup={int(arg)}"
            extra = (C_COMMENT + s + C_RESET) if color else s
        elif op in (Op.STORE_UPVALUE, Op.CAPTURE_UPVALUE, Op.LOAD_UPVALUE) and arg is not None:
            s = f" ; idx={int(arg)}"
            extra = (C_COMMENT + s + C_RESET) if color else s
        elif op is Op.CMP and arg is not None:
            cmp_map = {0: '<', 1: '<=', 2: '>', 3: '>=', 4: '==', 5: '!='}
            s = f" ; {cmp_map.get(int(arg), '?')}"
            extra = (C_COMMENT + s + C_RESET) if color else s
        loc = f" @{ins.loc}" if (SHOW_LOC and ins.loc) else ""
        lab = (f" [L{i}]") if (i in targets and not BLOCKS_VIEW) else ""
        if color and lab:
            lab = f" {(C_LABEL + '[L' + str(i) + ']' + C_RESET)}"
        op_raw = op.name
        op_name = op_raw if not color else (C_OP + op_raw + C_RESET)
        if arg is None:
            if COLUMNS_MODE:
                # pad opcode to fixed width; no arg column
                pad = ' ' * max(0, op_w - len(op_raw))
                return f"{i:04d}: {op_name}{pad}{loc}{extra}{lab}"
            else:
                return f"{i:04d}: {op_name}{loc}{extra}{lab}"
        else:
            arg_txt_raw = str(int(arg))
            arg_txt = arg_txt_raw
            if color:
                arg_txt = C_ARG + arg_txt + C_RESET
            if COLUMNS_MODE:
                op_pad = ' ' * max(0, op_w - len(op_raw))
                arg_pad = ' ' * max(0, arg_w - len(arg_txt_raw))
                return f"{i:04d}: {op_name}{op_pad} {arg_pad}{arg_txt}{loc}{extra}{lab}"
            else:
                return f"{i:04d}: {op_name} {arg_txt}{loc}{extra}{lab}"

    if BLOCKS_VIEW:
        # Emit instructions grouped by block headers
        for i, ins in enumerate(code):
            if i in block_starts:
                label = f"L{i}:"
                if color:
                    label = C_LABEL + label + C_RESET
                lines.append(label)
            lines.append("  " + _emit_ins(i, ins))
    else:
        for i, ins in enumerate(code):
            lines.append(_emit_ins(i, ins))
    # Optional label legend at the end
    if SHOW_LEGEND and targets:
        lines.append("")
        lines.append("; Legend: jump targets")
        for t in sorted(targets):
            lines.append(f";  L{t} = @{t:04d}")
    return "\n".join(lines)


def set_style(style: str) -> None:
    """Set disassembly formatting style.

    Styles:
    - 'compact': no columns, no blocks
    - 'columns': align opcode/arg columns, no blocks
    - 'blocks': group instructions into labeled blocks; columns unchanged

    This function mutates module-level toggles and is intended for CLI and tests.
    """
    s = (style or '').lower()
    global COLUMNS_MODE, BLOCKS_VIEW, SHOW_LEGEND
    if s == 'compact':
        COLUMNS_MODE = False
        BLOCKS_VIEW = False
    elif s == 'columns':
        COLUMNS_MODE = True
        BLOCKS_VIEW = False
    elif s == 'blocks':
        BLOCKS_VIEW = True
    elif s in ('columns+legend', 'columns-legend'):
        COLUMNS_MODE = True
        BLOCKS_VIEW = False
        SHOW_LEGEND = True
    elif s in ('blocks+columns', 'columns+blocks'):
        COLUMNS_MODE = True
        BLOCKS_VIEW = True
    # Unknown styles are ignored (no change)


def disassemble(chunk: Chunk) -> str:
    return _disassemble_core(chunk, color=False)


def disassemble_function(fn: FunctionValue) -> str:
    """Return a disassembly string that includes function metadata and code.

    Shows parameters, vararg/kwvar, upvalue names and computed upvalue_base, then
    prints the chunk disassembly via disassemble().
    """
    def _uv_base(f: FunctionValue) -> int:
        uvb = getattr(f, 'upvalue_base', None)
        if isinstance(uvb, int):
            return uvb
        return f.nparams + (1 if f.vararg else 0) + (1 if f.kwvar else 0)

    meta: List[str] = []
    params = fn.params or [f"p{i}" for i in range(fn.nparams)]
    meta.append(f"; params={params}")
    if fn.vararg:
        meta.append(f"; vararg={fn.vararg}")
    if fn.kwvar:
        meta.append(f"; kwvar={fn.kwvar}")
    uv_names = list(fn.upvalue_names or [])
    meta.append(f"; upvalue_names={uv_names}")
    meta.append(f"; upvalue_base={_uv_base(fn)}")
    meta.append(f"; nlocals={fn.chunk.nlocals}; ncode={len(fn.chunk.code)}")
    hdr = "\n".join(meta)
    return hdr + "\n" + disassemble(fn.chunk)


def _disassemble_with_constants_core(chunk: Chunk, color: bool = False) -> str:
    """Return a disassembly that includes a constants table header."""
    consts = chunk.constants
    lines: List[str] = [f"; CONSTANTS ({len(consts)}):"]
    for idx, c in enumerate(consts):
        lines.append(f";  [{idx}] = {_maybe_trunc(repr(c))}")
    lines.append("")
    lines.append(_disassemble_core(chunk, color=color))
    return "\n".join(lines)


def disassemble_with_constants(chunk: Chunk) -> str:
    return _disassemble_with_constants_core(chunk, color=False)


def disassemble_colored(chunk: Chunk) -> str:
    """Colored disassembly using ANSI sequences."""
    return _disassemble_core(chunk, color=True)


def disassemble_with_constants_colored(chunk: Chunk) -> str:
    return _disassemble_with_constants_core(chunk, color=True)
