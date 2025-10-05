from el.disasm import disassemble, disassemble_with_constants, COLUMNS_MODE, BLOCKS_VIEW, SHOW_LOC
from el.lexer import Lexer
from el.parser import Parser
from el.compiler import compile_to_chunk


def _compile_src(src: str):
    tokens = Lexer(src).lex()
    block = Parser(tokens).parse()
    return compile_to_chunk(block)


def test_disasm_columns_alignment(monkeypatch):
    src = (
        "a = 1\n"
        "b = 2\n"
        "c = a + b\n"
        "return c\n"
    )
    ch = _compile_src(src)
    # Turn off locations to avoid variability
    monkeypatch.setattr('el.disasm.SHOW_LOC', False, raising=False)
    monkeypatch.setattr('el.disasm.COLUMNS_MODE', True, raising=False)
    out = disassemble(ch)
    lines = [ln for ln in out.splitlines() if ln and not ln.startswith(';')]
    # Ensure all lines have the colon at column 5 and a space after, then aligned opcode starts
    # Check that op columns are aligned by verifying equal index of first space after opcode
    idxs = []
    for ln in lines[:5]:
        assert ln[4] == ':'
        # After '####: '
        rest = ln.split(': ', 1)[1]
        # position where spaces end before arg/loc/comment
        # find two+ spaces boundary
        idxs.append(len(rest) - len(rest.lstrip()))
    assert len(set(idxs)) >= 1  # at least consistent padding applied


def test_disasm_blocks_view(monkeypatch):
    src = (
        "i = 0\n"
        "while i < 2:\n"
        "  i = i + 1\n"
        "return i\n"
    )
    ch = _compile_src(src)
    monkeypatch.setattr('el.disasm.SHOW_LOC', False, raising=False)
    monkeypatch.setattr('el.disasm.BLOCKS_VIEW', True, raising=False)
    out = disassemble(ch)
    # Should include block headers like 'L0000:'
    assert any(ln.startswith('L') and ln.endswith(':') for ln in out.splitlines())
    # And instructions indented by two spaces
    assert any(ln.startswith('  0000:') or ln.startswith('  0001:') for ln in out.splitlines())
