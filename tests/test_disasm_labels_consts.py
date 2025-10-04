from el.ir import Chunk, Instr, Op
from el.disasm import disassemble_with_constants


def test_disasm_includes_constants_and_labels():
    c = Chunk(constants=["x"], code=[], nlocals=0)
    # Build: JUMP to 3; CONST 0; JUMP to 3; RETURN
    c.code.extend([
        Instr(Op.JUMP, 3),   # 0 -> 3
        Instr(Op.CONST, 0),  # 1
        Instr(Op.JUMP, 3),   # 2 -> 3
        Instr(Op.RETURN),    # 3 (target)
    ])
    out = disassemble_with_constants(c)
    # constants table header present
    assert "; CONSTANTS (1):" in out
    # labeled jump target
    assert "-> L3" in out
    # target labeled
    assert "[L3]" in out
