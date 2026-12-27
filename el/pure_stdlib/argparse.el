# Pure EL Argument Parsing Module
# CLI argument parsing without Python FFI
#
# API (mirrors stdlib/argparse.py):
#   argparse.ArgumentParser(prog, description) -> parser
#   argparse.add_argument(parser, name, type, default, help, positional,
#                         nargs, action, choices, required, metavar)
#   argparse.add_flag(parser, name, help)
#   argparse.parse_args(parser, args) -> dict
#   argparse.parse_known_args(parser, args) -> [dict, remaining_list]
#   argparse.get(dict, key, default) -> value
#   argparse.print_help(parser) -> string
#   argparse.add_subparsers(parser, dest) -> subparsers_action
#   argparse.add_subparser(subparsers, name, description) -> subparser

from text import join

def _dest_from_name(name):
    dest = ""
    i = 0
    while i < len(name):
        ch = name[i]
        if ch == '-':
            i = i + 1
            continue
        dest = dest + ch
        i = i + 1
    return dest

def _convert_type(value, type_name):
    if type_name == "int":
        return int(value)
    if type_name == "float":
        return float(value)
    if type_name == "str" or type_name == null:
        return str(value)
    return value

def _is_flag_name(name):
    if len(name) > 1 and name[0:2] == "--":
        return true
    if len(name) > 0 and name[0] == "-":
        return true
    return false

def ArgumentParser(prog, description, add_help=true):
    p = {}
    p["prog"] = str(prog)
    p["description"] = str(description)
    p["add_help"] = bool(add_help)
    p["arguments"] = []
    p["positionals"] = []
    p["optionals"] = []
    p["subparsers"] = null
    p["subparser_dest"] = null
    return p

def add_argument(parser, name, type=null, default=null, help=null, positional=false, nargs=null, action=null, choices=null, required=false, metavar=null):
    arg = {}
    arg["name"] = str(name)
    arg["type"] = type
    arg["default"] = default
    arg["help"] = help
    arg["positional"] = bool(positional)
    arg["nargs"] = nargs
    arg["action"] = action
    arg["choices"] = choices
    arg["required"] = bool(required)
    arg["metavar"] = metavar
    arg["dest"] = _dest_from_name(str(name))
    arg["seen"] = false

    if bool(positional):
        parser["positionals"] = append(parser["positionals"], arg)
    else:
        parser["optionals"] = append(parser["optionals"], arg)

    parser["arguments"] = append(parser["arguments"], arg)
    return arg

def add_flag(parser, name, help=null):
    return add_argument(parser, name, type="bool", default=false, help=help, action="store_true")

def _parse_optionals(parser, args, start, end):
    result = {}
    remaining = []
    i = start
    dest_seen = {}

    # Initialize defaults for optionals
    j = 0
    while j < len(parser["optionals"]):
        opt = parser["optionals"][j]
        if opt["nargs"] == "*":
            result[opt["dest"]] = []
        elif opt["default"] != null:
            result[opt["dest"]] = opt["default"]
        else:
            result[opt["dest"]] = null
        dest_seen[opt["dest"]] = false
        j = j + 1

    while i < end:
        arg_str = args[i]

        if not _is_flag_name(arg_str):
            append(remaining, arg_str)
            i = i + 1
            continue

        if arg_str == "--":
            i = i + 1
            while i < end:
                append(remaining, args[i])
                i = i + 1
            break

        matched = false
        j = 0
        while j < len(parser["optionals"]):
            opt = parser["optionals"][j]
            if opt["name"] == arg_str:
                matched = true
                opt["seen"] = true
                dest_seen[opt["dest"]] = true

                if opt["action"] == "store_true":
                    result[opt["dest"]] = true
                    i = i + 1
                elif opt["nargs"] == "+":
                    values = []
                    i = i + 1
                    while i < end and _is_flag_name(args[i]) == false:
                        append(values, _convert_type(args[i], opt["type"]))
                        i = i + 1
                    if len(values) == 0:
                        result[opt["dest"]] = null
                    else:
                        result[opt["dest"]] = values
                elif opt["nargs"] == "*":
                    values = []
                    i = i + 1
                    while i < end and _is_flag_name(args[i]) == false:
                        append(values, _convert_type(args[i], opt["type"]))
                        i = i + 1
                    result[opt["dest"]] = values
                else:
                    if i + 1 < end and not _is_flag_name(args[i + 1]):
                        i = i + 1
                        result[opt["dest"]] = _convert_type(args[i], opt["type"])
                        i = i + 1
                    else:
                        raise "argument " + opt["name"] + ": expected one argument"

                break
            j = j + 1

        if not matched:
            append(remaining, arg_str)
            i = i + 1

    # Check required optionals
    j = 0
    while j < len(parser["optionals"]):
        opt = parser["optionals"][j]
        if opt["required"] and not dest_seen[opt["dest"]]:
            raise "argument " + opt["name"] + " is required"
        j = j + 1

    return [result, remaining]

