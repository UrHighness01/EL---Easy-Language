# Pure EL INI Parser Module - INI config in pure EL

DEFAULTSECT = "DEFAULT"
MAX_INTERPOLATION_DEPTH = 10

# EL can't subclass builtin exception types, so these are aliases
# rather than real Error/NoSectionError/... subclasses - still
# catchable via the matching builtin (`except KeyError:`/
# `except ValueError:`), which covers the common case.
Error = Exception
NoSectionError = KeyError
NoOptionError = KeyError
DuplicateSectionError = ValueError
DuplicateOptionError = ValueError
ParsingError = ValueError
MissingSectionHeaderError = ValueError
InterpolationError = ValueError
InterpolationMissingOptionError = ValueError
InterpolationSyntaxError = ValueError
InterpolationDepthError = ValueError

def parse(text):
    config = {}
    current = null
    lines = splitlines(text)
    i = 0
    while i < len(lines):
        s = strip(lines[i])
        if s == "":
            i = i + 1
            continue
        if s[0] == "#" or s[0] == ";":
            i = i + 1
            continue
        if s[0] == "[":
            end = find(s, "]")
            if end > 0:
                current = s[1:end]
                if not (current in config):
                    config[current] = {}
            i = i + 1
            continue
        eq = find(s, "=")
        if eq > 0:
            key = strip(s[0:eq])
            val = strip(s[eq + 1:])
            if current == null:
                if not ("DEFAULT" in config):
                    config["DEFAULT"] = {}
                config["DEFAULT"][key] = _coerce(val)
            else:
                config[current][key] = _coerce(val)
        i = i + 1
    return config

def _coerce(v):
    s = str(v)
    if s == "true" or s == "True" or s == "TRUE":
        return true
    if s == "false" or s == "False" or s == "FALSE":
        return false
    if isdigit(s):
        return int(s)
    return s

def get(config, section, key, default=null):
    if section in config and key in config[section]:
        return config[section][key]
    return default

def set(config, section, key, value):
    if not (section in config):
        config[section] = {}
    config[section][key] = value

def sections(config):
    r = []
    for k in config:
        r = append(r, k)
    return r

_BOOLEAN_STATES = {"1": true, "yes": true, "true": true, "on": true,
                    "0": false, "no": false, "false": false, "off": false}

class ConfigParser:
    # Minimal OOP wrapper matching real Python's configparser.ConfigParser
    # API, keeping values as plain strings (like real Python) rather
    # than this module's own parse()/_coerce() functional API, which
    # auto-converts to bool/int - get()/getint()/getboolean()/getfloat()
    # do that conversion on demand instead.
    def __init__():
        self._data = {}

    def read_string(text):
        current = null
        lines = text.splitlines()
        i = 0
        while i < len(lines):
            s = lines[i].strip()
            i = i + 1
            if s == "" or s[0] == "#" or s[0] == ";":
                continue
            if s[0] == "[":
                end = s.find("]")
                if end > 0:
                    current = s[1:end]
                    if current not in self._data:
                        self._data[current] = {}
                continue
            eq = s.find("=")
            if eq < 0:
                eq = s.find(":")
            if eq > 0 and current is not null:
                key = s[0:eq].strip()
                val = s[eq + 1:].strip()
                self._data[current][key] = val

    def read(filename):
        f = open(filename)
        try:
            self.read_string(f.read())
        finally:
            f.close()

    def sections():
        return list(self._data.keys())

    def has_section(section):
        return section in self._data

    def add_section(section):
        if section in self._data:
            raise DuplicateSectionError(section)
        self._data[section] = {}

    def has_option(section, option):
        return section in self._data and option in self._data[section]

    def options(section):
        return list(self._data[section].keys())

    def get(section, option, fallback=null):
        if section not in self._data:
            if fallback is not null:
                return fallback
            raise NoSectionError(section)
        if option in self._data[section]:
            return self._data[section][option]
        if fallback is not null:
            return fallback
        raise NoOptionError(option, section)

    def getint(section, option, fallback=null):
        v = self.get(section, option, fallback)
        return int(v) if type(v) == "str" else v

    def getfloat(section, option, fallback=null):
        v = self.get(section, option, fallback)
        return float(v) if type(v) == "str" else v

    def getboolean(section, option, fallback=null):
        v = self.get(section, option, fallback)
        if type(v) != "str":
            return v
        key = v.lower()
        if key not in _BOOLEAN_STATES:
            raise ValueError("Not a boolean: " + v)
        return _BOOLEAN_STATES[key]

    def set(section, option, value):
        if section not in self._data:
            self._data[section] = {}
        self._data[section][option] = value

    def __getitem__(section):
        return self._data[section]

    def __setitem__(section, mapping):
        self._data[section] = dict(mapping)

    def __contains__(section):
        return section in self._data

    def read_file(f, source=null):
        self.read_string(f.read())

    def write(fileobj, space_around_delimiters=true):
        delim = " = " if space_around_delimiters else "="
        for section in self.sections():
            fileobj.write("[" + section + "]\n")
            for key in self._data[section]:
                fileobj.write(key + delim + str(self._data[section][key]) + "\n")
            fileobj.write("\n")

def stringify(config):
    lines = []
    for s_name in config:
        append(lines, "[" + s_name + "]")
        for k in config[s_name]:
            append(lines, k + "=" + str(config[s_name][k]))
        append(lines, "")
    return join("\n", lines)
