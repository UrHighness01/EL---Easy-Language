from el.ir import Chunk, Instr, Op
from el.ir_opt import peephole


def ops(seq):
    return [ins.op for ins in seq]


def test_const_true_then_jump_if_false_removed():
    c = Chunk(constants=[True], code=[], nlocals=0)
    c.code.extend([Instr(Op.CONST, 0), Instr(Op.JUMP_IF_FALSE, 3), Instr(Op.RETURN)])
    peephole(c)
    assert ops(c.code) == [Op.RETURN]


def test_const_false_then_jump_if_false_becomes_jump():
    c = Chunk(constants=[False], code=[], nlocals=0)
    c.code.extend([Instr(Op.CONST, 0), Instr(Op.JUMP_IF_FALSE, 3), Instr(Op.CONST, 1), Instr(Op.RETURN)])
    c.constants.append(42)
    peephole(c)
    assert ops(c.code) == [Op.JUMP, Op.CONST, Op.RETURN]
    assert c.code[0].arg == 3
