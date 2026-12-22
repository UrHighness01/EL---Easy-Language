import textwrap
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(src: str):
    code = textwrap.dedent(src).lstrip('\n')
    prog = Parser(Lexer(code).lex()).parse()
    interp = Interpreter()
    interp.exec(prog)
    return interp


def test_setdefault_missing_key_returns_default():
    interp = run("""
    d = {}
    r = setdefault(d, "a", [])
    """)
    assert interp.env.get('r') == []
    assert interp.env.get('d') == {"a": []}


def test_setdefault_returns_same_object_for_mutation():
    interp = run("""
    d = {}
    x = setdefault(d, "a", [])
    append(x, 1)
    """)
    assert interp.env.get('d') == {"a": [1]}


def test_setdefault_existing_key_keeps_value():
    interp = run("""
    d = {"a": 5}
    r = setdefault(d, "a", 99)
    """)
    assert interp.env.get('r') == 5
    assert interp.env.get('d') == {"a": 5}


def test_update_merges_dict():
    interp = run("""
    d = {"a": 1}
    update(d, {"b": 2, "a": 3})
    """)
    assert interp.env.get('d') == {"a": 3, "b": 2}


def test_pop_dict_with_string_key():
    interp = run("""
    d = {"a": 1, "b": 2}
    r = pop(d, "a")
    """)
    assert interp.env.get('r') == 1
    assert interp.env.get('d') == {"b": 2}


def test_pop_dict_with_default_on_missing_key():
    interp = run("""
    d = {"a": 1}
    r = pop(d, "z", 42)
    """)
    assert interp.env.get('r') == 42
    assert interp.env.get('d') == {"a": 1}


def test_pop_list_still_works_by_index():
    interp = run("""
    l = [1, 2, 3]
    a = pop(l)
    b = pop(l, 0)
    """)
    assert interp.env.get('a') == 3
    assert interp.env.get('b') == 1
    assert interp.env.get('l') == [2]
