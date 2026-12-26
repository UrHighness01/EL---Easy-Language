"""Regression test: os.path.expandvars()/normcase()/islink()/ismount()
were entirely missing from el/stdlib/os/path.py's FFI wrapper - only a
subset of os.path's functions were exposed.
"""
import os
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_expandvars():
    os.environ['EL_TEST_EXPANDVARS_VAR'] = 'hello'
    try:
        interp = run_code("""
import os.path as path
r = path.expandvars("$EL_TEST_EXPANDVARS_VAR/foo")
""")
        assert interp.env.get('r') == 'hello/foo'
    finally:
        del os.environ['EL_TEST_EXPANDVARS_VAR']


def test_normcase():
    interp = run_code("""
import os.path as path
r = path.normcase("ABC")
""")
    assert interp.env.get('r') == os.path.normcase('ABC')


def test_islink_and_ismount_exist_and_return_bool():
    interp = run_code("""
import os.path as path
r1 = path.islink("/nonexistent-el-test-path")
r2 = path.ismount("/")
""")
    assert interp.env.get('r1') is False
    assert interp.env.get('r2') is True
