import os
import sys
from pathlib import Path


def pytest_sessionstart(session):  # called before tests are collected
    # Ensure the repository root (containing the 'el' package) is importable
    root = Path(__file__).resolve().parents[1]
    rstr = str(root)
    if rstr not in sys.path:
        sys.path.insert(0, rstr)
    # Propagate to subprocesses used by tests (e.g., python -m el.cli)
    cur = os.environ.get('PYTHONPATH', '')
    paths = [p for p in cur.split(os.pathsep) if p]
    if rstr not in paths:
        os.environ['PYTHONPATH'] = (rstr + (os.pathsep + cur if cur else ''))
    # Enable pure-EL stdlib overlays (struct, crypto, encoding, compression, etc.)
    os.environ.setdefault('EL_PURE_STDLIB', '1')
