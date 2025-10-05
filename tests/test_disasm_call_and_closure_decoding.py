from el.ir import Chunk, Op
from el.disasm import disassemble, set_style


def test_disasm_decodes_call_and_closure_args():
    c = Chunk(constants=['fnname'], code=[], nlocals=0)
    # Simulate a sequence with CALL, CALL_EX, and CLOSURE
    c.emit(Op.CALL, 2)
    c.emit(Op.CALL_EX, None)
    c.emit(Op.CLOSURE, 3)
    out = disassemble(c)
    assert 'CALL 2' in out and '; args=2' in out
    assert 'CALL_EX' in out and '*args **kw' in out
    assert 'CLOSURE 3' in out and '; nup=3' in out


def test_disasm_decodes_upvalue_indices_and_blocks_columns_style():
    c = Chunk(constants=[], code=[], nlocals=0)
    c.emit(Op.LOAD_UPVALUE, 1)
    c.emit(Op.STORE_UPVALUE, 2)
    # Set style and ensure we restore after to avoid leaking global state
    set_style('blocks+columns')
    out = disassemble(c)
    set_style('compact')
    assert '; idx=1' in out
    assert '; idx=2' in out
