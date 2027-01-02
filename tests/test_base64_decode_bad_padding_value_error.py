"""
Regression test: base64.b64decode() with incorrectly-padded/length input must
raise ValueError like real Python's binascii.Error, not silently decode
malformed input.
"""
import pytest
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_el(src: str):
    interp = Interpreter()
    toks = Lexer(src).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp.env


def test_b64decode_length_2_raises_value_error(monkeypatch):
    monkeypatch.setenv('EL_PURE_STDLIB', '1')
    code = '''
import base64
result = null
try:
    base64.b64decode("QQ")
    result = "no error"
except ValueError as e:
    result = str(e)
'''
    env = run_el(code)
    assert "padding" in env.get('result').lower()


def test_b64decode_length_1_raises_value_error(monkeypatch):
    monkeypatch.setenv('EL_PURE_STDLIB', '1')
    code = '''
import base64
result = null
try:
    base64.b64decode("A")
    result = "no error"
except ValueError as e:
    result = str(e)
'''
    env = run_el(code)
    assert "1" in env.get('result')


def test_b64decode_valid_multiple_of_four_still_works(monkeypatch):
    monkeypatch.setenv('EL_PURE_STDLIB', '1')
    code = '''
import base64
result = base64.b64decode("QQ==")
'''
    env = run_el(code)
    assert env.get('result') == [65]
