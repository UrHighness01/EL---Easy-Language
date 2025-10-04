from el.ir import Chunk, Instr, Op
from el.ir_opt import peephole


def ops(seq):
    return [ins.op for ins in seq]


def test_dup_pop_removed():
    c = Chunk(constants=[], code=[], nlocals=0)
    c.code.extend([Instr(Op.LOAD, 0), Instr(Op.DUP), Instr(Op.POP), Instr(Op.RETURN)])
    peephole(c)
    assert ops(c.code) == [Op.LOAD, Op.RETURN]


def test_swap_swap_removed():
    c = Chunk(constants=[], code=[], nlocals=0)
    c.code.extend([Instr(Op.LOAD, 0), Instr(Op.LOAD, 1), Instr(Op.SWAP), Instr(Op.SWAP), Instr(Op.RETURN)])
    peephole(c)
    assert ops(c.code) == [Op.LOAD, Op.LOAD, Op.RETURN]


def test_rot3_identity_removed():
    c = Chunk(constants=[], code=[], nlocals=0)
    c.code.extend([
        Instr(Op.LOAD, 0),
        Instr(Op.LOAD, 1),
        Instr(Op.LOAD, 2),
        Instr(Op.ROT3),
        Instr(Op.ROT3),
        Instr(Op.ROT3),
        Instr(Op.RETURN),
    ])
    peephole(c)
    assert ops(c.code) == [Op.LOAD, Op.LOAD, Op.LOAD, Op.RETURN]
