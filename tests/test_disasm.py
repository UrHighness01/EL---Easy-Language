from el.ir import assemble_simple_expr_add
from el.disasm import disassemble


def test_disassemble_contains_ops_and_consts():
    ch = assemble_simple_expr_add(2, 3)
    s = disassemble(ch)
    # Expect to see CONST with numbers and ADD/RETURN
    assert "CONST" in s and "ADD" in s and "RETURN" in s
    assert "const=2" in s and "const=3" in s
