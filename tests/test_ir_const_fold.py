from el.ir import Chunk, Instr, Op
from el.ir_opt import peephole


def test_fold_add_two_consts():
    c = Chunk(constants=[], code=[], nlocals=0)
    c.constants.extend([2, 3])
    c.code.extend([
        Instr(Op.CONST, 0),  # 2
        Instr(Op.CONST, 1),  # 3
        Instr(Op.ADD),
        Instr(Op.RETURN),
    ])
    peephole(c)
    # Expect: CONST 5; RETURN
    assert [ins.op for ins in c.code] == [Op.CONST, Op.RETURN]
    assert c.constants.count(5) == 1


def test_fold_unary_not_on_const():
    c = Chunk(constants=[], code=[], nlocals=0)
    c.constants.append(0)
    c.code.extend([
        Instr(Op.CONST, 0),  # 0
        Instr(Op.NOT),
        Instr(Op.RETURN),
    ])
    peephole(c)
    assert [ins.op for ins in c.code] == [Op.CONST, Op.RETURN]
    assert True in c.constants


def test_no_fold_large_strings():
    c = Chunk(constants=[], code=[], nlocals=0)
    long = "x" * 100
    c.constants.extend([long, long])
    c.code.extend([
        Instr(Op.CONST, 0),
        Instr(Op.CONST, 1),
        Instr(Op.ADD),
        Instr(Op.RETURN),
    ])
    before_consts = list(c.constants)
    peephole(c)
    # No fold should occur due to size guard
    assert c.constants == before_consts
    assert [ins.op for ins in c.code] == [Op.CONST, Op.CONST, Op.ADD, Op.RETURN]
