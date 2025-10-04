from el.ir import Chunk, Instr, Op
from el.ir_opt import peephole


def ops(seq):
    return [ins.op for ins in seq]


def test_load_then_pop_removed():
    c = Chunk(constants=[], code=[], nlocals=0)
    c.code.extend([Instr(Op.LOAD, 0), Instr(Op.POP), Instr(Op.RETURN)])
    peephole(c)
    assert ops(c.code) == [Op.RETURN]


def test_load_upvalue_then_pop_removed():
    c = Chunk(constants=[], code=[], nlocals=0)
    c.code.extend([Instr(Op.LOAD_UPVALUE, 0), Instr(Op.POP), Instr(Op.RETURN)])
    peephole(c)
    assert ops(c.code) == [Op.RETURN]
