from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter
import os, json

def run(code: str):
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.module_search_path = ['.', os.path.join(os.path.dirname(__file__), 'pkgs')]
    interp.exec(tree)
    return interp

def test_star_import_from_package(tmp_path):
    code = """
from pkg import *
x = NAME
y = mod['VALUE']
"""
    interp = run(code)
    assert interp.env.get('x') == 'pkg'
    assert interp.env.get('y') == 123

def test_json_builtins():
    code = """
data = json_loads('{"a":1,"b":[2,3]}')
s = json_dumps(data)
"""
    interp = run(code)
    s = interp.env.get('s')
    # compare as JSON objects for stability
    assert json.loads(s) == {"a": 1, "b": [2,3]}

def test_file_io_builtins(tmp_path):
    p = tmp_path / 'file.txt'
    # Use POSIX-style path to avoid backslash escaping issues on Windows
    ps = p.as_posix()
    code = f"""
write_text("{ps}", 'hello')
x = read_text("{ps}")
"""
    interp = run(code)
    assert interp.env.get('x') == 'hello'