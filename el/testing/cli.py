#!/usr/bin/env python3
"""
EL Test Runner - Standalone test command

Usage:
    python -m el.testing.cli [options] <path>

Examples:
    python -m el.testing.cli tests/
    python -m el.testing.cli --verbose tests/test_example.el
    python -m el.testing.cli --json tests/ > results.json
"""

import sys
import argparse
from pathlib import Path
from .discovery import TestDiscoverer
from .runner import TestRunner
from .reporter import ConsoleReporter, JSONReporter


def main(argv=None):
    """Main entry point for test runner"""
    parser = argparse.ArgumentParser(
        description="EL Testing Framework - Run EL tests",
        epilog="Examples:\n"
               "  %(prog)s tests/\n"
               "  %(prog)s --verbose tests/test_example.el\n"
               "  %(prog)s --json tests/ > results.json\n",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    parser.add_argument(
        "path",
        help="Test file or directory to run"
    )

    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Verbose output (show each test result)"
    )

    parser.add_argument(
        "-q", "--quiet",
        action="store_true",
        help="Quiet mode (only show summary)"
    )

    parser.add_argument(
        "--json",
        action="store_true",
        help="Output results in JSON format"
    )

    parser.add_argument(
        "--pattern",
        default="test_*.el",
        help="Pattern for test file names (default: test_*.el)"
    )

    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable colored output"
    )

    args = parser.parse_args(argv)

    # Validate path
    if not Path(args.path).exists():
        print(f"Error: Path '{args.path}' does not exist", file=sys.stderr)
        return 1

    # Discover tests
    discoverer = TestDiscoverer(pattern=args.pattern)
    test_files = discoverer.discover(args.path)

    if not test_files:
        print(f"No test files found in '{args.path}'")
        return 0

    # Collect all tests
    all_tests = []
    for test_file in test_files:
        all_tests.extend(test_file.tests)

    if not all_tests:
        print(f"No test functions found in {len(test_files)} file(s)")
        return 0

    # Show collection info
    if not args.quiet and not args.json:
        print(f"\nCollecting tests...")
        print(f"Found {len(all_tests)} test(s) in {len(test_files)} file(s)\n")

    # Run tests
    runner = TestRunner(verbose=args.verbose and not args.json)
    results = runner.run_all(all_tests)

    # Report results
    if args.json:
        reporter = JSONReporter()
        print(reporter.report(results))
    else:
        reporter = ConsoleReporter(
            verbose=args.verbose,
            use_colors=not args.no_color
        )
        print(reporter.report(results))

    # Exit code: 0 if all passed, 1 if any failed
    return 0 if results.failed == 0 and results.errors == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
