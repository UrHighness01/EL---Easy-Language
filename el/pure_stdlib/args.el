# Pure EL Args Module — simple positional argument parsing

def parse(args, spec):
    result = {}
    positional = []
    i = 0
    while i < len(args):
        a = args[i]
        if a in spec:
            info = spec[a]
            if info["type"] == "flag":
                result[a] = true
            elif info["type"] == "value" and i + 1 < len(args):
                i = i + 1
                result[a] = args[i]
        else:
            positional = append(positional, a)
        i = i + 1
    for key in spec:
        if not (key in result):
            info = spec[key]
            if info["type"] == "flag":
                result[key] = false
            elif info["type"] == "value":
                result[key] = info["default"]
    result["_"] = positional
    return result

def flag(name, help=""):
    return {"type": "flag", "help": help}

def value(name, default=null, help=""):
    return {"type": "value", "default": default, "help": help}
