import io, sys
from pathlib import Path

# Ensure module path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from el import cli as el_cli

def run():
    # Create a temporary script
    src = Path('scripts/_tmp_e.el')
    src.write_text('x = 1\nprint(x)\n', encoding='utf-8')

    argv = ['run', '--engine', 'vm', '--debug', '--break', ':2', '--debug-commands', 'bd 99; wd 99; help; c', str(src)]

    # Capture stderr
    stderr = io.StringIO()
    real_stderr = sys.stderr
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding=sys.stderr.encoding) if hasattr(sys.stderr, 'buffer') else sys.stderr
    try:
        # Call main and catch SystemExit
        try:
            el_cli.main(argv)
            code = 0
        except SystemExit as e:
            code = int(getattr(e, 'code', 0) or 0)
    finally:
        # Restore stderr
        sys.stderr = real_stderr
    print('Exit code:', code)

if __name__ == '__main__':
    run()
