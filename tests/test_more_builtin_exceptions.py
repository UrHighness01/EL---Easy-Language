"""Regression test: many standard builtin exception types weren't
registered at all (ArithmeticError, UnicodeError/UnicodeDecodeError/
UnicodeEncodeError/UnicodeTranslateError, ConnectionError and its
subclasses, TimeoutError, BufferError, EOFError, FloatingPointError,
ImportError/ModuleNotFoundError, SyntaxError/IndentationError/TabError,
SystemError, SystemExit, ReferenceError, KeyboardInterrupt,
IsADirectoryError/NotADirectoryError/FileExistsError, InterruptedError,
ProcessLookupError, ChildProcessError, BlockingIOError,
UnboundLocalError, and the Warning subclasses) - referencing any of them
raised "Undefined variable", even though they're all ordinary builtins in
real Python.
"""
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_names_are_resolvable():
    names = [
        'ArithmeticError', 'FloatingPointError', 'UnicodeError',
        'UnicodeDecodeError', 'UnicodeEncodeError', 'UnicodeTranslateError',
        'ConnectionError', 'ConnectionResetError', 'ConnectionAbortedError',
        'ConnectionRefusedError', 'BrokenPipeError', 'TimeoutError',
        'BufferError', 'EOFError', 'ImportError', 'ModuleNotFoundError',
        'SyntaxError', 'IndentationError', 'TabError', 'SystemError',
        'SystemExit', 'ReferenceError', 'KeyboardInterrupt',
        'IsADirectoryError', 'NotADirectoryError', 'FileExistsError',
        'InterruptedError', 'ProcessLookupError', 'ChildProcessError',
        'BlockingIOError', 'UnboundLocalError', 'Warning',
        'DeprecationWarning', 'UserWarning', 'RuntimeWarning',
        'SyntaxWarning', 'FutureWarning', 'PendingDeprecationWarning',
        'ResourceWarning',
    ]
    code = "r = [" + ", ".join(names) + "]\n"
    interp = run_code(code)
    assert len(interp.env.get('r')) == len(names)


def test_arithmetic_error_catches_zero_division():
    code = """
caught = null
try:
    raise ZeroDivisionError("x")
except ArithmeticError as e:
    caught = str(e)
"""
    interp = run_code(code)
    assert interp.env.get('caught') == "x"


def test_import_error_catches_module_not_found():
    code = """
caught = null
try:
    raise ModuleNotFoundError("nomod")
except ImportError as e:
    caught = str(e)
"""
    interp = run_code(code)
    assert interp.env.get('caught') == "nomod"


def test_os_error_catches_file_not_found_and_connection_error():
    code = """
caught1 = null
try:
    raise FileNotFoundError("missing")
except OSError as e:
    caught1 = str(e)

caught2 = null
try:
    raise ConnectionResetError("reset")
except ConnectionError as e:
    caught2 = str(e)
"""
    interp = run_code(code)
    assert interp.env.get('caught1') == "missing"
    assert interp.env.get('caught2') == "reset"
