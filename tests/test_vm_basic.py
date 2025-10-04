from el.ir import Chunk, Op, assemble_simple_expr_add
from el.vm import VM


def test_vm_add_const():
    chunk = assemble_simple_expr_add(2, 3)
    vm = VM()
    result = vm.run(chunk)
    assert result == 5


def test_vm_branch():
    # if False: 1 else: 2 -> 2
    c = Chunk(constants=[], code=[], nlocals=0)
    # load False
    c.emit(Op.CONST, c.add_const(False))
    # jump if false to else (we'll compute target index later)
    # placeholder target
    c.emit(Op.JUMP_IF_FALSE, 0)
    then_start = len(c.code)
    c.emit(Op.CONST, c.add_const(1))
    c.emit(Op.JUMP, 0)  # jump to end
    else_start = len(c.code)
    c.emit(Op.CONST, c.add_const(2))
    end = len(c.code) + 1  # after RETURN will be ip end
    # patch jumps
    c.code[1].arg = else_start
    c.code[3].arg = end
    c.emit(Op.RETURN)

    vm = VM()
    assert vm.run(c) == 2
