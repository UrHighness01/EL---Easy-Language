"""
Regression test: `from module import *` on an EL-authored module must
respect that module's `__all__` list, matching CPython, instead of
importing every public (non-underscore) name.
"""
import os
import tempfile

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(src: str, search_dir: str):
    interp = Interpreter()
    interp.module_search_path = ['.', search_dir] + interp.module_search_path
    toks = Lexer(src).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_star_import_only_imports_names_in_all():
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, 'mymod.el'), 'w') as f:
            f.write('__all__ = ["foo"]\nfoo = 1\nbar = 2\n')
        interp = run('from mymod import *\n', d)
        assert interp.env.get('foo') == 1
        import pytest
        with pytest.raises(Exception):
            interp.env.get('bar')


def test_star_import_without_all_imports_all_public_names():
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, 'mymod2.el'), 'w') as f:
            f.write('foo = 1\nbar = 2\n')
        interp = run('from mymod2 import *\n', d)
        assert interp.env.get('foo') == 1
        assert interp.env.get('bar') == 2


def test_explicit_import_of_name_not_in_all_still_works():
    # __all__ only restricts star-import, not explicit `from mod import name`
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, 'mymod3.el'), 'w') as f:
            f.write('__all__ = ["foo"]\nfoo = 1\nbar = 2\n')
        interp = run('from mymod3 import bar\n', d)
        assert interp.env.get('bar') == 2
