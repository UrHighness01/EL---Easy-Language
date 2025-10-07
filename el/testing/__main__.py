"""
EL Testing Framework - Module entry point

This allows running the test framework as:
    python -m el.testing <path>
"""

from .cli import main
import sys

if __name__ == "__main__":
    sys.exit(main())
