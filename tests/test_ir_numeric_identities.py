from el.ir import Chunk, Instr, Op
from el.ir_opt import peephole


def ops(seq):
    return [ins.op for ins in seq]


essential = [Op.RETURN]


def test_mul_zero_sides_to_const_zero():
    # X * 0 -> 0
    c = Chunk(constants=[0], code=[], nlocals=0)
    c.code.extend([Instr(Op.LOAD, 0), Instr(Op.CONST, 0), Instr(Op.MUL), Instr(Op.RETURN)])
    peephole(c)
    assert ops(c.code) == [Op.CONST, Op.RETURN]
    # Pylance: guard arg Optional[int]
    arg0 = c.code[0].arg
    assert arg0 is not None
    assert c.constants[int(arg0)] == 0

    # 0 * X -> 0
    c = Chunk(constants=[0], code=[], nlocals=0)
    c.code.extend([Instr(Op.CONST, 0), Instr(Op.LOAD, 0), Instr(Op.MUL), Instr(Op.RETURN)])
    peephole(c)
    assert ops(c.code) == [Op.CONST, Op.RETURN]
    arg0 = c.code[0].arg
    assert arg0 is not None
    assert c.constants[int(arg0)] == 0
