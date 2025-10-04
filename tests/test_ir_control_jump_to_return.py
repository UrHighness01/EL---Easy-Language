from el.ir import Chunk, Instr, Op
from el.ir_opt import peephole


def ops(seq):
    return [ins.op for ins in seq]


def test_jump_threading_still_targets_return_label():
    # pattern: JUMP Lx; ...; Lx: RETURN  ==> JUMP remains but should be threaded to final label
    c = Chunk(constants=[], code=[], nlocals=0)
    # 0: JUMP 2; 1: CONST 0; 2: RETURN
    c.code.extend([Instr(Op.JUMP, 2), Instr(Op.CONST, 0), Instr(Op.RETURN)])
    c.constants.append(42)
    peephole(c)
    # The JUMP is not replaced; existing optimizer threads JUMPs but allows fallthroughs.
    assert ops(c.code) == [Op.JUMP, Op.CONST, Op.RETURN]
    assert c.code[0].arg == 2
