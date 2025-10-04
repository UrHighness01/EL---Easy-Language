import textwrap
from el.optimizer import optimize_block
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_opt(src: str):
    code = textwrap.dedent(src).lstrip('\n')
    prog = Parser(Lexer(code).lex()).parse()
    opt = optimize_block(prog)
    interp = Interpreter()
    interp.exec(opt)
    return interp


def test_fold_str_find_and_count_methods_and_builtins():
    src = """
    a = "banana".find("na")
    b = "banana".count("na")
    c = find("banana", "na")
    d = count("banana", "na")
    """
    interp = run_opt(src)
    assert interp.env.get('a') == "banana".find("na")
    assert interp.env.get('b') == "banana".count("na")
    assert interp.env.get('c') == "banana".find("na")
    assert interp.env.get('d') == "banana".count("na")


def test_fold_str_replace_method_and_builtin_with_guard():
    src = """
    a = "foobar".replace("o", "0")
    b = replace("foobar", "o", "0")
    """
    interp = run_opt(src)
    assert interp.env.get('a') == "foobar".replace("o", "0")
    assert interp.env.get('b') == "foobar".replace("o", "0")


def test_fold_str_title_method_and_builtin():
    src = """
    a = "hello world".title()
    b = title("hello world")
    """
    interp = run_opt(src)
    assert interp.env.get('a') == "hello world".title()
    assert interp.env.get('b') == "hello world".title()


def test_fold_zero_arg_and_builtin_string_helpers():
    src = """
    a = "Hi\\nThere".splitlines()
    b = splitlines("Hi\\nThere")
    c = "12345".isdigit()
    d = isdigit("12345")
    e = "abc".isalpha()
    f = isalpha("abc")
    g = "   ".isspace()
    h = isspace("   ")
    """
    interp = run_opt(src)
    assert interp.env.get('a') == "Hi\nThere".splitlines()
    assert interp.env.get('b') == "Hi\nThere".splitlines()
    assert interp.env.get('c') == "12345".isdigit()
    assert interp.env.get('d') == "12345".isdigit()
    assert interp.env.get('e') == "abc".isalpha()
    assert interp.env.get('f') == "abc".isalpha()
    assert interp.env.get('g') == "   ".isspace()
    assert interp.env.get('h') == "   ".isspace()
