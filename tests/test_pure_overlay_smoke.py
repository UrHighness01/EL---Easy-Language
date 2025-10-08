"""
Minimal smoke tests for pure stdlib overlays.
These tests set EL_PURE_STDLIB=1 and exercise a few small helpers from
math, text, datetime, fs, and regex to ensure the overlay wiring works.

They intentionally use simple, cross-platform assertions.
"""

import os
import textwrap  # unused, kept for earlier history; safe to remove if desired
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_el(src: str):
    """Run EL code and return interpreter env."""
    interp = Interpreter()
    toks = Lexer(src).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp.env


def test_pure_text_and_math_and_regex_and_datetime_and_fs_smoke(monkeypatch):
    # Prefer pure overlays for this test
    monkeypatch.setenv('EL_PURE_STDLIB', '1')

    code = (
        "from text import partition, ljust, rjust, center\n"
        "from math import median_low, median_high\n"
        "from datetime import date_diff_ymd, date_range_ymd\n"
        "from fs import get_os_sep, normalize\n"
        "from regex import compile, fullmatch, IGNORECASE, DOTALL\n\n"
        "# text\n"
        "parts = partition('key:value:rest', ':')\n"
        "ok_text = (parts[0] == 'key') and (parts[1] == ':') and (parts[2] == 'value:rest')\n"
        "pad_l = ljust('hi', 5, '.')\n"
        "pad_r = rjust('hi', 5, '.')\n"
        "pad_c = center('hi', 6, '-')\n"
        "ok_pad = (pad_l == 'hi...') and (pad_r == '...hi') and (pad_c == '--hi--')\n\n"
        "# math\n"
        "ml = median_low([1,3,2,4])\n"
        "mh = median_high([1,3,2,4])\n"
        "ok_math = (ml == 2) and (mh == 3)\n\n"
        "# datetime\n"
        "diff = date_diff_ymd(2025,10,1, 2025,10,7)\n"
        "rng = date_range_ymd(2025,10,1, 2025,10,3)\n"
        "ok_date = (diff == 6) and (len(rng) == 3)\n\n"
        "# fs (cross-platform normalize using detected separator if available)\n"
        "sep = '/'\n"
        "try:\n"
        "    sep = get_os_sep()\n"
        "except:\n"
        "    sep = '/'\n"
        "norm = normalize('a' + sep + '.' + sep + 'b' + sep + '..' + sep + 'c')\n"
        "ok_fs = (norm == 'a' + sep + 'c')\n\n"
        "# regex (flags)\n"
        "pat = compile('^foo.*bar$', IGNORECASE | DOTALL)\n"
        "ok_re = (fullmatch(pat, 'FoO\\nxxbar') != null)\n\n"
        "ok_all = ok_text and ok_pad and ok_math and ok_date and ok_fs and ok_re\n"
    )

    env = run_el(code)
    assert env.get('ok_all') is True
