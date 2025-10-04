from el.ir import Chunk, Instr, Op
from el.ir_opt import peephole


def ops(seq):
    return [ins.op for ins in seq]


def test_const_zero_sub_x_to_neg_x():
    # 0 - X -> -X when X is a pure push
    c = Chunk(constants=[0], code=[], nlocals=0)
    c.code.extend([Instr(Op.CONST, 0), Instr(Op.LOAD, 0), Instr(Op.SUB), Instr(Op.RETURN)])
    peephole(c)
    assert ops(c.code) == [Op.LOAD, Op.NEG, Op.RETURN]
