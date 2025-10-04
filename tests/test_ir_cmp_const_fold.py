from el.ir import Chunk, Instr, Op
from el.ir_opt import peephole


def ops(seq):
    return [ins.op for ins in seq]


def test_cmp_constants_eq_true():
    # CONST 2; CONST 2; CMP == -> CONST True
    c = Chunk(constants=[2, 2], code=[], nlocals=0)
    c.code.extend([
        Instr(Op.CONST, 0),
        Instr(Op.CONST, 1),
        Instr(Op.CMP, 4),  # ==
        Instr(Op.RETURN),
    ])
    peephole(c)
    assert ops(c.code) == [Op.CONST, Op.RETURN]
    idx = c.code[0].arg
    assert idx is not None
    assert c.constants[int(idx)] is True


def test_cmp_constants_lt_false():
    # CONST 5; CONST 3; CMP < -> CONST False
    c = Chunk(constants=[5, 3], code=[], nlocals=0)
    c.code.extend([
        Instr(Op.CONST, 0),
        Instr(Op.CONST, 1),
        Instr(Op.CMP, 0),  # <
        Instr(Op.RETURN),
    ])
    peephole(c)
    assert ops(c.code) == [Op.CONST, Op.RETURN]
    idx = c.code[0].arg
    assert idx is not None
    assert c.constants[int(idx)] is False
