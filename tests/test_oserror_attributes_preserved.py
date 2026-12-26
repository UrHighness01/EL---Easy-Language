"""Regression test: a caught OSError (e.g. FileNotFoundError from a
failed open()) had errno/strerror/filename all None - _el_pytype_binding_
value reconstructed a fresh exception from just the message string
(el_pytype(msg)), which succeeds for OSError subclasses (so it never fell
back to the real original exception object) but loses the extra state
OSError carries beyond its message.
"""
import tempfile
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


def test_file_not_found_error_preserves_errno_and_filename():
    missing_path = os.path.join(tempfile.gettempdir(), "definitely-does-not-exist-el-test")
    code = f"""
errno_val = null
filename_val = null
strerror_val = null
try:
    open({missing_path!r})
except FileNotFoundError as e:
    errno_val = e.errno
    filename_val = e.filename
    strerror_val = e.strerror
"""
    interp = run_code(code)
    assert interp.env.get('errno_val') == 2
    assert interp.env.get('filename_val') == missing_path
    assert interp.env.get('strerror_val') == "No such file or directory"