def _parse_positionals(parser, args, start, end, result):
    pi = 0
    i = start

    while i < end and pi < len(parser["positionals"]):
        pos = parser["positionals"][pi]

        if pos["nargs"] == "+":
            values = []
            while i < end and not _is_flag_name(args[i]):
                append(values, _convert_type(args[i], pos["type"]))
                i = i + 1
            if len(values) == 0:
                raise "argument " + pos["name"] + " requires at least one value"
            result[pos["dest"]] = values
            pi = pi + 1

        elif pos["nargs"] == "*":
            values = []
            while i < end and not _is_flag_name(args[i]):
                append(values, _convert_type(args[i], pos["type"]))
                i = i + 1
            result[pos["dest"]] = values
            pi = pi + 1

        else:
            if i < end:
                result[pos["dest"]] = _convert_type(args[i], pos["type"])
                i = i + 1
            else:
                if pos["default"] != null:
                    result[pos["dest"]] = pos["default"]
                else:
                    result[pos["dest"]] = null
            pi = pi + 1

    # Fill remaining positionals with defaults
    while pi < len(parser["positionals"]):
        pos = parser["positionals"][pi]
        if pos["nargs"] == "*":
            result[pos["dest"]] = []
        elif pos["default"] != null:
            result[pos["dest"]] = pos["default"]
        else:
            result[pos["dest"]] = null
        pi = pi + 1

    # Collect any leftover non-flag args as remaining
    remaining = []
    while i < end:
        append(remaining, args[i])
        i = i + 1

    return remaining

def parse_args(parser, args=null):
    if args == null:
        args = []
    if type(args) != "list":
        args = [str(args)]

    result = {}
    remaining = []

    # Parse optionals first
    opt_result = _parse_optionals(parser, args, 0, len(args))

    opt_values = opt_result[0]
    rest_args = opt_result[1]

    # Subparsers check
    if parser["subparsers"] != null:
        subs = parser["subparsers"]
        if len(rest_args) > 0:
            cmd = rest_args[0]
            j = 0
            found = false
            while j < len(subs["parsers"]):
                sp = subs["parsers"][j]
                if sp["name"] == cmd:
                    found = true
                    result[subs["dest"]] = cmd
                    sub_rest = rest_args[1:]
                    sub_result = parse_args(sp, sub_rest)
                    k = keys(sub_result)
                    ki = 0
                    while ki < len(k):
                        result[k[ki]] = sub_result[k[ki]]
                        ki = ki + 1
                    break
                j = j + 1
            if not found:
                remaining = rest_args
        else:
            remaining = rest_args
    else:
        # Parse positionals from the non-flag args
        pos_remaining = _parse_positionals(parser, rest_args, 0, len(rest_args), result)

        # Unknown args that aren't consumed
        remaining = pos_remaining

    # Merge optional values into result
    keys_opt = keys(opt_values)
    ki = 0
    while ki < len(keys_opt):
        result[keys_opt[ki]] = opt_values[keys_opt[ki]]
        ki = ki + 1

    # Check choices
    j = 0
    while j < len(parser["arguments"]):
        arg = parser["arguments"][j]
        if arg["choices"] != null and arg["dest"] in result:
            val = result[arg["dest"]]
            found = false
            ci = 0
            while ci < len(arg["choices"]):
                if str(val) == str(arg["choices"][ci]):
                    found = true
                    break
                ci = ci + 1
            if not found:
                raise "argument " + arg["name"] + ": invalid choice: '" + str(val) + "' (choose from " + str(arg["choices"]) + ")"
        j = j + 1

    return result

