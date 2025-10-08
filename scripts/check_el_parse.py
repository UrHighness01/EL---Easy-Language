import sys
from pathlib import Path

from el.lexer import Lexer
from el.parser import Parser, ParseError


def check(path: Path):
    print(f"-- Checking {path}")
    try:
        src = path.read_text(encoding='utf-8')
    except Exception as e:
        print(f"  read error: {e}")
        return

    toks = None
    try:
        lex = Lexer(src)
        toks = lex.lex()
        Parser(toks).parse()
        print("  OK")
    except Exception as e:
        print(f"  FAIL: {type(e).__name__}: {e}")
        # Dump tokens around the line if available
        try:
            line = int(str(e).split(' at ')[-1].split(':')[0])
        except Exception:
            line = -1
        if line > 0 and toks:
            for t in toks:
                if t.line >= line - 2 and t.line <= line + 2:
                    print("    ", t)


def main():
    base = Path(__file__).resolve().parents[1]
    pure = base / 'el' / 'pure_stdlib' / 'regex.el'
    std = base / 'el' / 'stdlib' / 'regex.el'
    check(pure)
    check(std)


if __name__ == '__main__':
    main()
