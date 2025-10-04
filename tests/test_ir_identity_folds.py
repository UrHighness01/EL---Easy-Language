from el.ir import Chunk, Instr, Op
from el.ir_opt import peephole


def test_add_zero_right_left():
    # X; CONST 0; ADD -> X
    c = Chunk(constants=[0], code=[], nlocals=0)
    # emulate: LOAD 0; CONST 0; ADD (using LOAD as generic X stand-in)
    c.code.extend([Instr(Op.LOAD, 0), Instr(Op.CONST, 0), Instr(Op.ADD), Instr(Op.RETURN)])
    peephole(c)
    assert [ins.op for ins in c.code] == [Op.LOAD, Op.RETURN]


def test_add_zero_commuted():
    # CONST 0; X; ADD -> X
    c = Chunk(constants=[0], code=[], nlocals=0)
    c.code.extend([Instr(Op.CONST, 0), Instr(Op.LOAD, 1), Instr(Op.ADD), Instr(Op.RETURN)])
    peephole(c)
    assert [ins.op for ins in c.code] == [Op.LOAD, Op.RETURN]


def test_mul_one_sides():
    # X; CONST 1; MUL -> X and CONST 1; X; MUL -> X
    c = Chunk(constants=[1], code=[], nlocals=0)
    c.code.extend([Instr(Op.LOAD, 0), Instr(Op.CONST, 0), Instr(Op.MUL), Instr(Op.RETURN)])
    peephole(c)
    assert [ins.op for ins in c.code] == [Op.LOAD, Op.RETURN]

    c = Chunk(constants=[1], code=[], nlocals=0)
    c.code.extend([Instr(Op.CONST, 0), Instr(Op.LOAD, 0), Instr(Op.MUL), Instr(Op.RETURN)])
    peephole(c)
    assert [ins.op for ins in c.code] == [Op.LOAD, Op.RETURN]


def test_sub_zero_right():
    # X; CONST 0; SUB -> X
    c = Chunk(constants=[0], code=[], nlocals=0)
    c.code.extend([Instr(Op.LOAD, 0), Instr(Op.CONST, 0), Instr(Op.SUB), Instr(Op.RETURN)])
    peephole(c)
    assert [ins.op for ins in c.code] == [Op.LOAD, Op.RETURN]
