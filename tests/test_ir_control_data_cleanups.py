from el.ir import Chunk, Instr, Op
from el.ir_opt import peephole


def ops(seq):
    return [ins.op for ins in seq]


def test_jump_if_false_to_next_becomes_pop():
    # code: ... <cond>; JUMP_IF_FALSE <next>; <next: RETURN>
    c = Chunk(constants=[], code=[], nlocals=0)
    c.code.extend([
        Instr(Op.CONST, 0),  # dummy cond; doesn't matter for this pattern
        Instr(Op.JUMP_IF_FALSE, 3),
        Instr(Op.RETURN),
    ])
    # constants needed for CONST index 0
    c.constants.append(True)
    peephole(c)
    # After transforming JUMP_IF_FALSE -> POP, the preceding CONST is removed,
    # so only RETURN remains.
    assert ops(c.code) == [Op.RETURN]


def test_const_pop_removed():
    c = Chunk(constants=[42], code=[], nlocals=0)
    c.code.extend([Instr(Op.CONST, 0), Instr(Op.POP), Instr(Op.RETURN)])
    peephole(c)
    assert ops(c.code) == [Op.RETURN]
