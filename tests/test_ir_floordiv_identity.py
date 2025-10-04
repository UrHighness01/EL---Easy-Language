from el.ir import Chunk, Instr, Op
from el.ir_opt import peephole


def ops(seq):
    return [ins.op for ins in seq]


def test_floordiv_by_one_identity():
    # X // 1 -> X
    c = Chunk(constants=[1], code=[], nlocals=0)
    c.code.extend([Instr(Op.LOAD, 0), Instr(Op.CONST, 0), Instr(Op.FLOORDIV), Instr(Op.RETURN)])
    peephole(c)
    assert ops(c.code) == [Op.LOAD, Op.RETURN]
