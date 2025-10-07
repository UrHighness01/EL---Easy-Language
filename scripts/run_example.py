#!/usr/bin/env python3
"""Simple EL example runner"""

import sys
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter

if len(sys.argv) < 2:
    print("Usage: python run_example.py <file.el>")
    sys.exit(1)

filename = sys.argv[1]
with open(filename, 'r') as f:
    code = f.read()

tokens = Lexer(code).lex()
program = Parser(tokens).parse()

interp = Interpreter()
interp.exec(program)
