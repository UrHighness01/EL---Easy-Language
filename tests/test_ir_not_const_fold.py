from el.ir import Chunk, Instr, Op
from el.ir_opt import peephole


def ops(seq):
    return [ins.op for ins in seq]


def test_not_true_to_false():
    c = Chunk(constants=[True], code=[], nlocals=0)
    c.code.extend([
        Instr(Op.CONST, 0),
        Instr(Op.NOT),
        Instr(Op.RETURN),
    ])
    peephole(c)
    assert ops(c.code) == [Op.CONST, Op.RETURN]
    idx = c.code[0].arg
    assert idx is not None
    assert c.constants[int(idx)] is False


def test_not_zero_to_true():
    # Any falsey value should fold similarly; use 0
    c = Chunk(constants=[0], code=[], nlocals=0)
    c.code.extend([
        Instr(Op.CONST, 0),
        Instr(Op.NOT),
        Instr(Op.RETURN),
    ])
    peephole(c)
    assert ops(c.code) == [Op.CONST, Op.RETURN]
    idx = c.code[0].arg
    assert idx is not None
    assert c.constants[int(idx)] is True