def parse_known_args(parser, args=null):
    if args == null:
        args = []
    if type(args) != "list":
        args = [str(args)]

    result = {}
    remaining = []

    # Parse optionals, collecting unknown flags
    opt_result = _parse_optionals(parser, args, 0, len(args))
    opt_values = opt_result[0]
    rest_args = opt_result[1]

    # Parse positionals from the non-flag args
    pos_remaining = _parse_positionals(parser, rest_args, 0, len(rest_args), result)

    # Merge optional values
    keys_opt = keys(opt_values)
    ki = 0
    while ki < len(keys_opt):
        result[keys_opt[ki]] = opt_values[keys_opt[ki]]
        ki = ki + 1

    return [result, pos_remaining]

def get(args_dict, key, default=null):
    if key in args_dict:
        return args_dict[key]
    if default != null:
        return default
    return null

def _build_usage(parser):
    usage = "usage: " + parser["prog"]

    i = 0
    while i < len(parser["optionals"]):
        opt = parser["optionals"][i]
        if opt["action"] == "store_true":
            usage = usage + " [" + opt["name"] + "]"
        else:
            if opt["required"]:
                usage = usage + " " + opt["name"] + " " + opt["name"]
            else:
                usage = usage + " [" + opt["name"] + " " + opt["name"] + "]"
        i = i + 1

    i = 0
    while i < len(parser["positionals"]):
        pos = parser["positionals"][i]
        if pos["nargs"] == "+":
            usage = usage + " " + pos["name"] + " [" + pos["name"] + "...]"
        elif pos["nargs"] == "*":
            usage = usage + " [" + pos["name"] + "...]"
        else:
            usage = usage + " " + pos["name"]
        i = i + 1

    if parser["subparsers"] != null:
        subs = parser["subparsers"]
        usage = usage + " <command> [...]"

    usage = usage + "\n"
    return usage

def print_help(parser):
    lines = []
    append(lines, _build_usage(parser))
    desc = parser["description"]
    if desc and desc != "" and desc != "null" and desc != "None":
        append(lines, desc)
        append(lines, "")

    # Positional arguments
    if len(parser["positionals"]) > 0:
        append(lines, "positional arguments:")
        i = 0
        while i < len(parser["positionals"]):
            pos = parser["positionals"][i]
            name_display = pos["name"]
            if pos["metavar"] != null:
                name_display = pos["metavar"]
            if pos["nargs"] == "+":
                name_display = name_display + " [" + name_display + "...]"
            elif pos["nargs"] == "*":
                name_display = "[" + name_display + "...]"

            line = "  " + name_display
            h = pos["help"]
            if h != null:
                line = line + "  " + str(h)
            append(lines, line)
            i = i + 1
        append(lines, "")

    # Optional arguments
    if len(parser["optionals"]) > 0:
        append(lines, "options:")
        # Always show -h/--help if add_help is true
        if parser["add_help"]:
            append(lines, "  -h, --help  show this help message and exit")

        i = 0
        while i < len(parser["optionals"]):
            opt = parser["optionals"][i]
            name_display = opt["name"]
            metavar = opt["metavar"]
            if metavar == null:
                metavar = opt["dest"]

            if opt["action"] == "store_true":
                line = "  " + name_display
            else:
                line = "  " + name_display + " " + metavar

            h = opt["help"]
            if h != null:
                line = line + "  " + str(h)

            if opt["default"] != null and opt["default"] != false:
                line = line + " (default: " + str(opt["default"]) + ")"

            append(lines, line)
            i = i + 1
        append(lines, "")

    # Subcommands
    if parser["subparsers"] != null:
        subs = parser["subparsers"]
        append(lines, "commands:")
        i = 0
        while i < len(subs["parsers"]):
            sp = subs["parsers"][i]
            line = "  " + sp["name"]
            if sp["description"] and sp["description"] != "":
                line = line + "  " + sp["description"]
            append(lines, line)
            i = i + 1
        append(lines, "")

    return join(lines, "\n")

def add_subparsers(parser, dest="command"):
    subs = {}
    subs["dest"] = str(dest)
    subs["parsers"] = []
    parser["subparsers"] = subs
    parser["subparser_dest"] = str(dest)
    return subs

def add_subparser(subparsers, name, description=null):
    sp = {}
    sp["prog"] = str(name)
    sp["description"] = str(description)
    sp["add_help"] = false
    sp["arguments"] = []
    sp["positionals"] = []
    sp["optionals"] = []
    sp["subparsers"] = null
    sp["subparser_dest"] = null
    sp["name"] = str(name)

    subparsers["parsers"] = append(subparsers["parsers"], sp)
    return sp
