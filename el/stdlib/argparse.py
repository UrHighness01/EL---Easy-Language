"""
argparse.py - Command-line argument parsing for EL

Wraps Python's argparse module with an EL-friendly API.

Usage from EL:
    import argparse
    parser = argparse.ArgumentParser("mytool", "A helpful description")
    argparse.add_argument(parser, "--name", type="str", default="world", help="Your name")
    argparse.add_argument(parser, "--count", type="int", default=1, help="How many times")
    argparse.add_argument(parser, "filename", positional=true, help="Input file")
    args = argparse.parse_args(parser)
    name = argparse.get(args, "name")
"""

import argparse as _argparse
import sys as _sys


def ArgumentParser(prog=None, description=None, add_help=True):
    """Create a new argument parser."""
    return _argparse.ArgumentParser(prog=prog, description=description, add_help=add_help)


# Tagged with the real type it constructs, matching el/stdlib/
# datetime.py's date/datetime convention - lets isinstance()/
# issubclass() see the real type through this wrapper instead of
# raising "arg 2 must be a class or tuple of classes".
ArgumentParser._python_type = _argparse.ArgumentParser  # type: ignore[attr-defined]


def add_argument(parser, name, type=None, default=None, help=None,
                 positional=False, nargs=None, action=None, choices=None,
                 required=False, metavar=None):
    """Add an argument to the parser."""
    kwargs = {}
    if type == "int":
        kwargs["type"] = int
    elif type == "float":
        kwargs["type"] = float
    elif type == "str" or type is None:
        kwargs["type"] = str
    elif callable(type):
        kwargs["type"] = type
    if default is not None:
        kwargs["default"] = default
    if help is not None:
        kwargs["help"] = help
    if nargs is not None:
        kwargs["nargs"] = nargs
    if action is not None:
        kwargs["action"] = action
    if choices is not None:
        kwargs["choices"] = choices
    if metavar is not None:
        kwargs["metavar"] = metavar
    if not positional:
        if required:
            kwargs["required"] = required
        parser.add_argument(name, **kwargs)
    else:
        # Positional: strip leading dashes from name for dest
        dest = name.lstrip("-")
        parser.add_argument(dest, **kwargs)


def add_flag(parser, name, help=None):
    """Add a boolean flag (--flag sets True, absent means False)."""
    kwargs = {"action": "store_true", "default": False}
    if help:
        kwargs["help"] = help
    parser.add_argument(name, **kwargs)


def parse_args(parser, args=None):
    """Parse arguments. Returns a namespace dict."""
    ns = parser.parse_args(args)
    return vars(ns)


def parse_known_args(parser, args=None):
    """Parse known args, return (dict, remaining_list)."""
    ns, remaining = parser.parse_known_args(args)
    return [vars(ns), remaining]


def get(args_dict, key, default=None):
    """Get a parsed argument value by key."""
    return args_dict.get(key, default)


def print_help(parser):
    """Print help message."""
    parser.print_help()


def add_subparsers(parser, dest="command"):
    """Add subparsers to parser. Returns subparsers action."""
    return parser.add_subparsers(dest=dest)


def add_subparser(subparsers, name, description=None):
    """Add a named subcommand parser."""
    kwargs = {}
    if description:
        kwargs["description"] = description
    return subparsers.add_parser(name, **kwargs)
