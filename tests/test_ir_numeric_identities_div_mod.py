from el.ir import Chunk, Instr, Op
from el.ir_opt import peephole


def ops(seq):
    return [ins.op for ins in seq]


def test_div_by_one_identity():
    # X / 1 -> X
    c = Chunk(constants=[1], code=[], nlocals=0)
    c.code.extend([Instr(Op.LOAD, 0), Instr(Op.CONST, 0), Instr(Op.DIV), Instr(Op.RETURN)])
    peephole(c)
    assert ops(c.code) == [Op.LOAD, Op.RETURN]


def test_mod_one_to_zero():
    # X % 1 -> 0
    c = Chunk(constants=[1], code=[], nlocals=0)
    c.code.extend([Instr(Op.LOAD, 0), Instr(Op.CONST, 0), Instr(Op.MOD), Instr(Op.RETURN)])
    peephole(c)
    assert ops(c.code) == [Op.CONST, Op.RETURN]
    arg0 = c.code[0].arg
    assert arg0 is not None
    assert c.constants[int(arg0)] == 0
