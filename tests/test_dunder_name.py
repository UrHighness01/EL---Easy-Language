"""Regression tests for __name__ (main-guard idiom).

__name__ was undefined everywhere, so the ubiquitous
`if __name__ == "__main__":` crashed with Undefined variable.
"""
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp


def test_main_name_guard_in_script():
    interp = run("""
ran = false
if __name__ == "__main__":
    ran = true
name = __name__
""")
    assert interp.env.get("ran") is True
    assert interp.env.get("name") == "__main__"


def test_module_name_inside_imported_module(tmp_path):
    (tmp_path / "modx.el").write_text("MODNAME = __name__\n")
    interp = Interpreter()
    interp.module_search_path = [".", str(tmp_path)]
    interp.exec(Parser(Lexer("import modx\nscript_name = __name__\n").lex()).parse())
    assert interp.env.get("script_name") == "__main__"
    mod = interp.env.get("modx")
    assert mod["MODNAME"] == "modx"
