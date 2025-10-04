from el.ir import Chunk, Instr, Op
from el.ir_opt import peephole


def test_remove_jump_to_next():
    c = Chunk(constants=[], code=[], nlocals=0)
    # Build: CONST 0; JUMP to next; RETURN
    c.constants.append(0)
    c.code.append(Instr(Op.CONST, 0))   # 0
    c.code.append(Instr(Op.JUMP, 2))    # 1 -> 2 (next)
    c.code.append(Instr(Op.RETURN))     # 2
    peephole(c)
    # Expect the JUMP removed
    ops = [ins.op for ins in c.code]
    assert ops == [Op.CONST, Op.RETURN]


def test_thread_jump_chain():
    c = Chunk(constants=[], code=[], nlocals=0)
    # Build: JUMP->1; at 1: JUMP->3; at 3: RETURN
    c.code.append(Instr(Op.JUMP, 1))  # 0
    c.code.append(Instr(Op.JUMP, 3))  # 1
    c.code.append(Instr(Op.CONST, 0)) # 2 noise
    c.code.append(Instr(Op.RETURN))   # 3
    peephole(c)
    assert c.code[0].arg == 3
