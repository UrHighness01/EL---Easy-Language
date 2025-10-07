#!/usr/bin/env python3
"""
Profile the EL interpreter to identify performance bottlenecks.

Usage:
  python scripts/run_profiler.py path/to/profile_test.el [--iterations 10]

Outputs:
  - profile.stats (cProfile raw stats)
  - summary printed to stdout
"""

import argparse
import cProfile
import pstats
from pathlib import Path
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_interpreter(code: str) -> None:
    """Run the interpreter on the provided EL source code."""
    tokens = Lexer(code).lex()
    ast = Parser(tokens).parse()
    interp = Interpreter()
    interp.exec(ast)


def main() -> int:
    parser = argparse.ArgumentParser(description="Profile the EL interpreter")
    parser.add_argument(
        "input",
        nargs="?",
        default=None,
        help="Path to the .el file to profile (defaults to profile_test.el if present)",
    )
    parser.add_argument(
        "--iterations",
        type=int,
        default=10,
        help="Number of times to run the program to collect stable stats (default: 10)",
    )

    args = parser.parse_args()

    # Determine input file
    if args.input is not None:
        input_path = Path(args.input)
    else:
        # Fallback to a conventional file in repo root if it exists
        candidate = Path("profile_test.el")
        input_path = candidate if candidate.exists() else None

    if not input_path or not input_path.exists():
        print("Error: Provide a path to a .el file to profile (e.g., examples/test_minimal.el)")
        print("Usage: python scripts/run_profiler.py path/to/file.el [--iterations N]")
        return 2

    code = input_path.read_text(encoding="utf-8")

    profiler = cProfile.Profile()
    profiler.enable()

    for _ in range(max(1, args.iterations)):
        run_interpreter(code)

    profiler.disable()

    # Save raw stats next to cwd (ignored by .gitignore)
    out_stats = Path("profile.stats")
    profiler.dump_stats(str(out_stats))

    # Print summaries
    ps = pstats.Stats(profiler)
    ps.strip_dirs()

    print("=" * 80)
    print("TOP 30 FUNCTIONS BY CUMULATIVE TIME")
    print("=" * 80)
    ps.sort_stats("cumulative").print_stats(30)

    print("\n" + "=" * 80)
    print("TOP 30 FUNCTIONS BY TOTAL TIME")
    print("=" * 80)
    ps.sort_stats("tottime").print_stats(30)

    print("\n" + "=" * 80)
    print(f"Profile data saved to {out_stats}")
    print("Run 'python -m pstats profile.stats' for interactive analysis")
    print("=" * 80)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
