from el.ir import Chunk, Instr, Op
from el.ir_opt import peephole


def ops(seq):
    return [ins.op for ins in seq]


def test_pure_push_pop_chain_removed():
    # LOAD 0; LOAD 1; POP; POP -> (empty)
    c = Chunk(constants=[], code=[], nlocals=2)
    c.code.extend([
        Instr(Op.LOAD, 0),
        Instr(Op.LOAD, 1),
        Instr(Op.POP),
        Instr(Op.POP),
        Instr(Op.RETURN),
    ])
    peephole(c)
    assert ops(c.code) == [Op.RETURN]


def test_load_upvalue_pop_removed():
    c = Chunk(constants=[], code=[], nlocals=1)
    c.code.extend([
        Instr(Op.LOAD_UPVALUE, 0),
        Instr(Op.POP),
        Instr(Op.RETURN),
    ])
    peephole(c)
    assert ops(c.code) == [Op.RETURN]
